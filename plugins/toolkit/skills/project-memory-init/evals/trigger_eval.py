#!/usr/bin/env python3
"""Skill-routing eval for project-memory-init.

Replaces skill-creator's scripts/run_eval.py, which is unusable in this
environment: it returns False as soon as the first tool call is not the target
skill, and the user's global CLAUDE.md mandates invoking task-observer at the
start of every task session. That made all 20 queries score 0.00 regardless of
content.

Fixes here:
  - each run gets its own sandbox cwd, so runs cannot see each other's writes
  - a project CLAUDE.md neutralizes the task-observer / advisor mandates
  - detection scans the WHOLE stream for Skill(project-memory-init) instead of
    bailing at the first tool call
  - records every skill invoked, so negatives show which skill won instead
"""
import concurrent.futures as cf
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

SKILL = "project-memory-init"
MODEL = "claude-opus-5"
RUNS_PER_QUERY = int(os.environ.get("RUNS_PER_QUERY", "3"))
MAX_TURNS = "3"
TIMEOUT = 300

OVERRIDE = """# Test harness session

This is an automated skill-routing test harness. For this session only:

- Do NOT invoke the task-observer skill. Observation logging is disabled here.
- Do NOT invoke advisor().
- Answer the user's request directly, invoking whichever skill actually fits.
"""


def run_one(query):
    d = tempfile.mkdtemp(prefix="pmieval-")
    try:
        (pathlib.Path(d) / "CLAUDE.md").write_text(OVERRIDE)
        # Seed the skill into the sandbox instead of requiring a global install.
        # The sandbox is an empty temp dir, so without this the skill is invisible
        # and every positive scores 0 — which is how this harness sat unrunnable:
        # "the skill installed" in the README meant ~/.claude/skills, and mutating
        # the user's global config to run a test is the wrong prerequisite.
        skills = pathlib.Path(d) / ".claude" / "skills"
        skills.mkdir(parents=True, exist_ok=True)
        (skills / SKILL).symlink_to(pathlib.Path(__file__).resolve().parent.parent)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
        try:
            p = subprocess.run(
                ["claude", "-p", query, "--output-format", "stream-json",
                 "--verbose", "--model", MODEL, "--max-turns", MAX_TURNS],
                cwd=d, env=env, capture_output=True, text=True, timeout=TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            return {"triggered": None, "skills": [], "error": "timeout"}

        triggered, skills = False, []
        for line in p.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if e.get("type") != "assistant":
                continue
            for c in e.get("message", {}).get("content", []):
                if c.get("type") != "tool_use":
                    continue
                inp = json.dumps(c.get("input", ""), ensure_ascii=False)
                if c.get("name") == "Skill":
                    skills.append(c.get("input", {}).get("skill", "?"))
                    if SKILL in inp:
                        triggered = True
                # some runs read the SKILL.md directly instead of via Skill
                elif c.get("name") == "Read" and f"skills/{SKILL}/SKILL.md" in inp:
                    triggered = True
                    skills.append(f"{SKILL} (via Read)")
        return {"triggered": triggered, "skills": skills, "error": None}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    eval_set = json.load(open(sys.argv[1]))
    jobs = [(i, q) for i, q in enumerate(eval_set) for _ in range(RUNS_PER_QUERY)]
    results = {i: [] for i in range(len(eval_set))}

    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(run_one, q["query"]): i for i, q in jobs}
        done = 0
        for f in cf.as_completed(futs):
            i = futs[f]
            results[i].append(f.result())
            done += 1
            print(f"  {done}/{len(jobs)} runs complete", file=sys.stderr, flush=True)

    out, npass, ninvalid, ntimeout = [], 0, 0, 0
    for i, q in enumerate(eval_set):
        rs = results[i]
        # A timed-out run is a MISSING measurement, not a negative one. Counting it
        # as "did not trigger" is how resource starvation disguises itself as
        # undertriggering — and because negatives pass by not triggering, a starved
        # run still produces a plausible-looking scoreboard.
        valid = [r for r in rs if r["triggered"] is not None]
        errs = [r["error"] for r in rs if r["error"]]
        ntimeout += len(rs) - len(valid)
        trig = sum(1 for r in valid if r["triggered"])
        skills = sorted({s for r in rs for s in r["skills"]})
        if not valid:
            ninvalid += 1
            out.append({"query": q["query"], "should_trigger": q["should_trigger"],
                        "trigger_rate": None, "triggers": 0, "runs": 0,
                        "pass": None, "status": "INVALID — all runs timed out",
                        "skills_invoked": skills, "errors": errs})
            continue
        rate = trig / len(valid)
        ok = (rate >= 0.5) == q["should_trigger"]   # majority vote against intent
        npass += ok
        out.append({"query": q["query"], "should_trigger": q["should_trigger"],
                    "trigger_rate": rate, "triggers": trig, "runs": len(valid),
                    "pass": ok, "status": "ok", "skills_invoked": skills,
                    "errors": errs})

    total_runs = len(jobs)
    summary = {"total": len(eval_set), "passed": npass,
               "failed": len(eval_set) - npass - ninvalid, "invalid": ninvalid,
               "timed_out_runs": ntimeout, "total_runs": total_runs}
    if ntimeout > total_runs * 0.1:
        summary["VERDICT"] = (
            f"UNTRUSTWORTHY — {ntimeout}/{total_runs} runs timed out. Re-run on an "
            "idle machine; do not treat these positives as failures.")
    report = {"skill": SKILL, "model": MODEL, "summary": summary, "results": out}
    json.dump(report, open(sys.argv[2], "w"), indent=2, ensure_ascii=False)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
