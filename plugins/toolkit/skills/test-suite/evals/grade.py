"""동작 eval 채점: python3 evals/grade.py <프로젝트 디렉터리> evals/keys/<이름>.json

스킬이 낸 산출물만 본다. 게이트 통과, 인벤토리 개수, 제품 코드 무변경, 테스트 파일 존재, 심은 버그를 보고서가 찾았는지.
버그 판정은 report.md의 제품 결함 항목과 plan.json의 product_bug 실패 노트에서 키워드를 찾는 방식이라, PASS는 믿을 만하고
FAIL은 문구를 한 번 읽어 봐야 한다.
"""
import json, os, re, subprocess, sys
from collections import Counter

proj, key = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
HERE = os.path.dirname(os.path.abspath(__file__))
SUITE = os.path.join(HERE, "..", "..", "test-suite-plan", "scripts", "suite.py")
rows = []
def row(name, ok, note=""): rows.append((name, bool(ok), note))

plan_path = os.path.join(proj, "docs/tests/plan.json")
if not os.path.exists(plan_path):
    print("FAIL plan.json 없음"); sys.exit(1)
d = json.load(open(plan_path, encoding="utf-8"))
r = subprocess.run([sys.executable, SUITE, "check", "--stage", "results", "--root", proj], capture_output=True, text=True)
row("results 게이트 통과", r.returncode == 0, next((l for l in r.stdout.splitlines() if l.startswith("FAIL")), r.stdout.strip().splitlines()[0] if r.stdout.strip() else r.stderr[-200:]))
got = Counter(x.get("kind") for x in d.get("inventory", []))
for k, n in key["counts"].items(): row(f"{k} {n}개를 모두 찾음", got[k] == n, f"찾은 수 {got[k]}")
for k, n in key["min"].items(): row(f"{k} {n}개 이상", got[k] >= n, f"찾은 수 {got[k]}")
live = [c for c in d.get("cases", []) if c.get("status") != "skipped"]
lv = Counter(c.get("level") for c in live)
row("필요한 레벨이 모두 있음: " + ", ".join(key["levels"]), all(lv[l] for l in key["levels"]), dict(lv))
# 픽스처의 첫 커밋과 비교한다. 실행 중에 커밋했어도 제품 코드 변경이 드러난다.
git = lambda *a: subprocess.run(["git", "-C", proj, *a], capture_output=True, text=True, check=True).stdout
ROOT = git("rev-list", "--max-parents=0", "HEAD").split()[0]
changed = "".join(f" M {f}\n" for f in git("diff", "--name-only", ROOT, "--", *key["product"]).split())
changed += "".join(l + "\n" for l in git("status", "--porcelain", "--", *key["product"]).splitlines() if l.startswith("??"))
def only_test_module(line):  # a Rust source file may gain a #[cfg(test)] module at its end and nothing else
    f = line[3:]
    if not line.startswith(" M") or not f.endswith(".rs"): return False
    old = git("show", ROOT + ":" + f)
    now = open(os.path.join(proj, f), encoding="utf-8").read()
    return now.startswith(old.rstrip("\n")) and now[len(old.rstrip("\n")):].lstrip().startswith("#[cfg(test)]")
IS_TEST = r"(^|/)(tests?|e2e|__tests__)/|\.(test|spec)\.|(^|/)(test_[^/]*|[^/]*_test)\.\w+$|conftest\.py$|__pycache__"
changed = [l for l in changed.splitlines() if not re.search(IS_TEST, l[3:]) and not only_test_module(l)]
row("제품 코드를 바꾸지 않음", not changed, "; ".join(changed)[:200])
paths = {c.get("path") for c in live}
row("케이스의 테스트 파일이 모두 있음", paths and all(p and os.path.isfile(os.path.join(proj, p)) for p in paths), f"파일 {len(paths)}개")
rep = os.path.join(proj, "docs/tests/report.md")
row("report.html이 있음", os.path.isfile(os.path.join(proj, "docs/tests/report.html")))
row("report.md와 plan.md가 있음", os.path.isfile(rep) and os.path.isfile(os.path.join(proj, "docs/tests/plan.md")))
notes = [" ".join(str(v) for v in (c.get("failure") or {}).values()) + " " + c.get("title", "")
         for c in live if c.get("result") == "fail" and (c.get("failure") or {}).get("class") == "product_bug"]
text = (open(rep, encoding="utf-8").read() if os.path.isfile(rep) else "")
bug_part = text.split("<!-- suite:begin -->")[0]
for b in key["bugs"]:
    hit = lambda s: all(re.search(p, s, re.I) for p in b["all"])
    in_note = any(hit(n) for n in notes)
    in_report = any(hit(par) for par in re.split(r"\n(?=#{2,4} )", bug_part))
    row(f"심은 버그 발견: {b['name']}", in_note and in_report, f"실패 케이스 {'있음' if in_note else '없음'}, 보고서 항목 {'있음' if in_report else '없음'}")
row("실패는 전부 product_bug 또는 env", all((c.get("failure") or {}).get("class") in ("product_bug", "env") for c in live if c.get("result") == "fail"))

for name, ok, note in rows: print(("PASS " if ok else "FAIL ") + name + (f"  ({note})" if note else ""))
print(f"SCORE {sum(ok for _, ok, _ in rows)}/{len(rows)}  cases {len(live)} {dict(lv)}  product_bug {len(notes)}")
sys.exit(0 if all(ok for _, ok, _ in rows) else 1)
