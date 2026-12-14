"""08 요청 대상 표에서 API의 상세 보드 링크를 생성한다."""
from html import escape
import re


COLUMNS = ["API ID", "메서드", "경로", "설명", "필요 권한"]


def entries(boards):
    index = {}
    for board in boards:
        for previous, current in zip(board.parts, board.parts[1:]):
            kind, table = current
            if previous != ("heading", "요청 대상") or kind != "table":
                continue
            if table.head != COLUMNS:
                raise ValueError(f"08 {board.name} 요청 대상 열 불일치")
            for row in table.data:
                if "삭제됨" in row:
                    continue
                ident = row[0]
                if not re.fullmatch(r"API-[0-9]{3}", ident) or not all(row):
                    raise ValueError(f"08 {board.name} 요청 대상의 API ID 오류 또는 값 누락")
                fields = tuple(row[1:])
                prior, values = index.setdefault(ident, (board.name, fields))
                if values != fields:
                    raise ValueError(f"08 {ident} 요청 대상 충돌 {prior}, {board.name}")
    return index


def render(boards):
    index = entries(boards)
    head = "".join(f'<th scope="col">{label}</th>' for label in COLUMNS)
    rows = []
    for ident, (board, fields) in sorted(index.items()):
        method, path, description, access = map(escape, fields)
        href = "#artboard-" + escape(board.removesuffix(".dc.html"))
        rows.append(f'<tr><td><a href="{href}">{ident}</a></td>'
                    f'<td><strong data-method="{method}">{method}</strong></td>'
                    f'<td><a href="{href}"><code>{path}</code></a></td>'
                    f'<td>{description}</td><td>{access}</td></tr>')
    return ('<div class="api-index" role="region" aria-label="API 목록" tabindex="0">'
            f'<table><caption>전체 API {len(index)}개</caption><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')
