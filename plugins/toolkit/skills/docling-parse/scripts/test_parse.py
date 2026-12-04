"""Self-check for parse.py's stdlib half (fixes, cross-check, merge): python3 scripts/test_parse.py"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import parse  # noqa: E402

# ---- apply_fixes: whitespace-tolerant replace, block moves, inserts, ambiguous anchors rejected
md = "# T\n\n| a   |  6203 |\n|---|---|\n| b | 2 |\n\nleft col\n\n## bottom\n\nright col\n\ncap"
out, applied, rejected = parse.apply_fixes(md, [
    {"op": "replace", "find": "| a | 6203 |", "replace": "| a | 6,203 |"},
    {"op": "move", "block": "## bottom", "after": "cap"},
    {"op": "insert", "text": "missing para", "after": "right col"},
    {"op": "replace", "find": "col", "replace": "x"},
])
assert applied == 3 and len(rejected) == 1 and "2 places" in rejected[0]["why"], rejected
assert out.endswith("right col\n\nmissing para\n\ncap\n\n## bottom") and "| a | 6,203 |" in out, out

# ---- digits: commas dropped, a minus kept only where it is a sign
assert parse.digits("-2.7% AB-1034-55 2026-10-12 6,203") == ["-2.7", "1034", "55", "2026", "10", "12", "6203"]

# ---- cross_check: label digits count as covered, units need a source, verified silences, '?' flags
row = lambda v, l="", u="": {"value": v, "label": l, "unit": u}
pic = lambda ocr, text="", ctx="": {"ocr": ocr, "ocr_text": text, "context": ctx, "caption": ""}
cc = lambda data, p, rechecked=False: parse.cross_check(data, p, rechecked)
assert cc({"numbers": [row("2,450", "2라인 출하량", "톤")]}, pic(["2450", "2"], ctx="출하량 (톤)")) == {}
assert cc({"numbers": [row("2,4?0")]}, pic(["2450"]))["unconfirmed"] == ["2,4?0"]
assert cc({"numbers": [row("2.7%")]}, pic(["-2.7"]))["unconfirmed"] == ["2.7%"]
assert cc({"numbers": [row("980")]}, pic(["980", "77"]))["ocr_only"] == ["77"]
assert cc({"numbers": [row("980", u="MWh")]}, pic(["980"], "980 kWh"))["units"] == ["MWh"]
assert cc({"numbers": [row("980")], "verified": True}, pic(["77"]))["ocr_only"] == ["77"], "a first read cannot self-verify"
assert cc({"numbers": [row("980")], "verified": True}, pic(["77"]), rechecked=True) == {}
assert parse.changes_numbers({"op": "replace", "find": "| 대구 | 6203 |", "replace": "| 대구 | 6,203 |"}) is True
assert parse.changes_numbers({"op": "replace", "find": "지역별", "replace": "## 지역별"}) is False
assert parse.changes_numbers({"op": "replace", "find": "-27%", "replace": "-2.7%"}) is True

# ---- pair_suspects: a value nearer another row's label is flagged; a clean chart is not
bars = [["1분기", 100, 500], ["2분기", 300, 500], ["3분기", 500, 500], ["2,450", 100, 300], ["3,100", 300, 200],
        ["1,980", 500, 350]]
good = [row("2,450", "1분기 출하량"), row("3,100", "2분기 출하량"), row("1,980", "3분기 출하량")]
swap = [row("3,100", "1분기 출하량"), row("2,450", "2분기 출하량"), row("1,980", "3분기 출하량")]
assert parse.pair_suspects(good, bars) == [], parse.pair_suspects(good, bars)
assert parse.pair_suspects(swap, bars) == ["1분기 출하량=3,100", "2분기 출하량=2,450"], parse.pair_suspects(swap, bars)
assert cc({"numbers": [row("12,40")]}, pic(["1240"]))["unconfirmed"] == ["12,40"], "a broken thousands group is a misread"
assert parse.changes_numbers({"op": "insert", "text": "그림 3. 월별 추이", "after": "x"}) is False
assert parse.changes_numbers({"op": "insert", "text": "합계 7,310", "after": "x"}) is True

# ---- context_of: stops at another picture and at the next section's heading
lines = ["# 메모", "첫 그림 설명", "![Image](pictures/001.png)", "영수증 첨부", "![Image](pictures/002.png)",
         "# 다음 슬라이드", "딴 얘기"]
assert parse.context_of(lines, "](pictures/002.png)") == "영수증 첨부", parse.context_of(lines, "](pictures/002.png)")
lines = ["# 운영", "첫 그림 설명", "![Image](pictures/001.png)", "그림 1. 가입자", "영수증 첨부", "![Image](pictures/002.png)"]
assert parse.context_of(lines, "](pictures/001.png)") == "# 운영 / 첫 그림 설명 / 그림 1. 가입자"


def merge(out: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(Path(parse.__file__)), "merge", str(out)], capture_output=True, text=True)


with tempfile.TemporaryDirectory() as d:
    out = Path(d)
    for sub in ("numbers", "fixes", "pages"):
        (out / sub).mkdir()
    (out / "pages" / "001.md").write_text("# 보고서\n\n![Image](pictures/001.png)\n\n그림 1. 수위계\n\n본문 W45,600\n\n"
                                         "![Image](pictures/002.png)", encoding="utf-8")
    (out / "pages" / "002.md").write_text("![Image](pictures/003.png)\n\n| 지역 | 판매량 |\n|---|---|\n| 대구 | 6203 |",
                                         encoding="utf-8")
    pics = [{"id": "001", "file": "pictures/001.png", "skip": None, "ocr": ["00731.6"], "ocr_text": "00731.6 kWh"},
            {"id": "002", "file": "pictures/002.png", "skip": "too small"},
            {"id": "003", "file": "pictures/003.png", "skip": None, "ocr": []}]
    (out / "pictures.json").write_text(json.dumps({"stem": "r", "pictures": pics, "proof_pages": ["001", "002"]}),
                                       encoding="utf-8")
    (out / "numbers" / "001.json").write_text(json.dumps(
        {"numbers": [{"label": "A|B", "value": "00731.6", "unit": "kWh"}], "note": ""}), encoding="utf-8")
    (out / "fixes" / "001.json").write_text(json.dumps({"fixes": []}), encoding="utf-8")

    r = merge(out)
    md = (out / "r.md").read_text(encoding="utf-8")
    check = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert r.returncode == 3 and set(check["pictures"]) == {"003"} and check["pages"] == {"002": {"unread": True}}, r.stdout
    assert "| A\\|B | 00731.6 | kWh |" in md and md.index("그림 1. 수위계") < md.index("00731.6") < md.index("본문"), md
    assert "그림 속 숫자 판독 실패 (pictures/003.png)" in md and "pictures/002.png)*" not in md, md
    assert md.rstrip().endswith("- pictures/003.png: 판독 결과 없음") and "## 파싱 확인 필요" in md, md

    (out / "numbers" / "003.json").write_text(json.dumps({"numbers": [], "note": "데이터 라벨 없음"}), encoding="utf-8")
    (out / "fixes" / "001.json").write_text(json.dumps(
        {"fixes": [{"op": "replace", "find": "본문 W45,600", "replace": "본문 ₩45,600"}]}), encoding="utf-8")
    (out / "fixes" / "002.json").write_text(json.dumps(
        {"fixes": [{"op": "replace", "find": "| 대구 | 6203 |", "replace": "| 대구 | 6,208 |"}]}), encoding="utf-8")
    r = merge(out)   # 6203 -> 6,208 overrules docling's digits: applied, but held for a second look
    check = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert r.returncode == 3 and list(check["pages"]) == ["002"] and check["pages"]["002"]["confirm"], r.stdout
    (out / "fixes" / "002.json").write_text(json.dumps(
        {"fixes": [{"op": "replace", "find": "| 대구 | 6203 |", "replace": "| 대구 | 6,203 |"}], "verified": True}),
        encoding="utf-8")
    r = merge(out)
    md = (out / "r.md").read_text(encoding="utf-8")
    assert r.returncode == 0 and "page_fixes=2" in r.stdout, r.stdout
    r = merge(out)   # idempotent: an earlier recheck keeps counting after a clean merge
    assert r.returncode == 0, r.stdout
    # a numeric fix first made in a recheck round cannot ride on that round's `verified`
    (out / "fixes" / "002.json").write_text(json.dumps(
        {"fixes": [{"op": "replace", "find": "| 대구 | 6203 |", "replace": "| 대구 | 6,203 |"},
                   {"op": "replace", "find": "| 지역 | 판매량 |", "replace": "| 지역 | 판매량 2026 |"}], "verified": True}),
        encoding="utf-8")
    r = merge(out)
    check = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert r.returncode == 3 and [f["replace"] for f in check["pages"]["002"]["confirm"]] == ["| 지역 | 판매량 2026 |"], r.stdout
    # a picture first read in the recheck round is still cross-checked against OCR
    (out / "numbers" / "003.json").write_text(json.dumps({"numbers": [{"label": "x", "value": "999"}], "verified": True}),
                                              encoding="utf-8")
    merge(out)
    check = json.loads((out / "check.json").read_text(encoding="utf-8"))
    assert check["pictures"]["003"]["unconfirmed"] == ["999"], check
    assert "본문 ₩45,600" in md and "| 대구 | 6,203 |" in md and "파싱 확인 필요" not in md, md
    assert "그림 속 숫자 없음 (pictures/003.png)*\n\n*판독 메모: 데이터 라벨 없음*" in md, md
    assert md.count("00731.6") == 1, "merge must rebuild from the pages, not stack on the last output"

print("ok")
