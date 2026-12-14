"""열람본과 인쇄본의 첫 표를 상세 제목과 같은 순서로 만든다."""
from html import escape
from pathlib import Path
import re
from string import Template

INDEX = Template((Path(__file__).resolve().parents[1] / "templates/document-index.html").read_text(encoding="utf-8"))
# 상세 ID와 이름을 이미 나열하는 표에는 별도의 목차를 붙이지 않는다.
LISTS = {"d04": ("화면 ID", "화면 이름"), "d17": ("플로우 ID", "플로우"),
         "d19": ("상태 모델 ID", "업무 객체"), "d23": ("작업 ID", "작업"),
         "v10": ("시나리오 ID", "시나리오")}


def link_names(columns, table, data, targets):
    ident, name = columns
    if table.head[0] != ident or name not in table.head:
        return
    column = table.head.index(name)
    for row, cells in zip(table.data, data):
        target = targets.get(row[0])
        if target and "<a " not in cells[column]:
            cells[column] = f'<a href="#artboard-{target}">{cells[column]}</a>'


def render(page, sections, cards):
    pid = page["id"]
    if not cards or pid in LISTS or pid in ("d00", "d07", "d08", "d16"):
        return ""

    rows = []
    title, columns = "목차", ("번호", "제목")
    if pid == "d02":
        title, columns = "기능 목록", ("기능 ID", "기능명", "기능 설명")
        for card in cards:
            for ident, summary, name in re.findall(r'<h2 id="feature-(FN-\d+)" data-summary="([^"]+)">\1 ([^<]+)</h2>', card):
                href = f"#feature-{ident}"
                rows.append((f'<a href="{href}">{ident}</a>', f'<a href="{href}">{name}</a>', summary))
    elif len(cards) == 1:
        def topic(match):
            label = re.sub(r"<[^>]+>", "", match[1])
            if label == "ID 규칙":
                return match[0]
            number = str(len(rows) + 1)
            rows.append((number, f'<a href="#pd-topic-{number}">{label}</a>'))
            return f'<h2 id="pd-topic-{number}">{match[1]}</h2>'

        indexed = re.sub(r"<h2>(.*?)</h2>", topic, cards[0])
        if len(rows) < 2:
            return ""
        cards[0] = indexed
    else:
        for number, (anchor, label) in enumerate(sections, 1):
            rows.append((number, f'<a href="#{anchor}">{escape(label)}</a>'))
    if not rows:
        return ""
    return INDEX.substitute(document=escape(page.get("name", pid)), title=title,
                            columns="".join(f"<th>{name}</th>" for name in columns),
                            rows="".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows))
