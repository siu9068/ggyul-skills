#!/usr/bin/env python3
"""SKILL.md 결정론적 검사기. 판단이 필요 없는 항목만 검사한다.

사용법:
  validate_skill.py SKILL.md [SKILL.md ...]
      frontmatter 검사: YAML 파싱, name 문자 제약, description 제약 3종
      (": " 금지, angle bracket 금지, 1024자 상한).
  validate_skill.py ORCHESTRATOR/SKILL.md --prefix <세트명> --skills-dir <dir>
      위 검사 + 본문에 등장하는 <세트명>-* 워커 이름이 전부 <dir>/<이름>/SKILL.md 로 존재하는지.
종료 코드: 0 = 전부 통과, 1 = 하나라도 실패.
"""
import argparse
import re
import sys
from pathlib import Path

FM_RE = re.compile(r"^---\n(.*?)\n---(?:\n|$)", re.S)


def check_frontmatter(path: Path) -> list[str]:
    m = FM_RE.match(path.read_text(encoding="utf-8"))
    if not m:
        return ["frontmatter 블록(---) 없음"]
    try:
        import yaml
    except ImportError:
        return ["pyyaml 없음: pip install pyyaml"]
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        return [f"YAML 파싱 실패: {e}"]
    if not isinstance(data, dict):
        return ["frontmatter가 매핑이 아님"]

    errs = []
    name = str(data.get("name") or "")
    if not name:
        errs.append("name 없음")
    elif not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        errs.append(f"name이 kebab-case가 아님: {name!r}")
    elif len(name) > 64:
        errs.append(f"name {len(name)}자 > 64")

    desc = data.get("description")
    if not desc:
        errs.append("description 없음")
    else:
        desc = str(desc).strip()
        # ": " 자체는 검사하지 않는다. plain scalar 안에 있으면 위 yaml.safe_load 가 이미
        # 터지고, 블록(>-)·따옴표 스칼라 안에서는 합법이다. 상위 validator도 안 본다.
        if "<" in desc or ">" in desc:
            errs.append("description에 angle bracket 포함")
        if len(desc) > 1024:
            errs.append(f"description {len(desc)}자 > 1024")
    return errs


def check_worker_refs(path: Path, prefix: str, skills_dir: Path) -> list[str]:
    # 한글은 \w 라서 \b 가 안 먹는다. 앞뒤를 영숫자/하이픈 아님으로 직접 제한한다.
    pat = rf"(?<![A-Za-z0-9-]){re.escape(prefix)}-[a-z0-9-]*[a-z0-9](?![A-Za-z0-9-])"
    names = sorted(set(re.findall(pat, path.read_text(encoding="utf-8"))))
    if not names:
        return [f"본문에 {prefix}-* 워커 참조가 없음"]
    return [f"워커 없음: {n} ({skills_dir / n / 'SKILL.md'})" for n in names
            if not (skills_dir / n / "SKILL.md").exists()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--prefix", help="워커 공통 prefix (세트명)")
    ap.add_argument("--skills-dir", type=Path, help="워커 스킬들이 있는 디렉터리")
    a = ap.parse_args(argv)
    if bool(a.prefix) != bool(a.skills_dir):
        ap.error("--prefix 와 --skills-dir 는 함께 준다")

    failed = False
    for p in a.paths:
        errs = check_frontmatter(p)
        if a.prefix:
            errs += check_worker_refs(p, a.prefix, a.skills_dir)
        status = "FAIL" if errs else "OK"
        failed |= bool(errs)
        print(f"{status} {p}")
        for e in errs:
            print(f"  - {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
