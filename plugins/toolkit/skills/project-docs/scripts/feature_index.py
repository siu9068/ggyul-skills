"""02 기능 정의서의 목록과 기능별 상세를 같은 Markdown 표에서 만든다."""
from dataclasses import replace
import re


FEATURE = ["기능 ID", "기능명", "기능 설명"]
AC = ["AC ID", "조건", "기대 결과"]


def _table(part, head):
    kind, item = part
    return kind == "table" and not item.kind and item.head == head


def entries(boards):
    index = {}
    for board in boards:
        for part in board.parts:
            if not _table(part, FEATURE):
                continue
            for row in part[1].data:
                if "삭제됨" in row:
                    continue
                ident, name, description = row
                if not re.fullmatch(r"FN-[0-9]{3}", ident) or not all(row):
                    raise ValueError(f"02 {board.name} 기능 ID 오류 또는 값 누락")
                prior = index.setdefault(ident, (ident, name, description, board.name))
                if prior[1:3] != (name, description):
                    raise ValueError(f"02 {ident} 기능 정의 충돌 {prior[3]}, {board.name}")
    return list(index.values())


def details(board):
    parts, result = board.parts, []
    i = 0
    while i < len(parts):
        part = parts[i]
        i += 1
        if not _table(part, FEATURE):
            result.append(part)
            continue
        if result and result[-1] == ("heading", "기능 목록"):
            result.pop()
        features = part[1]
        heading = ("heading", "인수 조건")
        grouped = {row[0]: [] for row in features.data if "삭제됨" not in row}
        remaining = []
        if i + 1 < len(parts) and parts[i] == heading and _table(parts[i + 1], AC):
            conditions = parts[i + 1][1]
            i += 2
            for row in conditions.data:
                owner = row[0].rpartition("-AC")[0]
                grouped.get(owner, remaining).append(row)

        for row in features.data:
            ident, name, _ = row
            if "삭제됨" in row:
                continue
            result.append(("feature", (ident, name)))
            result.append(("table", replace(features, data=[row])))
            matching = grouped.pop(ident, [])
            if matching:
                result.extend([heading, ("table", replace(conditions, data=matching))])

        deleted = [row for row in features.data if "삭제됨" in row]
        if deleted:
            result.extend([("heading", "삭제된 기능"), ("table", replace(features, data=deleted))])
        if remaining:
            result.extend([heading, ("table", replace(conditions, data=remaining))])
    return result
