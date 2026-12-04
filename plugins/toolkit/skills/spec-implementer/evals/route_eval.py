#!/usr/bin/env python3
"""Side-by-side routing eval: run each query in a sandbox that has the real
competing skills installed, and record which skill (if any) actually fires."""
import json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SANDBOX = sys.argv[1]
EVALSET = sys.argv[2]
TARGET = sys.argv[3]
OUT = sys.argv[4]
MODEL = os.environ.get("EVAL_MODEL", "opus")
WORKERS = int(os.environ.get("EVAL_WORKERS", "3"))

# This repo's own plugins, if installed from the marketplace, load in the sandbox as a stale cached
# copy beside the sandbox copy (same mechanism as plugins/mobile/evals/route.sh). Turn them off.
MARKET = Path(__file__).resolve().parents[5] / ".claude-plugin" / "marketplace.json"
NO_STALE = "{}"
if MARKET.is_file():
    m = json.loads(MARKET.read_text())
    NO_STALE = json.dumps({"enabledPlugins": {f"{p['name']}@{m['name']}": False for p in m["plugins"]}})

# Skills forced by CLAUDE.md / session-start hooks — not the routing decision.
SESSION_START = {"using-superpowers", "superpowers:using-superpowers",
                 "ponytail", "ponytail:ponytail", "task-observer"}


def skills_called(stdout: str):
    out = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") != "assistant":
            continue
        for b in ev.get("message", {}).get("content", []) or []:
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill":
                s = (b.get("input") or {}).get("skill")
                if s:
                    out.append(s)
    return out


def run(item):
    i, q = item
    cmd = ["claude", "-p", q["query"], "--output-format", "stream-json", "--verbose",
           "--include-partial-messages", "--max-turns", "6", "--model", MODEL,
           "--settings", NO_STALE, "--dangerously-skip-permissions"]
    try:
        r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=420)
        called = skills_called(r.stdout)
    except subprocess.TimeoutExpired:
        called = ["<TIMEOUT>"]
    meaningful = [s for s in called if s.split(":")[-1] not in SESSION_START]
    fired = meaningful[0] if meaningful else None
    hit = any(s.split(":")[-1] == TARGET for s in meaningful)
    # positives must fire the target; negatives must not fire it at all.
    ok = hit if q["should_trigger"] else not hit
    res = {"i": i, "query": q["query"][:90], "should_trigger": q["should_trigger"],
           "fired": fired, "all": called, "pass": ok}
    print(("PASS " if ok else "FAIL ") + f"[{i:02d}] want={'Y' if q['should_trigger'] else 'N'} "
          f"got={fired or 'NONE'}", flush=True)
    return res


queries = list(enumerate(json.load(open(EVALSET))))
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    results = sorted(ex.map(run, queries), key=lambda r: r["i"])

passed = sum(r["pass"] for r in results)
json.dump({"target": TARGET, "model": MODEL, "passed": passed,
           "total": len(results), "results": results}, open(OUT, "w"),
          ensure_ascii=False, indent=2)
print(f"\n== {passed}/{len(results)} ==")
