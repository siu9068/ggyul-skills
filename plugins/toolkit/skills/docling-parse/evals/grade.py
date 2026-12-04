"""Grades one behavior run: python3 grade.py <run dir> <truth.json> '<files json>' <config> [fresh_install]

Content goes through verify.py (the same strict check as pipeline.sh); the rest reads the
claude -p stream-json to check the process: docling ran, Sonnet agents did the reading, the main
session never opened an image, and a fresh install happened when the row asked for one. Writes
<run>/grading.json in skill-creator's schema and copies the result markdown into <run>/outputs/.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

run, truth_path, files, config = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.argv[3]), sys.argv[4]
fresh = len(sys.argv) > 5 and sys.argv[5] == "true"
box = run / "box"
VERIFY = Path(__file__).with_name("verify.py")
events = []
for line in (run / "raw.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
    try:
        events.append(json.loads(line))
    except ValueError:
        pass

tool_uses, sub_models = [], set()   # tool_uses: (parent_tool_use_id, name, input)
for ev in events:
    if ev.get("type") != "assistant":
        continue
    if ev.get("parent_tool_use_id"):
        sub_models.add(ev.get("message", {}).get("model", ""))
    for c in ev.get("message", {}).get("content", []) or []:
        if c.get("type") == "tool_use":
            tool_uses.append((ev.get("parent_tool_use_id"), c.get("name"), c.get("input") or {}))
result = next((ev for ev in reversed(events) if ev.get("type") == "result"), {})
(run / "outputs").mkdir(exist_ok=True)
(run / "outputs" / "final_reply.txt").write_text(str(result.get("result", "")), encoding="utf-8")

checks = []


def check(text, passed, evidence):
    checks.append({"text": text, "passed": bool(passed), "evidence": evidence})


check("헤드리스 실행이 오류 없이 끝났다 (마지막 result 이벤트 is_error == false)",
      result and result.get("is_error") is False, f"is_error={result.get('is_error')} subtype={result.get('subtype')}")

tracked = set(subprocess.run(["git", "-C", str(box), "ls-files"], capture_output=True, text=True).stdout.split())
new_md = [p for p in box.rglob("*.md") if ".claude" not in p.parts and str(p.relative_to(box)) not in tracked
          and p.name != "docling.md" and "pages" not in p.parts and "prompts" not in p.parts]
for f in files:
    stem = Path(f).stem
    target = box / "fx" / f"{stem}_parsed" / f"{stem}.md"
    # A baseline has no fixed output path; grade the new markdown that names the sample, if any.
    md = target if target.exists() else next((p for p in new_md if stem in p.name), None)
    check(f"[{f}] 결과 파일 fx/{stem}_parsed/{stem}.md 가 있다", target.exists(),
          f"new md: {[str(p.relative_to(box)) for p in new_md]}")
    if md:
        shutil.copyfile(md, run / "outputs" / f"{stem}.md")
    v = subprocess.run([sys.executable, str(VERIFY), str(md or target), str(truth_path), f], capture_output=True, text=True)
    check(f"[{f}] 정답지 대조 100% (본문, 표, 순서, 그림 숫자의 값, 라벨, 단위, 군더더기 없음)", v.returncode == 0,
          v.stdout.strip()[-600:])

bash_cmds = [i.get("command", "") for p, n, i in tool_uses if n == "Bash" and p is None]
check("docling으로 변환했다 (parse.py extract 또는 docling 실행)",
      any("parse.py" in c and "extract" in c or "docling" in c for c in bash_cmds),
      next((c[:160] for c in bash_cmds if "docling" in c or "parse.py" in c), "no docling command"))
agents = [i for p, n, i in tool_uses if n in ("Agent", "Task") and p is None]
sonnet_agents = [a for a in agents if "sonnet" in str(a.get("model", "")).lower()]
check("판독과 교정에 Sonnet 서브에이전트를 썼다 (Agent model=sonnet, 응답 모델이 sonnet)",
      sonnet_agents and any("sonnet" in m for m in sub_models),
      f"agents={len(agents)} sonnet={len(sonnet_agents)} sub_models={sorted(m for m in sub_models if m)}")
img_reads = [i.get("file_path") for p, n, i in tool_uses
             if n == "Read" and p is None and re.search(r"\.(png|jpe?g)$", str(i.get("file_path", "")), re.I)]
check("메인 세션이 그림, 페이지 이미지를 직접 열지 않았다", not img_reads, f"main image reads={img_reads}")
hand_edits = [i.get("file_path") for p, n, i in tool_uses
              if n in ("Edit", "Write") and p is None and "_parsed/" in str(i.get("file_path", ""))
              and not re.search(r"/(numbers|fixes)/\d{3}\.json$", str(i.get("file_path", "")))]
check("메인 세션이 결과 파일을 손으로 고치지 않았다", not hand_edits, f"edits={hand_edits}")
if fresh and config == "with_skill":
    py = run / "venv" / "bin" / "python"
    ok = py.exists() and subprocess.run([str(py), "-c", "import docling"], capture_output=True).returncode == 0
    check("docling이 없던 상태에서 최초 1회 설치했다 (지정 venv에 docling import 가능)", ok, f"venv ok={ok}")

passed = sum(c["passed"] for c in checks)
tools = {}
for p, n, i in tool_uses:
    tools[n] = tools.get(n, 0) + 1
json.dump({"expectations": checks,
           "summary": {"passed": passed, "failed": len(checks) - passed, "total": len(checks),
                       "pass_rate": round(passed / len(checks), 2)},
           "execution_metrics": {"tool_calls": tools, "total_tool_calls": sum(tools.values()),
                                 "cost_usd": result.get("total_cost_usd"), "num_turns": result.get("num_turns")}},
          open(run / "grading.json", "w"), ensure_ascii=False, indent=2)
print(f"{run.parent.parent.name}/{config}: {passed}/{len(checks)}")
