#!/usr/bin/env python3
"""motion-gallery.html 의 TECHNIQUES 배열 -> motion-catalog.json.

갤러리 HTML은 140KB라 매번 컨텍스트에 읽을 수 없다. 이 스크립트가 기계 필드만
뽑아 두면 스킬은 JSON만 읽는다.

  python3 extract-catalog.py            # 재생성 (guidance 필드 보존)
  python3 extract-catalog.py --check    # id 드리프트만 보고, 파일은 안 건드림

guidance 필드(useFor / avoidFor / reduced)는 손으로 쓴 것이라 추출 대상이 아니다.
재생성 시 기존 JSON에서 id로 찾아 그대로 옮긴다.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "assets" / "motion-gallery.html"
OUT = HERE.parent / "references" / "motion-catalog.json"
TABLE = HERE.parent / "references" / "motion-catalog.md"

ENTRY = re.compile(
    r"\{id:'(?P<id>[^']+)',n:'(?P<n>[^']+)',t:'(?P<t>[^']*)',"
    r"tags:\[(?P<tags>[^\]]*)\],diff:(?P<diff>\d+),perf:'(?P<perf>[^']+)',"
    r"code:\s*`(?P<code>.*?)`\}",
    re.S,
)
GUIDANCE = ("useFor", "avoidFor", "reduced")


def parse(html: str) -> list[dict]:
    start = html.find("const TECHNIQUES=[")
    if start < 0:
        sys.exit("TECHNIQUES 배열을 못 찾았다 — 갤러리 구조가 바뀌었는지 확인해라.")
    block = html[start : html.find("\n];", start)]
    out = []
    for m in ENTRY.finditer(block):
        out.append(
            {
                "id": m["id"],
                "no": m["n"],
                "name": m["t"],
                "tags": re.findall(r"'([^']+)'", m["tags"]),
                "diff": int(m["diff"]),
                "perf": m["perf"],
                "code": m["code"],
            }
        )
    return out


def main() -> None:
    fresh = parse(SRC.read_text(encoding="utf-8"))
    if not fresh:
        sys.exit("0개 파싱됨 — 정규식이 갤러리 포맷과 어긋났다.")

    old = {e["id"]: e for e in json.loads(OUT.read_text(encoding="utf-8"))} if OUT.exists() else {}
    added = [e["id"] for e in fresh if e["id"] not in old]
    removed = [i for i in old if i not in {e["id"] for e in fresh}]
    missing = [e["id"] for e in fresh if not old.get(e["id"], {}).get("useFor")]

    if "--check" in sys.argv:
        print(f"기법 {len(fresh)}개 / 커밋된 카탈로그 {len(old)}개")
        for label, ids in (("신규", added), ("사라짐", removed), ("guidance 없음", missing)):
            if ids:
                print(f"  {label}: {', '.join(ids)}")
        sys.exit(1 if (added or removed or missing) else 0)

    for e in fresh:
        for k in GUIDANCE:
            if k in old.get(e["id"], {}):
                e[k] = old[e["id"]][k]
    OUT.write_text(json.dumps(fresh, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    TABLE.write_text(render_table(fresh), encoding="utf-8")
    print(f"{OUT.name} + {TABLE.name}: {len(fresh)}개 기록 (신규 {len(added)}, 사라짐 {len(removed)})")
    if missing:
        print(f"guidance 미작성: {', '.join(missing)}")


def render_table(entries: list[dict]) -> str:
    """고르기용 요약표. code 스니펫은 JSON에만 있다 — 고른 뒤에 그것만 읽는다."""
    rows = [
        "<!-- scripts/extract-catalog.py 가 생성한다. 직접 고치지 마라 —",
        "     guidance(useFor/avoidFor/reduced)는 motion-catalog.json 에서 고친 뒤 재생성. -->",
        "",
        "# 모션 기법 카탈로그 — 고르기용 요약표",
        "",
        f"기법 {len(entries)}개. **avoidFor 는 조언이 아니라 하드룰이다** — 걸리면 그 기법은 후보에서 뺀다.",
        "구현 코드 스니펫과 reduced-motion 폴백은 `motion-catalog.json` 에 있다. 기법을 고른 뒤 그 id만 읽어라.",
        "",
        "| id | 이름 | 태그 | 성능 | 난이도 | 쓸 곳 | 쓰지 말 곳 |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        rows.append(
            "| `{id}` | {name} | {tags} | {perf} | {diff} | {use} | {avoid} |".format(
                id=e["id"],
                name=e["name"],
                tags=" · ".join(e["tags"]),
                perf=e["perf"],
                diff="●" * e["diff"],
                use=e.get("useFor", "—"),
                avoid=e.get("avoidFor", "—"),
            )
        )
    heavy = [e["id"] for e in entries if e["perf"] == "주의"]
    rows += [
        "",
        "## 성능 게이트",
        "",
        f"`perf: 주의` 는 **{', '.join(f'`{i}`' for i in heavy)}** {len(heavy)}개뿐이다.",
        "이 넷은 사용자 명시 승인 + 실제 측정 없이는 넣지 않는다. 나머지는 게이트 없이 진행해도 된다.",
    ]
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    main()
