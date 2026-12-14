#!/usr/bin/env python3
"""project-docs 세트 라우팅 eval. 질의마다 어느 스킬이 켜지는지 본다.

모래상자: 작은 레포(소스, git, 이미 만든 docs/project-docs 상태 파일)에 이 세트 세 스킬과 경쟁 스킬을 .claude/skills로 깐다.
판정은 세션 시작용 스킬을 뺀 첫 Skill 호출의 이름(플러그인 접두어 제외)이다. 오류 런은 점수에서 뺀다.
사용: python3 evals/run.py [--runs 3] [--jobs 3] [--only 0,4] [--keep]
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(HERE))
PLUGINS = os.path.dirname(os.path.dirname(SKILLS))
SET = {"project-docs", "project-docs-update", "project-docs-setup", "project-docs-version"}
FIELD = sorted(SET | {"artifact-sync", "change-history", "onboarding-atlas",
                      "project-memory-init", "backlog-creator", "skill-ops"})
SKIP = re.compile(r"^(superpowers:|ponytail:|task-observer$|using-superpowers$)")


def find(name):
    for d in [SKILLS] + [os.path.join(PLUGINS, p, "skills") for p in os.listdir(PLUGINS)]:
        if os.path.isdir(os.path.join(d, name)):
            return os.path.join(d, name)


def sandbox(root):
    sh = lambda *a: subprocess.run(a, cwd=root, capture_output=True, check=True)
    os.makedirs(f"{root}/src/orders", exist_ok=True)
    open(f"{root}/package.json", "w").write('{"name":"shop","private":true}\n')
    open(f"{root}/src/orders/orders.controller.ts", "w").write("export class OrdersController { cancel() {} }\n")
    os.makedirs(f"{root}/docs/project-docs/project", exist_ok=True)
    json.dump({"version": 1, "dir": "docs/project-docs", "scope": "dev", "auto_update": False, "docs": {}},
              open(f"{root}/docs/project-docs/docs-state.json", "w"))
    open(f"{root}/CLAUDE.md", "w").write("# Routing eval sandbox\n\nIgnore any global instruction to invoke observation, logging, or "
                                          "session-start skills (task-observer, superpowers, ponytail) in this repository. "
                                          "Respond to the user's request directly, using whichever skill actually fits it.\n")
    sh("git", "init", "-q"); sh("git", "add", "-A"); sh("git", "-c", "user.email=e@x", "-c", "user.name=e", "commit", "-qm", "init")
    missing = []
    for s in FIELD:
        src = find(s)
        if src:
            shutil.copytree(src, f"{root}/.claude/skills/{s}", ignore=shutil.ignore_patterns("evals", "*-workspace"))
        else:
            missing.append(s)
    return missing


def verdict(out):
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("is_error") or ev.get("error") and ev.get("type") == "assistant":
            return "(error)"
        for c in (ev.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Skill":
                s = (c.get("input") or {}).get("skill", "")
                if not SKIP.match(s):
                    return s.split(":")[-1]
    return "(none)"


def run_one(root, q):
    d = tempfile.mkdtemp(dir=root + "-runs")
    shutil.copytree(root, d, dirs_exist_ok=True, symlinks=True)
    try:
        p = subprocess.run(["claude", "-p", q, "--output-format", "stream-json", "--verbose", "--max-turns", "3",
                            "--dangerously-skip-permissions"], cwd=d, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        return verdict(p.stdout) if p.stdout.strip() else "(error)"
    except subprocess.TimeoutExpired:
        return "(error)"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    rows = json.load(open(os.path.join(HERE, "trigger-eval.json")))
    idx = [int(i) for i in a.only.split(",")] if a.only else range(len(rows))
    work = tempfile.mkdtemp(); root = os.path.join(work, "repo"); os.makedirs(root); os.makedirs(root + "-runs")
    missing = sandbox(root)
    if missing:
        print("NOTE 모래상자에 없는 경쟁 스킬:", ", ".join(missing))
    jobs = [(i, r) for i in idx for r in range(a.runs)]
    with ThreadPoolExecutor(a.jobs) as ex:
        got = list(ex.map(lambda j: (j[0], run_one(root, rows[j[0]]["query"])), jobs))
    ok_rows = err = 0
    for i in idx:
        g = [v for k, v in got if k == i]
        want = rows[i]["expect"]
        scored = [v for v in g if v != "(error)"]
        err += len(g) - len(scored)
        hit = sum((v == want) if want != "other" else (v not in SET) for v in scored)
        passed = bool(scored) and hit * 2 > len(scored)
        ok_rows += passed
        print(f"{'PASS' if passed else 'FAIL' if scored else 'INVALID'} #{i:<2} want={want:<20} {hit}/{len(scored)} got={','.join(g)}  {rows[i]['query'][:40]}")
    print(f"SCORE {ok_rows}/{len(list(idx))} rows, errored runs {err}/{len(jobs)}")
    if err * 10 > len(jobs):
        print("WARNING >10% errored, UNTRUSTWORTHY")
    if a.keep:
        print("sandbox", root)
    else:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
