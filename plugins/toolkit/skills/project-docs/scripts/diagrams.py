"""Markdown 표의 표시값으로 독립적인 SVG 또는 04 와이어프레임을 만든다."""
from collections import Counter, defaultdict
from html import escape
import re
import unicodedata


WIDTH = 1160
NAMES = {"flow": "흐름도", "architecture": "구성도", "state": "상태 전이도", "sequence": "시퀀스",
         "class": "클래스 다이어그램", "erd": "테이블 관계도", "screen": "와이어프레임"}


def wrap(value, width):
    # 15px 글꼴의 전각 문자와 폭이 넓은 영문자를 고려한다. 긴 식별자도 잘라내지 않는다.
    lines, line, size = [], "", 0
    for word in value.split():
        widths = [17 if unicodedata.east_asian_width(c) in "WF" or c in "WM@" else 12 for c in word]
        if line and size + 6 + sum(widths) > width:
            lines.append(line)
            line, size = "", 0
        if line:
            line += " "
            size += 6
        for c, w in zip(word, widths):
            if size + w > width:
                lines.append(line)
                line, size = "", 0
            line += c
            size += w
    return lines + ([line] if line else [])


def label(lines, x, y, attrs=""):
    return "".join(f'<text x="{x}" y="{y + 21*i}" {attrs}>{escape(line)}</text>' for i, line in enumerate(lines))


def rect(x, y, width, height, name, fill="#fff", radius=6):
    return (f'<rect data-node="{escape(name)}" x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="{radius}" stroke="#42677c" stroke-width="1.5" fill="{fill}"/>')


def arrow(path, uid, dashed=False):
    style = 'stroke-dasharray="7 5"' if dashed else ""
    return (f'<path d="{path}" fill="none" stroke="#52697b" stroke-width="1.8" '
            f'marker-end="url(#{uid}-end)" {style}/>')


