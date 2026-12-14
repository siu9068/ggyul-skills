"""코드 조사 목록과 개발 문서의 정의 표를 대조한다. 설명이나 예시의 단어는 세지 않는다."""
from collections import Counter
from pathlib import Path
import re

from check_consistency import Board


COLUMNS = {
    "02": ("FN", "기능 ID", "기능명"),
    "04": ("SCR", "화면 ID", "화면 이름"),
    "07": ("TBL", "테이블 ID", "테이블"),
    "08": ("API", "API ID", "메서드", "경로"),
    "23": ("JOB", "작업 ID", "작업"),
}


def problems(out, state, inventory=None, parsed=None):
    """검사 대상 키가 없으면 목록 대조를 생략한다. 빈 배열은 해당 항목이 없다는 뜻이다."""
    if inventory is not None and (not isinstance(inventory, dict) or not inventory):
        return ["FAIL 조사목록 문서 키와 항목 배열이 있는 객체가 필요하다"]
    inventory = inventory or {}
    errors = []
    for key, names in inventory.items():
        if key not in COLUMNS or key not in state["docs"]:
            errors.append(f"FAIL 조사목록 {key} 지원하지 않거나 작성하지 않은 문서")
        elif not isinstance(names, list) or any(not isinstance(n, str) or not n.strip() for n in names):
            errors.append(f"FAIL 조사목록 {key} 빈 값 없는 문자열 배열이 필요하다")
        elif key == "08" and any(not re.fullmatch(r"[A-Z]+ /\S*", n) for n in names):
            errors.append("FAIL 조사목록 08 API는 GET /bookings 형식으로 적는다")
    if errors:
        return errors

    for key in sorted({"02"} | inventory.keys()):
        prefix, id_col, *labels = COLUMNS[key]
        defined, named, ac, removed = set(), {}, set(), set()
        for board in state["docs"].get(key, {}).get("boards", []):
            path = Path(out) / "project" / board["file"]
            if parsed is None and not path.is_file():
                continue  # 파일 누락은 docs_state에서 확인한다
            content = Board(path) if parsed is None else parsed[path.name]
            defined.update(content.ids)
            for head, row, _ in content.rows:
                fields = dict(zip(head, row))
                ident = fields.get(id_col, "")
                if "삭제됨" in row:
                    removed.add(ident)
                    continue
                if re.fullmatch(prefix + r"-\d+", ident) and all(col in head for col in labels):
                    name = " ".join(fields.get(col, "") for col in labels)
                    if any(not fields.get(col) for col in labels):
                        errors.append(f"FAIL 정의 {path.name} {ident} {' 또는 '.join(labels)} 누락")
                    if ident in named and named[ident] != name:
                        errors.append(f"FAIL 정의 {path.name} {ident} 서로 다른 값 {name}, {named[ident]}")
                    named[ident] = name
                criterion = fields.get("AC ID", "")
                if key == "02" and re.fullmatch(r"FN-\d+-AC\d+", criterion):
                    ac.add(criterion)
                    for col in ("조건", "기대 결과"):
                        if fields.get(col, "") in ("", "미정", "기록 없음", "해당 없음"):
                            errors.append(f"FAIL AC {path.name} {criterion} {col} 누락")
        for ident in sorted((named.keys() | ac) - defined):
            errors.append(f"FAIL 정의 {key} {ident} 원본 ID 없음")
        if key == "08":
            for ident in sorted(defined - named.keys() - removed):
                if re.fullmatch(r"API-\d+", ident):
                    errors.append(f"FAIL 정의 08 {ident} 메서드와 경로가 없다. 미등록 함수는 API 목록에서 분리한다")
        if key == "02":
            parents = {c.split("-AC")[0] for c in ac}
            for ident in sorted(named.keys() - parents):
                errors.append(f"FAIL AC 02 {ident} 인수 조건이 없다")
            for ident in sorted(parents - named.keys()):
                errors.append(f"FAIL AC 02 {ident} 소속 기능이 없다")
        if key in inventory:
            expected, actual = Counter(inventory[key]), Counter(named.values())
            for item in sorted(expected - actual):
                errors.append(f"FAIL 문서누락 {key} {item} 목록 {expected[item]}건, 문서 {actual[item]}건")
            for item in sorted(actual - expected):
                errors.append(f"FAIL 조사목록불일치 {key} {item} 목록 {expected[item]}건, 문서 {actual[item]}건")
    return errors
