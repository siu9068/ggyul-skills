#!/usr/bin/env python3
"""Routing eval for the artifact-sync set + backlog-creator. One run set scores every skill in OURS.

usage: route_eval.py <sandbox> <trigger-eval.json> <out.json>
pass = expected skill in OURS and it is the first meaningful Skill call,
       or expected outside OURS and the first meaningful call is not in OURS.
The first call is what matters: artifact-sync and init legitimately call workers later.
Isolation: no MCP servers, no Artifact tools, so a run can never publish to a real canvas or write to Jira.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SANDBOX, EVALSET, OUT = sys.argv[1:4]
MODEL = os.environ.get("EVAL_MODEL", "opus")
WORKERS = int(os.environ.get("EVAL_WORKERS", "3"))
OURS = {"artifact-sync", "artifact-sync-init", "artifact-sync-status", "artifact-sync-pull",
        "artifact-sync-push", "artifact-sync-export", "artifact-sync-docs", "backlog-creator"}
SESSION_START = {"using-superpowers", "ponytail"}
MARKET = Path(__file__).resolve().parents[5] / ".claude-plugin" / "marketplace.json"
m = json.loads(MARKET.read_text())
NO_STALE = json.dumps({"enabledPlugins": {f"{p['name']}@{m['name']}": False for p in m["plugins"]}})


def run(item):
    i, q = item
    cmd = ["claude", "-p", q["query"], "--output-format", "stream-json", "--verbose",
           "--include-partial-messages", "--max-turns", "6", "--model", MODEL,
           "--settings", NO_STALE, "--dangerously-skip-permissions",
           "--strict-mcp-config", "--mcp-config", "{\"mcpServers\":{}}",
           "--disallowedTools", "Artifact", "ArtifactData", "ArtifactComments"]
    called, final = [], None
    try:
        r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=420)
        for line in r.stdout.splitlines():
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            final = ev
            if ev.get("type") == "assistant":
                for b in ev.get("message", {}).get("content", []) or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill":
                        called.append((b.get("input") or {}).get("skill", ""))
    except subprocess.TimeoutExpired:
        return {"i": i, "query": q["query"][:80], "expect": q["expect"], "fired": "TIMEOUT", "pass": None}
    names = [s.split(":")[-1] for s in called if s.split(":")[-1] not in SESSION_START]
    fired = names[0] if names else "NONE"
    ok = fired == q["expect"] if q["expect"] in OURS else fired not in OURS
    print(("PASS " if ok else "FAIL ") + f"[{i:02d}] want={q['expect']} got={fired} all={names}", flush=True)
    return {"i": i, "query": q["query"][:80], "expect": q["expect"], "fired": fired, "all": names, "pass": ok,
            "is_error": (final or {}).get("is_error")}


qs = list(enumerate(json.load(open(EVALSET))))
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    res = sorted(ex.map(run, qs), key=lambda r: r["i"])
scored = [r for r in res if r["pass"] is not None]
json.dump({"model": MODEL, "passed": sum(r["pass"] for r in scored), "scored": len(scored),
           "timeouts": len(res) - len(scored), "results": res}, open(OUT, "w"), ensure_ascii=False, indent=2)
print(f"\n== {sum(r['pass'] for r in scored)}/{len(scored)} (timeouts {len(res) - len(scored)}) ==")
