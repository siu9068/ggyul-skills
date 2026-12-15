"""검증한 데이터에서 보드, 문서 간 링크, 메타데이터를 결정적으로 만든다."""
from collections import Counter
from html import escape
import re
from string import Template

import api_index
import design_boards
import document_index
import erd_overview
import erd_domains
import feature_index
import ia_tree
import md_pages
import diagrams
import docs_state as ds
from md_data import ID, OVERVIEWS, TEMPLATES, Table, id_rules


def table(head, rows):
    # 본문 1200px에서 기본 칸은 5em과 좌우 여백을 합쳐 12열까지 들어간다.
    if len(head) > 14:
        tables = [table(head[:14], [row[:14] for row in rows])]
        # 역할별 권한은 같은 정책 안의 기능까지 식별해야 한다. 정의 ID는 첫 표에만 둔다.
        repeat = 2 if head[:2] == ["정책 ID", "기능"] else 1
        width = 14 - repeat
        labels = [[re.sub(r' id="[^"]+"', "", cell) for cell in row[:repeat]] for row in rows]
        for start in range(14, len(head), width):
            tables.append(table(head[:repeat] + head[start:start+width],
                                [label + row[start:start+width] for label, row in zip(labels, rows)]))
        return "".join(tables)
    header = "<thead><tr>" + "".join(f"<th>{escape(c)}</th>" for c in head) + "</tr></thead>" if head else ""
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    if len(head) > 12:
        return ('<table style="table-layout:fixed!important"><colgroup><col style="width:7.5em"/></colgroup>'
                f'{header}<tbody>{body}</tbody></table>')
    return f"<table>{header}<tbody>{body}</tbody></table>"


def stage(key):
    if key.startswith("V"):
        return "CSV"
    for label, keys in (("기준", ("00",)), ("기획", ("01", "15", "02", "03", "16", "17")),
                        ("화면", ("04", "05")), ("이력과 운영", ("09", "10", "11", "13", "14", "22", "25"))):
        if key in keys:
            return label
    return "설계와 환경"


def rollups(key, documents):
    if key == "needs":
        rows = [dict(zip(h, row)) for b in documents["needs"] for h, row, _ in b.rows if "제공 직무" in h and "문서 번호" in h]
        for col in ("문서 번호", "제공 직무"):
            counts = Counter(value.strip() for row in rows for value in row[col].split(",") if value.strip())
            if counts:
                yield Table([col, "행 수"], [[v, str(n)] for v, n in counts.items()])
    if key == "V12":
        from check_consistency import deleted_test, past_test

        rows = []
        for report, unit in (("V07", "IQ 점검"), ("V09", "OQ TC"), ("V11", "PQ 단계")):
            counts = Counter(row[h.index("판정")] or "미수행"
                             for b in documents[report] for h, row, _ in b.rows
                             if "판정" in h and re.fullmatch(unit[:2] + r"-\d+", row[0])
                             and not past_test(h) and not deleted_test(dict(zip(h, row))))
            rows.extend([unit, label, str(counts[label])] for label in sorted(set(counts) | {"미수행"}))
        yield Table(["시험 단위", "판정", "수"], rows)


def storyboard(template, frame, notes, name, inline):
    wire = diagrams.render("screen", frame.head, frame.data, "d04-wire")
    if len(frame.data) != len(notes.data):
        raise ValueError("04 와이어프레임과 화면 설명 개수 불일치")
    descriptions = []
    for n, (component, row) in enumerate(zip(frame.data, notes.data), 1):
        number, area, text, role, target, feature = row
        if number != str(n) or area != component[1]:
            raise ValueError(f"04 화면 설명 {n}번의 번호 또는 영역 불일치")
        label = component[3]
        conditions = [area]
        if role and role != notes.data[0][3]:
            conditions.append(role)
        descriptions.append(f'<div data-desc="{n}"><strong>{inline(label)}</strong>'
                            f'<small>{inline(" / ".join(conditions))}</small>'
                            f'<div>{inline(text)}</div>{inline(target)} {inline(feature)}</div>')
    return template.substitute(sid=frame.data[0][0], name=inline(name), role=inline(notes.data[0][3]),
                               wire=wire, notes="".join(descriptions))


def feature_cards(details, features, inline):
    groups = {}
    for feature, *fields in details.data:
        groups.setdefault(feature, []).append(fields)
    cards = []
    for feature, rows in groups.items():
        title = ""
        identifiers = [token.strip() for token in feature.split(",")]
        for ident in identifiers if all(token in features for token in identifiers) else [feature]:
            name, summary = features.get(ident, ("", ""))
            title += f'<strong>{inline(ident)} {inline(name)}</strong>'
            if summary:
                title += f'<small>{inline(summary)}</small>'
        tables = []
        for fields in rows:
            entries = []
            for label, value in zip(details.head[1:], fields):
                if value:
                    content = inline(value)
                    if label == "예외와 안내" and "`" not in value:
                        content = f"<code>{content}</code>"
                    entries.append(f"<tr><th>{escape(label)}</th><td>{content}</td></tr>")
            tables.append("<tbody>" + "".join(entries) + "</tbody>")
        cards.append(f'<article class="sb-card">{title}<table>{"".join(tables)}</table></article>')
    return '<div class="sb-cards">' + "".join(cards) + "</div>"


