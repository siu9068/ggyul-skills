"""04의 화면과 05의 원본을 대조하고 열람용 화면 대응을 만든다."""
from collections import defaultdict
from html import escape
import re

from design_capture import capture_html, capture_row


COLUMNS = ["화면 ID", "상태", "역할", "화면 크기", "원본 유형", "이미지", "SHA256"]


def originals(board):
    return [row for head, row, _ in board.rows if head == COLUMNS]


def check(documents, root):
    screens = {row[0]: row[1] for b in documents.get("04", []) for h, row, _ in b.rows
               if h[:2] == ["화면 ID", "화면 이름"] and "삭제됨" not in row}
    if not screens:
        raise ValueError("05 시안 대조에 04 화면 목록 필요")
    redirects = {t.data[0][0] for b in documents["04"] for k, t in b.parts
                 if k == "table" and t.kind == "screen" and len(t.data) == 1
                 and t.data[0][1:4] == ["이동", "본문", "별도 화면 없음"]}
    images, seen = defaultdict(list), set()
    for board in documents["05"]:
        rows = originals(board)
        if not rows:
            continue
        if len(rows) != 1:
            raise ValueError(f"05 {board.title} 원본마다 보드 하나 필요")
        row = rows[0]
        sid, state, role, size, source, image, digest = row
        if sid not in screens or sid in redirects or re.findall(r"SCR-\d+", board.title) != [sid]:
            raise ValueError(f"05 {sid} 화면 목록, 이동 경로 또는 시안 제목 불일치")
        if digest in seen:
            raise ValueError(f"05 {sid} 동일한 시안 원본 중복")
        if root is not None and capture_row(root, sid, state, role, source, image) != row:
            raise ValueError(f"05 {sid} PNG 크기 또는 SHA256 불일치")
        images[sid].append((board.name, row))
        seen.add(digest)
    missing = [sid for sid in screens if sid not in redirects and not any(r[1] == "기본" for _, r in images[sid])]
    if missing:
        raise ValueError("05 기본 시안 누락 " + ", ".join(missing))
    return screens, redirects, images


def figure(root, row):
    sid, state, role, size, source = map(escape, row[:5])
    return ('<figure class="design-capture"><figcaption>'
            f'<strong>{source}</strong><span>{role}</span><span>{state}</span><span>{size} px</span>'
            f'</figcaption>{capture_html(root, row)}</figure>')


def summary(documents, inline, table):
    screens, redirects, images = check(documents, None)
    rows = []
    for sid, name in screens.items():
        if sid in redirects:
            links = f'<span data-redirect="{escape(sid)}">별도 화면 없음</span>'
        else:
            links = ", ".join(f'<a href="#artboard-{file.removesuffix(".dc.html")}">{escape(r[1])} '
                              f'{escape(r[2])} {escape(r[3])}</a>' for file, r in images[sid])
        rows.append([inline(sid), inline(name), links])
    return (f'<h2>화면 {len(images)}개, 시안 {sum(map(len, images.values()))}개, 화면 없는 이동 {len(redirects)}개</h2>'
            + table(["화면 ID", "화면 이름", "시안"], rows))
