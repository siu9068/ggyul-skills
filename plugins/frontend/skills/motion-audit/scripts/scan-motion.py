#!/usr/bin/env python3
"""레포의 모션 코드를 기계적으로 훑는다. 판단은 안 하고 사실만 센다.

  python3 scan-motion.py src/                # 사람이 읽는 요약
  python3 scan-motion.py src/ --json         # 리포트에 넣을 원본

찾는 것 여덟 가지 — 전부 grep 으로 확인 가능한 것들이라 사람이 눈으로 세는 것보다
빠르고 빠짐없다. "이게 문제인가" 의 판단은 스킬이 한다.

뒤의 둘(`dead_unmount`, `orphan_keyframes`)은 **선언은 있는데 실제로는 재생되지 않는 모션**을
찾는다. 서로 다른 세 프로젝트에서 독립적으로 나온 부류라 휴리스틱이라도 값을 한다 —
다만 휴리스틱이므로 후보일 뿐이고, 확정은 코드를 읽어서 한다.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

EXTS = {".css", ".scss", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"}
SKIP = {"node_modules", ".next", "dist", "build", ".git", "coverage", "out"}

# 선언을 먼저 잡고 그 안의 시간값을 전부 찾는다. `.15s` 처럼 앞자리 0이 없는 표기가
# 흔해서 `\d+` 로만 잡으면 15초로 읽는다 — 실제 레포에서 100배 틀린 값이 나왔던 자리다.
DURATION_DECL = re.compile(r"(?:transition|animation)(?:-duration)?\s*:([^;{}]*)")
TIME = re.compile(r"(?<![\w.])(\d*\.?\d+)(ms|s)\b")
TW_DURATION = re.compile(r"\bduration-(\[[^\]]+\]|\d+)")
TW_EASE = re.compile(r"\bease-(\[[^\]]+\])")
# easing 은 duration 과 따로 센다. 리포트 지표가 "duration·easing 값 종류" 인데
# 시간값만 세면 `ease` 와 `cubic-bezier(...)` 가 섞여 있어도 1종으로 보인다.
EASING = re.compile(
    r"(?<![\w-])(cubic-bezier\([^)]*\)|linear\([^)]*\)|steps\([^)]*\)"
    r"|ease-in-out|ease-out|ease-in|ease|linear)(?![\w-])"
)
# 조건부 언마운트 + 진입 트랜지션 = 재생될 수 없는 모션. 요소가 DOM 에 없다가
# 최종 상태로 바로 나타나므로 선언한 전환이 한 번도 안 보인다.
UNMOUNT = re.compile(r"if\s*\(\s*!\s*\w+\s*\)\s*return\s+null|\{\s*\w+\s*&&\s*<")
KEYFRAMES = re.compile(r"@keyframes\s+([\w-]+)\s*\{", re.M)
REDUCED = re.compile(r"prefers-reduced-motion")
# 전역 킬스위치 — 미디어 쿼리 안에서 전체 선택자를 잡는 형태. 이게 있으면 개별 파일에
# prefers-reduced-motion 이 없어도 최소한은 덮인다. 구분하지 않으면 제대로 설정된
# 프로젝트마다 "N개 미대응" 헛경보가 나서 지표를 못 믿게 된다.
GLOBAL_KILL = re.compile(
    r"@media[^{]*prefers-reduced-motion[^{]*\{\s*\*", re.S
)
# reduced-motion 커버리지의 분모라서 넓게 잡아야 한다. Tailwind 의 임의값 유틸리티
# (`transition-[transform,opacity]`, `duration-[200ms]`)를 빼먹으면 모션이 잔뜩 있는
# 파일이 "모션 없음" 으로 집계돼 커버리지가 실제보다 좋아 보인다.
MOTION_ANY = re.compile(
    r"@keyframes|animation\s*:|animation-name|transition\s*:|transition-property"
    r"|\btransition-(?:all|colors|transform|opacity|shadow|none)\b|\btransition-\["
    r"|\bduration-[\d\[]|\bease-[\w\[]|\banimate-[\w\[]"
    r"|motion\.\w|useSpring|useAnimate|gsap\."
)
NON_COMPOSITED = re.compile(
    r"(?:transition|transition-property|animation)\s*:[^;{]*\b(width|height|top|left|right|bottom|margin|padding)\b"
)
TRANSITION_ALL = re.compile(r"\btransition-all\b|transition\s*:\s*all\b")
MODERN = {
    "animation-timeline": re.compile(r"animation-timeline\s*:"),
    "@starting-style": re.compile(r"@starting-style"),
    "anchor-name": re.compile(r"anchor-name\s*:"),
    "scroll-state": re.compile(r"scroll-state\s*\("),
    "view-transition-name": re.compile(r"view-transition-name\s*:"),
}
SUPPORTS = re.compile(r"@supports")


def walk(root: Path):
    for p in root.rglob("*"):
        if p.suffix in EXTS and not (SKIP & set(p.parts)):
            yield p


def keyframe_bodies(text: str) -> dict[str, str]:
    """@keyframes 이름 -> 정규화된 본문. 중괄호를 세어 본문 끝을 찾는다."""
    out = {}
    for m in KEYFRAMES.finditer(text):
        i, depth = m.end(), 1
        while i < len(text) and depth:
            depth += (text[i] == "{") - (text[i] == "}")
            i += 1
        body = re.sub(r"\s+", "", text[m.end() : i - 1]).replace("from{", "0%{").replace("to{", "100%{")
        out[m.group(1)] = body
    return out


def selftest() -> None:
    """픽스처 하나로 여섯 가지 탐지를 전부 확인한다. `python3 scan-motion.py --selftest`"""
    import tempfile

    fixture = {
        "a.css": """
        .x { transition: opacity 0.3s ease; }
        .y { transition: width 200ms ease-out; }
        .z { transition: all 150ms; }
        .m { transition: border-color .15s, box-shadow .15s cubic-bezier(.2,.8,.2,1); }
        @keyframes fadeIn { from { opacity: 0 } to { opacity: 1 } }
        .s { animation-timeline: view(); }
        """,
        "b.css": """
        @keyframes fade-in { 0% { opacity: 0 } 100% { opacity: 1 } }
        @media (prefers-reduced-motion: reduce) { .x { animation: none } }
        """,
        "c.tsx": '<div className="duration-300 ease-[cubic-bezier(.2,.8,.2,1)]" />',
        # 조건부 언마운트 + 진입 트랜지션 = 재생될 수 없는 모션
        "d.tsx": """export function P({ open }: { open: boolean }) {
          if (!open) return null
          return <div style={{ transition: 'opacity 240ms ease-out' }} />
        }""",
    }
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for n, t in fixture.items():
            (root / n).write_text(t)
        r = analyze(root)

    assert r["duration_values"]["300ms"] == 1, r["duration_values"]
    assert r["duration_values"]["200ms"] == 1, r["duration_values"]
    # `.15s` 는 150ms 다. 한 선언 안의 시간값 두 개가 다 세어져야 한다
    assert r["duration_values"]["150ms"] == 3, r["duration_values"]
    # cubic-bezier(.2,.8,.2,1) 안의 숫자를 시간으로 오인하면 안 된다
    assert "2ms" not in r["duration_values"] and "800ms" not in r["duration_values"], r["duration_values"]
    assert r["duration_values"]["tw:duration-300"] == 1, r["duration_values"]
    assert "tw:[cubic-bezier(.2,.8,.2,1)]" in r["easing_values"], r["easing_values"]
    assert r["keyframes_total"] == 2, r["keyframes_total"]
    # from/to 와 0%/100% 는 같은 것으로 묶여야 한다
    assert len(r["keyframes_duplicate_groups"]) == 1, r["keyframes_duplicate_groups"]
    assert len(r["non_composited"]) == 1, r["non_composited"]
    assert len(r["transition_all"]) == 1, r["transition_all"]
    # a.css 는 @supports 없이 animation-timeline 을 쓴다
    assert len(r["modern_unguarded"]) == 1, r["modern_unguarded"]
    # b.css 만 reduced 대응. a.css / c.tsx / d.tsx 는 미대응. c.tsx 는 Tailwind
    # 임의값 유틸리티뿐이라 좁은 정규식으로는 "모션 없음" 으로 새던 자리다
    assert r["files_with_motion"] == 4 and r["files_with_reduced_motion"] == 1, r
    assert r["files_motion_without_reduced_count"] == 3, r["files_motion_without_reduced"]
    # b.css 의 `@media (prefers-reduced-motion: reduce) { .x {...} }` 는 전체 선택자가
    # 아니므로 전역 킬스위치가 아니다 — 개별 규칙을 킬스위치로 오인하면 안 된다
    assert r["global_killswitch"] == [], r["global_killswitch"]
    # easing 을 duration 과 따로 센다 — ease, ease-out, cubic-bezier(...) 는 서로 다른 종
    assert {"ease", "ease-out"} <= set(r["easing_values"]), r["easing_values"]
    assert r["duration_easing_kinds"] == len(r["duration_values"]) + len(r["easing_values"]), r
    # d.tsx 는 `if (!open) return null` + transition → 죽은 모션 후보
    assert [f for f in r["dead_unmount"] if f.endswith("d.tsx")], r["dead_unmount"]
    # fadeIn 과 fade-in 은 어디서도 참조되지 않는다 (className 에 안 쓰임)
    assert len(r["orphan_keyframes"]) == 2, r["orphan_keyframes"]
    print("selftest OK — 탐지 8종 전부 통과")


def analyze(root: Path) -> dict:
    hits = defaultdict(list)
    easings = defaultdict(list)
    frame_uses: set[str] = set()
    durations, frames = defaultdict(list), {}
    files_with_motion, files_with_reduced = set(), set()
    killswitch: list[str] = []

    for p in walk(root):
        text = p.read_text(encoding="utf-8", errors="ignore")
        rel = str(p)
        lines = text.splitlines()
        if MOTION_ANY.search(text):
            files_with_motion.add(rel)
        if REDUCED.search(text):
            files_with_reduced.add(rel)
        if GLOBAL_KILL.search(text):
            killswitch.append(rel)

        declared = keyframe_bodies(text)
        for name, body in declared.items():
            frames.setdefault(body, []).append(f"{rel}::{name}")
        # 애니메이션 이름은 전역이라 다른 파일에서 참조될 수 있다. 선언을 지운 뒤의
        # 텍스트에서 이름을 찾아야 @keyframes 헤더 자신을 사용으로 오인하지 않는다.
        stripped = KEYFRAMES.sub(" ", text)
        for name in set(declared) | {n.split("::")[-1] for v in frames.values() for n in v}:
            if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", stripped):
                frame_uses.add(name)

        if UNMOUNT.search(text) and re.search(r"transition\s*:|transition-\w|animate=", text):
            hits["dead_unmount"].append(rel)

        for n, line in enumerate(lines, 1):
            for decl in DURATION_DECL.finditer(line):
                for t in TIME.finditer(decl.group(1)):
                    val = float(t.group(1)) * (1000 if t.group(2) == "s" else 1)
                    durations[f"{val:g}ms"].append(f"{rel}:{n}")
                for e in EASING.finditer(decl.group(1)):
                    easings[re.sub(r"\s+", "", e.group(1))].append(f"{rel}:{n}")
            for m in TW_DURATION.finditer(line):
                durations[f"tw:duration-{m.group(1)}"].append(f"{rel}:{n}")
            for m in TW_EASE.finditer(line):
                easings[f"tw:{m.group(1)}"].append(f"{rel}:{n}")
            if NON_COMPOSITED.search(line):
                hits["non_composited"].append(f"{rel}:{n}  {line.strip()[:90]}")
            if TRANSITION_ALL.search(line):
                hits["transition_all"].append(f"{rel}:{n}")
            for feat, rx in MODERN.items():
                if rx.search(line) and not SUPPORTS.search(text):
                    hits["modern_unguarded"].append(f"{rel}:{n}  {feat}")

    dupes = {b: n for b, n in frames.items() if len(n) > 1}
    without = sorted(files_with_motion - files_with_reduced)
    orphans = sorted(
        f"{loc}" for v in frames.values() for loc in v if loc.split("::")[-1] not in frame_uses
    )
    return {
        "root": str(root),
        "duration_values": {k: len(v) for k, v in sorted(durations.items(), key=lambda x: -len(x[1]))},
        "duration_sites": dict(durations),
        "easing_values": {k: len(v) for k, v in sorted(easings.items(), key=lambda x: -len(x[1]))},
        "easing_sites": dict(easings),
        # 리포트 지표 "duration·easing 값 종류" 에 그대로 넣는 수. 둘을 합쳐야 맞다
        "duration_easing_kinds": len(durations) + len(easings),
        "keyframes_total": sum(len(v) for v in frames.values()),
        # 그룹이지 쌍이 아니다. 이름 셋 이상이 같은 본문을 공유할 수 있다
        "keyframes_duplicate_groups": [sorted(n) for n in dupes.values()],
        "files_with_motion": len(files_with_motion),
        "files_with_reduced_motion": len(files_with_reduced),
        # 전역 킬스위치가 있으면 아래 "미대응" 은 기법별 폴백이 없다는 뜻이지
        # 접근성이 통째로 빠졌다는 뜻이 아니다. 심각도가 달라진다
        "global_killswitch": sorted(killswitch),
        "files_motion_without_reduced": without,
        "files_motion_without_reduced_count": len(without),
        "non_composited": hits["non_composited"],
        "transition_all": hits["transition_all"],
        "modern_unguarded": hits["modern_unguarded"],
        # 아래 둘은 휴리스틱 — 후보일 뿐이고 확정은 코드를 읽어서 한다
        "dead_unmount": hits["dead_unmount"],
        "orphan_keyframes": orphans,
    }


def main() -> None:
    if "--selftest" in sys.argv:
        return selftest()
    root = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("-") else "src")
    if not root.exists():
        sys.exit(f"{root} 가 없다. 소스 디렉터리 경로를 인자로 넘겨라.")

    report = analyze(root)
    if "--json" in sys.argv:
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return

    dur, eas = report["duration_values"], report["easing_values"]
    dupes = report["keyframes_duplicate_groups"]
    motion, reduced = report["files_with_motion"], report["files_with_reduced_motion"]

    print(f"# 모션 스캔 — {root}\n")
    print(
        f"duration·easing 값 종류: {report['duration_easing_kinds']}"
        f"  (duration {len(dur)}종 / easing {len(eas)}종)"
    )
    for label, counts in (("duration", dur), ("easing", eas)):
        for k, c in list(counts.items())[:8]:
            print(f"  {label:>8} {k:>28}  {c:>4}군데")
        if len(counts) > 8:
            print(f"  {'':>8} ... 그 외 {len(counts) - 8}종")

    print(f"\n@keyframes: {report['keyframes_total']}개, 본문이 같은 그룹 {len(dupes)}개")
    for group in dupes[:8]:
        print(f"  = {', '.join(group)}")

    kill = report["global_killswitch"]
    print(
        f"\nreduced-motion: 전역 킬스위치 {'있음 — ' + kill[0] if kill else '없음 (심각도 높음)'}"
        f"\n  기법별 폴백 없는 파일 {motion - reduced}개 / 모션 있는 파일 {motion}개"
        + ("" if kill else "  ← 킬스위치도 없으므로 모션이 그대로 재생된다")
    )

    for label, title in (
        ("non_composited", "비합성 속성 애니메이션 (width·height·top·left·margin·padding)"),
        ("transition_all", "transition-all — 의도치 않은 속성까지 애니메이션된다"),
        ("modern_unguarded", "@supports 없이 쓰인 최신 CSS — 미지원 브라우저에서 안 보일 수 있다"),
        ("dead_unmount", "언마운트 패턴 + 진입 트랜지션 — 선언은 있으나 재생 안 될 후보 (휴리스틱)"),
        ("orphan_keyframes", "아무 데서도 참조되지 않는 @keyframes (휴리스틱)"),
    ):
        rows = report[label]
        print(f"\n{title}: {len(rows)}건")
        for r in rows[:10]:
            print(f"  {r}")
        if len(rows) > 10:
            print(f"  ... 외 {len(rows) - 10}건 (--json 으로 전체)")


if __name__ == "__main__":
    main()
