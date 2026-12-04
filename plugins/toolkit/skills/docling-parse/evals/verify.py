"""Strict check of one parse result against the answer key.

  python3 verify.py <result.md> <truth.json> <sample file name>

Every text, table row, order constraint and picture number in truth.json is one check; the run is
perfect only when all pass. Picture blocks are also checked for extra values (hallucinations) and
for numbers whose label or unit is wrong. Exit 0 only on 100%.
"""

import html
import json
import re
import sys
from pathlib import Path

md_path, truth_path, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
truth = json.loads(truth_path.read_text(encoding="utf-8"))[name]
md = md_path.read_text(encoding="utf-8") if md_path.exists() else ""
norm = lambda s: re.sub(r"\s+", " ", html.unescape(s.replace("\\_", "_").replace("\\|", "|"))).strip()

# ---- split result into picture blocks and body
blocks, body_lines, cur = [], [], None
for line in md.splitlines():
    m = re.match(r"\*\*그림 속 숫자\*\* \((pictures/\d{3}\.png)", line) or \
        re.match(r"\*그림 속 숫자 (없음|판독 실패) \((pictures/\d{3}\.png)\)\*$", line)
    if m:
        cur = {"id": m.group(m.lastindex), "rows": [], "status": "numbers" if line.startswith("**") else m.group(1)}
        blocks.append(cur)
        continue
    if cur is not None and cur["status"] == "numbers" and (line.startswith(("|", ">")) or not line.strip()):
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) == 3 and cells[0] != "항목" and not set(cells[1]) <= set("-: "):
            cur["rows"].append({"label": cells[0], "value": cells[1], "unit": cells[2]})
        continue
    cur = None
    body_lines.append(line)
body = norm("\n".join(body_lines))
md_rows = [[norm(c) for c in re.split(r"(?<!\\)\|", l.strip())[1:-1]] for l in body_lines if l.strip().startswith("|")]

results = []


def check(kind, item, ok, why=""):
    results.append((ok, kind, item, why))


check("file", str(md_path.name), bool(md), "result markdown missing" if not md else "")
check("resolved", "파싱 확인 필요 없음", "## 파싱 확인 필요" not in md, "merge left unresolved items")

for t in truth["texts"]:
    check("text", t, norm(t) in body, "not found verbatim in body")


def row_in(row, rows):
    want = [norm(c) for c in row]
    return any(want == r[i:i + len(want)] for r in rows for i in range(len(r) - len(want) + 1))


for table in truth["tables"]:
    for row in table:
        check("table", " | ".join(row), row_in(row, md_rows), "no Markdown table row with these cells")

heads = [norm(l.lstrip("#")) for l in md.splitlines() if l.startswith("#")]
for h in truth.get("headings", []):
    check("heading", h, norm(h) in heads, "not a Markdown heading")

last = 0
for s in truth["order"]:
    at = norm(md).find(norm(s), last)
    check("order", s, at >= 0, "missing or out of order")
    last = at if at >= 0 else last

# ---- pictures: assign each truth picture to the block sharing most values
def values_of(p):
    vals = set()
    for n in p["numbers"]:
        vals.add(n["value"]); vals.update(n.get("alt", [])); vals.update(n.get("accept", []))
    return vals


free = list(blocks)
for p in sorted(truth["pictures"], key=lambda p: -len(p["numbers"])):
    want = values_of(p)
    if not p["numbers"]:
        empty = next((b for b in free if b["status"] != "numbers" and "없음" in b["status"]), None)
        check("picture", f"{p['name']}: 숫자 없음", empty is not None, "no empty picture block left")
        if empty:
            free.remove(empty)
        continue
    best = max(free, key=lambda b: len(want & {r["value"] for r in b["rows"]}), default=None)
    if best is None or not want & {r["value"] for r in best["rows"]}:
        check("picture", p["name"], False, "no picture block carries its numbers")
        for n in p["numbers"]:
            if not n.get("optional"):
                check("number", f"{p['name']} {n['value']}", False, "picture not read")
        continue
    free.remove(best)
    rows = best["rows"]
    for n in p["numbers"]:
        hits = [r for r in rows if r["value"] == n["value"] or r["value"] in n.get("accept", [])]
        if not hits and n.get("alt") and all(any(r["value"] == a for r in rows) for a in n["alt"]):
            hits = [r for r in rows if r["value"] in n["alt"]]
        if not hits:
            if not n.get("optional"):
                check("number", f"{p['name']} {n['value']}", False,
                      f"value absent; block {best['id']} has {[r['value'] for r in rows]}")
            continue
        label = " ".join(r["label"] for r in hits).lower()
        bad_label = [g for g in n["label"] if not any(tok.lower() in label for tok in g)]
        unit_ok = not n["unit"] or any(n["unit"] in r["unit"] or n["unit"] in r["label"] for r in hits)
        why = (f"label '{label}' lacks {bad_label}" if bad_label else "") + \
              ("" if unit_ok else f" unit '{hits[0]['unit']}' != '{n['unit']}'")
        check("number", f"{p['name']} {n['value']}", not bad_label and unit_ok, why.strip())
    extra = [r["value"] for r in rows if r["value"] not in want]
    check("no-extra", p["name"], not extra, f"values not in the picture: {extra}")
for b in free:
    if b["status"] == "numbers" or "실패" in b["status"]:
        check("picture", f"block {b['id']}", False, f"unexpected picture block ({b['status']}) {[r['value'] for r in b['rows']]}")

passed = sum(r[0] for r in results)
for ok, kind, item, why in results:
    if not ok:
        print(f"  FAIL {kind:9} {item[:70]}  ({why})")
print(f"{name}: {passed}/{len(results)} {'PERFECT' if passed == len(results) else ''}".rstrip())
sys.exit(0 if passed == len(results) else 1)
