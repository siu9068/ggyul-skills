"""검토된 원문은 유지하고 긴 목록만 표시용 보드로 나눈다."""
from dataclasses import replace
import re

import feature_index
from md_data import Board, ID


def blocks(parts, limit):
    """기능과 인수 조건, 도식과 원표는 한 묶음이다. 일반 표는 절 제목을 반복한다."""
    i = 0
    while i < len(parts):
        start = i
        if parts[i][0] == "feature":
            i += 2  # 기능과 상세 한 행
            if parts[i:i+1] == [("heading", "인수 조건")] and i + 1 < len(parts):
                i += 2
            yield parts[start:i]
            continue
        while i < len(parts) and parts[i][0] == "heading":
            i += 1
        if i < len(parts) and parts[i][0] == "table" and not parts[i][1].kind:
            table = parts[i][1]
            for n in range(0, len(table.data), limit):
                yield parts[start:i] + [("table", replace(table, data=table.data[n:n+limit]))]
        else:
            yield parts[start:i+1]
        i += 1


def pages(key, board):
    # 화면, 스키마, 시나리오처럼 보드 자체가 대조 단위인 문서는 직접 나눈다.
    if key == "02":
        board = replace(board, parts=feature_index.details(board))
    if key not in {"02", "12", "13", "14", "21", "22", "23", "V06"} or len(board.rows) <= 60:
        yield board
        return
    parts = board.parts
    limit = 40 if key == "02" else 50
    groups, size = [[]], 0
    for block in blocks(parts, limit):
        cost = sum(len(v.data) * (3 if v.kind else 1) if k == "table" else 1 for k, v in block)
        if size and size + cost > limit:
            groups.append([])
            size = 0
        groups[-1].extend(block)
        size += cost

    def rows(group):
        return [(table.head, row) for kind, table in group if kind == "table" for row in table.data]

    if [r for group in groups for r in rows(group)] != rows(parts):
        raise ValueError(f"{board.name} 분할 전후 표 불일치")
    remaining = set(board.ids)
    offset = 0
    for n, group in enumerate(groups, 1):
        name = board.name if n == 1 else board.name.replace(".dc.html", f"-p{n:02}.dc.html")
        data = rows(group)
        title = board.title
        if len(groups) > 1:
            title += f" {offset+1}~{offset+len(data)}행" if data else f" {n}쪽"
        offset += len(data)
        page = Board(name, title, group)
        values = [board.title] + [v for k, v in group if k in ("heading", "item")]
        values.extend(cell for _, row in data for cell in row)
        for value in values:
            for ident in ID.findall(re.sub(r"`[^`]+`", "", value)):
                if ident in remaining:
                    page.ids.append(ident)
                    remaining.remove(ident)
        yield page
    if remaining:
        raise ValueError(f"{board.name} 분할 후 ID 누락 {sorted(remaining)}")