def sequence(rows, uid):
    actors = list(dict.fromkeys(person for row in rows for person in row[1:3]))
    if len(actors) > 5:
        raise ValueError("시퀀스 참여자가 5개를 넘습니다. 처리를 나눠 주세요.")
    pitch = (WIDTH - 32) // len(actors)
    pos = {a: 16 + i * pitch + pitch // 2 for i, a in enumerate(actors)}
    width = min(260, pitch - 32)
    titles = {a: wrap(a, width - 24) for a in actors}
    h = max(60, max(map(len, titles.values())) * 21 + 20)
    shapes, words = [], []
    for a, x in pos.items():
        shapes.append(rect(x - width // 2, 16, width, h, a, "#f0f5f8"))
        words.append(label(titles[a], x, 32 + (h - len(titles[a])*21)//2, 'font-weight="600"'))
    y = 16 + h
    previous = None
    for row in rows:
        step, src, dst, action, _, mode, condition = row[:7] + [""] * max(0, 7-len(row))
        if mode not in ("", "요청", "응답"):
            raise ValueError("시퀀스 유형은 요청 또는 응답입니다.")
        # 같은 단계의 실패 조건만 달라지면 본문 표는 유지하고 화살표는 한 번만 만든다.
        message = (step, src, dst, action, mode, condition)
        if message == previous:
            continue
        previous = message
        x, end = pos[src], pos[dst]
        top = y + 12
        guard = wrap(condition, WIDTH - 80)
        lines = wrap(f"{step}. {action}", (abs(x-end) or pitch) - 36)
        y += 32 + 21*(len(guard)+len(lines))
        path = f"M{x} {y}H{end}"
        if x == end:
            path = f"M{x} {y}H{x+52}V{y+26}H{x}"
        words.append(label(lines, (x+end)//2, y - 9 - 21*(len(lines)-1),
                           'stroke="#fff" stroke-width="5" paint-order="stroke"'))
        if x == end:
            y += 26
        if guard:
            shapes.append(f'<rect data-group="condition" x="12" y="{top}" width="{WIDTH-24}" '
                          f'height="{y+12-top}" fill="none" stroke="#889daa"/>')
            words.append(label(guard, 24, top+20, 'text-anchor="start" font-weight="600"'))
            y += 12
        shapes.append(arrow(path, uid, mode == "응답"))
    lifelines = "".join(f'<path d="M{x} {16+h}V{y+18}" stroke="#859aaa" stroke-dasharray="4 5"/>' for x in pos.values())
    return y+26, actors, [lifelines] + shapes + words


def graph(kind, rows, uid, outgoing, incoming):
    edges, fields = defaultdict(list), {}
    model = kind in ("class", "erd")
    if model:
        for name, attrs, dst, rel in rows:
            if name in fields and fields[name] != attrs:
                raise ValueError(f"{name} 필드 정의가 다릅니다.")
            fields[name] = attrs
            if bool(dst) != bool(rel):
                raise ValueError("참조 대상과 관계를 함께 적어 주세요.")
            if dst:
                edges[name].append((dst, rel))
        for dst, _ in (pair for group in edges.values() for pair in group):
            if dst not in fields:
                raise ValueError(f"참조 대상 {dst} 정의가 없습니다.")
    else:
        for src, dst, caption, *_ in rows:
            edges[src].append((dst, caption))

    targets = {dst for group in edges.values() for dst, _ in group}
    names = list(fields or edges)
    columns = 3 if model or len(set(names) | targets) <= 3 else 4
    w = 240 if columns == 3 else 178
    pitch = (WIDTH - 32 - w) // (columns - 1)
    shapes, words, expanded = [], [], set()
    last_column = 0

    # 같은 노드로 돌아오는 관계와 합류점은 이름을 다시 표시한다. 각 간선은 한 번만 펼친다.
    def draw(name, col, top, caption=""):
        nonlocal last_column
        last_column = max(last_column, col)
        x = 16 + col * pitch
        links = edges.get(name, [])
        decision = kind == "flow" and outgoing[name] > 1
        title = wrap(name, w//2 if decision else w-24)
        details = [line for attr in fields.get(name, "").split(",") for line in wrap(attr, w-24)]
        head = len(title)*21 + 18
        h = head + len(details)*21 + 16 if model else max(60, head+10)
        if decision:
            h = 2 * head
        lines = wrap(caption, pitch-w-46)
        bottom, children = top, []
        if name not in expanded and col < columns-1:
            expanded.add(name)
            for dst, text in links:
                child, bottom = draw(dst, col+1, bottom, text)
                children.append(child)
        bottom = max(bottom, top + 32 + max(h, len(lines)*42+18))
        y = (top + bottom)//2
        cx, upper = x + w//2, y - h//2
        left, right = x, x+w
        if kind == "state" and name == "시작":
            left, right = cx-10, cx+10
            shapes.append(f'<circle data-node="시작" cx="{cx}" cy="{y}" r="10"/>')
        else:
            if decision:
                shapes.append(f'<polygon data-node="{escape(name)}" points="{x},{y} {cx},{upper} {x+w},{y} {cx},{upper+h}" '
                              'stroke="#42677c" stroke-width="1.5" fill="#eaf0f4"/>')
            else:
                terminal = kind == "flow" and (not outgoing[name] or name not in incoming)
                fill = "#eef5f8" if terminal or kind == "architecture" else "#fff"
                shapes.append(rect(x, upper, w, h, name, fill, h//2 if terminal else 14 if kind == "state" else 6))
            if kind == "state" and not outgoing[name]:
                shapes.append(f'<rect x="{x+5}" y="{upper+5}" width="{w-10}" height="{h-10}" rx="10" stroke="#42677c" fill="none"/>')
            if model:
                shapes.append(f'<rect data-group="header" x="{x+1}" y="{upper+1}" width="{w-2}" height="{head}" rx="5" fill="#eaf0f4"/>')
                words.append(label(details, x+12, upper+head+22, 'text-anchor="start"'))
            words.append(label(title, cx, upper + 16 + ((head if model else h)-len(title)*21)//2, 'font-weight="600"'))
        if children:
            spine = x + w + 24
            ys = [y] + [cy for _, cy in children]
            shapes.append(f'<path data-connector="" d="M{right} {y}H{spine}" '
                          'stroke="#52697b" stroke-width="1.8" fill="none"/>')
            if min(ys) != max(ys):
                shapes.append(f'<path data-connector="" d="M{spine} {min(ys)}V{max(ys)}" '
                              'stroke="#52697b" stroke-width="1.8" fill="none"/>')
            for child_x, cy in children:
                shapes.append(arrow(f"M{spine} {cy}H{child_x}", uid))
        if lines:
            words.append(label(lines, (x-pitch+w+24+left)//2, y-10-(len(lines)-1)*21))
        return (left, y), bottom

    bottom = 0
    for name in sorted(names, key=lambda n: n in targets):
        if name not in expanded and (name not in targets or name in edges):
            _, bottom = draw(name, 0, bottom)
    if sum("data-node=" in shape for shape in shapes) > 12:
        if not model and len(set(names) | targets) <= 12:
            return None
        raise ValueError("표시 노드가 12개를 넘습니다. 흐름을 나눠 주세요.")
    margin = (WIDTH - 32 - w - last_column*pitch) // 2
    return bottom, names, [f'<g transform="translate({margin} 0)">', *shapes, *words, '</g>']


WIRE_KINDS = ("사이드바", "상단바", "브랜드", "제목", "탭", "필터", "버튼", "메뉴", "입력", "비밀번호",
              "선택", "체크", "폼", "목록", "표", "카드", "차트", "달력", "타임라인", "본문", "모달", "알림", "패널")


def wireframe(rows):
    """설명 번호는 원문 순서로 유지하고 탐색과 브랜드 영역만 본문 양옆에 둔다."""
    def literal(text):
        return "".join(f"<code>{escape(part)}</code>" if i % 2 else escape(part)
                       for i, part in enumerate(text.split("`")))

    left, body, right = [], [], []
    for number, (_, area, kind, label, value) in enumerate(rows, 1):
        if kind not in WIRE_KINDS:
            raise ValueError(f"알 수 없는 화면 유형 {kind}")
        region = left if kind == "사이드바" else right if kind == "브랜드" else body
        fields = [value] if kind in ("알림", "본문", "입력", "버튼") else re.split(
            r",(?=(?:[^`]*`[^`]*`)*[^`]*$)", value)
        children = "".join(f"<span>{literal(field.strip())}</span>" for field in fields if field.strip())
        detail = f'<div class="sb-fields">{children}</div>' if children else ""
        region.append(f'<div data-kind="{kind}" data-area="{escape(area)}"><b data-n="{number}">{number}</b>'
                      f'<span>{literal(label)}</span>{detail}</div>')
    return ('<div class="sb-wire">' + "".join(left) + '<div class="sb-body">' + "".join(body)
            + '</div>' + "".join(right) + '</div>')


def screen(rows, numbered):
    sid = rows[0][0]
    if not re.fullmatch(r"SCR-[0-9]{3}", sid) or any(r[0] != sid for r in rows):
        raise ValueError("시안 하나에는 같은 SCR-001 형식의 화면 ID만 씁니다.")
    if any(kind == "비밀번호" and value for _, _, kind, _, value in rows):
        raise ValueError("비밀번호 예시 값은 비워 주세요.")
    if not numbered:
        raise ValueError("[screen]은 04 전용이다. 05에는 실제 시안 원본을 사용한다.")
    return wireframe(rows)


def render(kind, headers, rows, uid):
    if kind not in NAMES or not re.fullmatch(r"[A-Za-z0-9_-]+", uid):
        raise ValueError("도식 종류 또는 식별자를 확인하세요.")
    if not rows or any(len(row) != len(headers) for row in rows):
        raise ValueError("도식 데이터가 없거나 표 열 수가 다릅니다.")
    if kind != "screen" or not uid.startswith("d04-"):
        rows = [[cell.replace("`", "") for cell in row] for row in rows]
    count = {"sequence": 4, "screen": 5, "class": 4, "erd": 4}.get(kind, 3)
    if len(headers) < count or (kind == "sequence" and len(headers) > 7) or (
            kind in ("class", "erd", "screen") and len(headers) != count):
        raise ValueError(f"{kind} 표 열 수를 확인하세요.")
    required = 4 if kind in ("sequence", "screen") else 2
    if any(not cell.strip() for row in rows for cell in row[:required]):
        raise ValueError(f"{kind} 필수 칸이 비었습니다.")
    if kind == "screen":
        return screen(rows, uid.startswith("d04-"))
    # 분할하더라도 판단과 시작, 종료 모양은 원본 표 전체의 연결을 기준으로 그린다.
    outgoing = Counter(row[0] for row in rows)
    incoming = {row[1] for row in rows}

    def draw(part, marker):
        layout = sequence(part, marker) if kind == "sequence" else graph(kind, part, marker, outgoing, incoming)
        if layout is None:
            middle = len(part) // 2
            return draw(part[:middle], marker + "-a") + draw(part[middle:], marker + "-b")
        return svg(kind, marker, layout)

    return draw(rows, uid)


def svg(kind, uid, layout):
    height, names, parts = layout
    desc = escape(f'{NAMES[kind]} {", ".join(names)}')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" '
            f'role="img" aria-label="{desc}" style="display:block;max-width:100%;height:auto;margin:16px auto" '
            'font-family="sans-serif" font-size="15" fill="#20354a" text-anchor="middle">'
            f'<defs><marker id="{uid}-end" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
            '<path d="M0 0L10 5L0 10Z" fill="#52697b"/></marker></defs>' + "".join(parts) + '</svg>')