def render(documents, state, prefix, root=None, only=None):
    css = (TEMPLATES / "document.css").read_text(encoding="utf-8")
    shell = Template((TEMPLATES / "board.html").read_text(encoding="utf-8"))
    if "04" in documents:
        story_css = (TEMPLATES / "storyboard.css").read_text(encoding="utf-8")
        story = Template((TEMPLATES / "storyboard.html").read_text(encoding="utf-8"))
        features = {r[0]: r[1:] for b in documents.get("02", []) for h, r, _ in b.rows
                    if h == ["기능 ID", "기능명", "기능 설명"]}
        screens = {r[0]: r[1] for b in documents["04"] for h, r, _ in b.rows if h[:2] == ["화면 ID", "화면 이름"]}
    names = {ds.page_name(k): k for k in ds.ORDER if ds.in_scope(state, k)}
    relations = {name: (deps, uses) for name, deps, uses in ds.relations(state)}
    display, origins = {}, {}
    for key, group in documents.items():
        display[key] = []
        for board in group:
            for page_board in md_pages.pages(key, board):
                display[key].append(page_board)
                origins[page_board.name] = board.name
    targets = {i: b.name.removesuffix(".dc.html") for group in display.values() for b in group for i in b.ids}
    rules = [r for r in id_rules() if ds.in_scope(state, r[0])]

    def page(k, text):
        return f'<a href="#page-{ds.page_id(k)}">{escape(text)}</a>' if k in documents else escape(text)

    def links(labels):
        return ", ".join(page(names[label], label) for label in labels) or "해당 없음"

    def info(key):
        entry = state["docs"][key]
        rows = [["문서 번호", escape(prefix + "-" + key)]]
        if key != "09":
            deps, uses = relations.get(ds.page_name(key), ([], []))
            rows.extend([["기준 릴리스 태그", page("09", entry["release_tag"] or "기록 없음")],
                         ["기준 커밋", escape(entry["written"])], ["근거 문서", links(deps)], ["사용처", links(uses)]])
        meta = '<table><colgroup><col style="width:168px"><col></colgroup><tbody>' + "".join(
            f"<tr><th>{label}</th><td>{value}</td></tr>" for label, value in rows) + "</tbody></table>"
        if key == "00":
            return meta
        owned = [[escape(label), escape(fmt), escape(example)] for k, label, fmt, example in rules if k == key and example]
        return meta + ("<h2>ID 규칙</h2>" + table(["ID", "형식", "예시"], owned) if owned else "")

    def document_map():
        rows = []
        for label, k in names.items():
            if k == "needs":
                continue
            number = f"{prefix}-{k}"
            rows.append([stage(k), k, page(k, label.partition(" ")[2]), "CSV" if k.startswith("V") else "개발",
                         f'<span id="{number}">{number}</span>', f'<span data-base="{k}"></span>',
                         f'<span data-status="{k}"></span>'])
        listing = table(["단계", "No", "산출물", "구분", "문서 번호", "기준 릴리스 태그", "작성 상태"], rows)
        listing = re.sub(r'<td><span data-(base|status)="([^"]+)"></span></td>', r'<td data-doc-\1="\2"></td>', listing)
        yield listing + page("needs", ds.page_name("needs"))
        if state.get("versions"):
            yield "<h2>버전 이력</h2>" + table(["버전", "시작 커밋", "끝 커밋", "끝 태그", "일자"],
                [[escape(v.get(field) or "기록 없음") for field in ("version", "since", "until", "until_tag", "date")]
                 for v in state["versions"]])
        yield "<h2>ID 소유 규칙</h2>" + table(["ID", "소유 문서", "형식", "예시"],
            [[escape(label), page(k, ds.page_name(k)), escape(fmt), escape(example)] for k, label, fmt, example in rules])
        yield "<h2>문서 간 관계</h2>" + table(["문서", "근거 문서", "사용처 문서"],
            [[page(names[name], name), links(deps), links(uses)] for name, (deps, uses) in relations.items()])

    for key, group in display.items():
        if only and key != only:
            continue
        emitted = set()
        list_columns = document_index.LISTS.get(ds.page_id(key))
        if list_columns:
            details = {}
            for detail in group:
                for ident in ID.findall(detail.title):
                    details.setdefault(ident, detail.name.removesuffix(".dc.html"))
        if key == "02":
            summaries = {ident: description for ident, _, description, _ in feature_index.entries(documents[key])}
        if key == "07":
            domains = erd_domains.Domains(group)
            css_erd = (TEMPLATES / "erd.css").read_text(encoding="utf-8")
        for pos, board in enumerate(group, 1):
            def anchor(m):
                ident = m[0]
                if ident in board.ids and ident not in emitted:
                    emitted.add(ident)
                    return f'<span id="{ident}">{ident}</span>'
                if ident in targets:
                    return f'<a href="#artboard-{targets[ident]}">{ident}</a>'
                owner = ds.id_owner(ident)
                if owner in documents or (not only and key.startswith("V")):
                    raise ValueError(f"{board.name} {ident} 소유 문서 {owner} 정의 없음")
                return f'<span data-unowned="{owner}" data-ref="{ident}">{ident}</span>'

            def inline(text):
                return "".join(f"<code>{escape(v)}</code>" if n % 2 else ID.sub(anchor, escape(v))
                               for n, v in enumerate(text.split("`")))

            title = f"{prefix}-{key} {ds.page_name(key).partition(' ')[2] if key != 'needs' else ds.page_name(key)} {pos}/{len(group)} "
            heading = escape(title) + inline(board.title)
            screen = ""
            board_css = css + css_erd if key == "07" else css
            if key in ("01", "15"):
                board_css += (TEMPLATES / "planning.css").read_text(encoding="utf-8")
            body = [info(key)] if pos == 1 else []
            if key == "00":
                body.extend(document_map())
            elif key in OVERVIEWS and board.title == OVERVIEWS[key]:
                if key == "07":
                    body.append(domains.index())
                    body.append(erd_overview.overview(group, domains))
                else:
                    module, style = (api_index, "api-index") if key == "08" else (ia_tree, "ia-tree")
                    board_css += (TEMPLATES / (style + ".css")).read_text(encoding="utf-8")
                    body.append(module.render(group))
            elif key == "05" and board.title == "화면 대응":
                body.append(design_boards.summary(documents, inline, table))
            else:
                if key == "07":
                    diagram = domains.diagram(board)
                    if diagram:
                        body.append('<div class="erd-key"><a href="#artboard-' + group[0].name.removesuffix(".dc.html")
                                    + '">전체 ERD</a><span>PK 기본 키</span><span>FK 외래 키</span>'
                                      '<span>테이블 이름을 선택하면 컬럼 정의가 열립니다.</span></div>')
                        body.append(diagram)
                parts = list(board.parts)
                if key in ("V12", "needs") and pos == 1:
                    at = int(key == "V12")
                    parts[at:at] = [("table", t) for t in rollups(key, documents)]
                if key == "04":
                    frames = [t for k, t in parts if k == "table" and t.kind == "screen"]
                    notes = [t for k, t in parts if k == "table" and t.head[:2] == ["번호", "영역"]]
                    if len(frames) != len(notes) or len(frames) > 1:
                        raise ValueError("04 화면 보드마다 와이어프레임과 설명 한 쌍 필요")
                    if frames:
                        sid = frames[0].data[0][0]
                        screen = f' data-screen="{escape(sid)}"'
                        board_css += story_css
                for n, (kind, item) in enumerate(parts):
                    if key == "05" and kind == "table" and item.head == design_boards.COLUMNS:
                        board_css += (TEMPLATES / "design.css").read_text(encoding="utf-8")
                        body.append(design_boards.figure(root, item.data[0]))
                        continue
                    if screen:
                        if item is notes[0] or (kind == "heading" and item in ("와이어프레임", "화면 설명")):
                            continue
                        if item is frames[0]:
                            body.append(storyboard(story, item, notes[0], screens.get(sid, board.title), inline))
                            continue
                        if kind == "table" and item.head[:2] == ["기능", "사용 권한"]:
                            body.append(feature_cards(item, features, inline))
                            continue
                    if kind == "feature":
                        ident, name = item
                        description = summaries.pop(ident, None)
                        attrs = ""
                        if description is not None:
                            summary = escape(description.replace("`", ""))
                            attrs = f' id="feature-{ident}" data-summary="{summary}"'
                        label = escape(name.replace("`", ""))
                        body.append(f"<h2{attrs}>{ident} {label}</h2>")
                    elif kind == "heading":
                        body.append(f"<h2>{inline(item)}</h2>")
                    elif kind == "item":
                        body.append(f"<ul><li>{inline(item)}</li></ul>")
                    elif kind == "json":
                        body.append(f"<pre><code data-json>{escape(item)}</code></pre>")
                    else:
                        if item.kind:
                            uid = f"{ds.page_id(key)}-{pos}-{n}"
                            diagram = domains.related(board, item, uid) if key == "07" and item.kind == "erd" else ""
                            body.append(diagram or diagrams.render(item.kind, item.head, item.data, uid))
                        data = [[inline(cell) for cell in row] for row in item.data]
                        if list_columns:
                            document_index.link_names(list_columns, item, data, details)
                        body.append(table(item.head, data))
            raw = shell.substitute(css=board_css, screen=screen, pid=ds.page_id(key), title=heading, body="\n".join(body))
            yield key, {"file": board.name, "source": origins[board.name], "title": title + board.title.replace("`", ""), "h": 800}, raw
