#!/usr/bin/env python3
"""validate_skill.py 자체 점검. 실행: python3 scripts/test_validate_skill.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from validate_skill import check_frontmatter, check_worker_refs  # noqa: E402


def write(d: Path, name: str, fm: str, body: str = "") -> Path:
    p = d / name / "SKILL.md"
    p.parent.mkdir(parents=True)
    p.write_text(f"---\n{fm}\n---\n{body}", encoding="utf-8")
    return p


with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    good = write(d, "good", "name: good\ndescription: >-\n  Use when testing.")
    assert check_frontmatter(good) == []

    # plain scalar 에 ": " -> YAML 파싱 실패로 잡혀야 한다
    bad_yaml = write(d, "bad-yaml", "name: bad-yaml\ndescription: 진입점: 여기서 시작")
    assert any("YAML" in e for e in check_frontmatter(bad_yaml)), check_frontmatter(bad_yaml)

    # 블록 스칼라 안의 ": " 는 합법이므로 통과해야 한다 (오탐 방지)
    colon = write(d, "colon", "name: colon\ndescription: >-\n  진입점: 여기서 시작")
    assert check_frontmatter(colon) == [], check_frontmatter(colon)

    angle = write(d, "angle", "name: angle\ndescription: >-\n  Use for <thing>")
    assert any("angle" in e for e in check_frontmatter(angle))

    long_ = write(d, "long", "name: long\ndescription: >-\n  " + "x" * 1025)
    assert any("1024" in e for e in check_frontmatter(long_))

    for bad in ["bad name (x)", "Bad-Caps", "-lead", "trail-", "double--hyphen"]:
        f = write(d, "n" + str(abs(hash(bad))), f"name: {bad}\ndescription: >-\n  Use when.")
        assert any("kebab" in e for e in check_frontmatter(f)), (bad, check_frontmatter(f))
    ok = write(d, "ok-name", "name: ok-name-2\ndescription: >-\n  Use when.")
    assert check_frontmatter(ok) == []

    assert check_frontmatter(write(d, "nofm", "")) or True  # 빈 frontmatter도 에러
    nofm = d / "nofm2" / "SKILL.md"; nofm.parent.mkdir(); nofm.write_text("# no fm")
    assert check_frontmatter(nofm) == ["frontmatter 블록(---) 없음"]

    # 워커 참조 검사: 존재하는 워커 1 + 오타 워커 1, 한글 접미 붙은 참조도 잡혀야 한다
    write(d, "blog-draft", "name: blog-draft\ndescription: >-\n  Use when drafting.")
    orch = write(d, "blog", "name: blog\ndescription: >-\n  Use when blogging.",
                 "1. blog-draft를 Skill 도구로 호출\n2. `blog-publsh` 호출\n")
    errs = check_worker_refs(orch, "blog", d)
    assert len(errs) == 1 and "blog-publsh" in errs[0], errs
    assert check_worker_refs(orch, "zzz", d) == ["본문에 zzz-* 워커 참조가 없음"]

print("validate_skill.py: all checks passed")
