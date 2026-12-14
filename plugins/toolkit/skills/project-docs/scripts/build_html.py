#!/usr/bin/env python3
"""project/의 보드를 로컬에서 여는 정적 html로 만든다. 표준 라이브러리만 쓴다.

  python3 build_html.py [--out <출력 폴더>]   (기본 docs/project-docs)

canvas.json의 pages 순서대로 <out>/html/d00-문서-맵.html처럼 페이지 ID와 제목으로 파일을 만든다.
보드는 폭 1280 카드로 세로로 잇고 #page-P와 다른 페이지의 #artboard-X 링크에 대상 파일명을 넣는다.
support.js와 data-dc-script 같은 스크립트는 넣지 않는다. <out>/html/index.html은 문서 목록이다.
docs-state.json에 버전이 있으면 목록 위에 현재 버전과 이전 버전 링크를 둔다. 동결본(frozen)은 다시 빌드하지 않는다.
"""
import argparse
import html
import json
import os
import re
import sys

import document_index
from measure_heights import board_parts

CSS = """

.pd-home{color:#192837;font:16px/1.55 sans-serif;max-width:1050px;margin:40px auto;padding:0 24px}
.pd-home h1{font-size:28px;margin-bottom:6px}
.pd-home h2{font-size:18px;margin:32px 0 8px}
.pd-ver{margin:0;color:#516077}
.pd-home a,.pd-index a{color:#183953;text-underline-offset:3px}
.pd-list{margin:0;padding:0;list-style:none;columns:300px;column-gap:24px}
.pd-list a{display:block;padding:9px 0;border-bottom:1px solid #d8e0e7;break-inside:avoid}
.pd-index{position:sticky;top:0;z-index:10;background:white;border-bottom:1px solid #cdd6de;
 display:flex;align-items:center;padding:0 20px;gap:20px;font:14px/1.5 sans-serif;white-space:nowrap;min-height:45px}
.pd-index summary{cursor:pointer;font-weight:600;text-overflow:ellipsis;overflow:hidden;max-width:40vw;list-style-position:inside}
.pd-index details div{position:absolute;left:16px;top:100%;max-height:65vh;max-width:calc(100vw - 68px);overflow:auto;
 border:1px solid #cdd6de;background:white;padding:8px 16px}
.pd-index details a{display:block;padding:6px 0}
.pd-sections{display:flex;gap:16px;overflow-x:auto;padding:12px 0}
.pd-index a,.pd-list a{text-decoration:none}
.pd-index a:hover,.pd-list a:hover,.pd-index [aria-current]{text-decoration:underline}
body{margin:0;background:#f2f5f7;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#1c2c3b}
:focus-visible{outline:2px solid #0d716d;outline-offset:3px}
section.pd-board{width:1280px;max-width:100%;margin:40px auto;background:white;scroll-margin-top:72px;
 border-radius:10px;box-shadow:0 1px 4px #10283b17;overflow:auto}
.pd-board>main{line-height:1.55;font-size:15px;color:#1c2c3b;box-sizing:border-box}
.pd-board>main>h1{font-size:24px!important;line-height:1.35;margin:0 0 16px!important;letter-spacing:-.02em}
.pd-prefix{display:block;font-size:14px;font-weight:500;color:#52697b;letter-spacing:0;margin-bottom:5px}
.pd-board>main>h2{font-size:18px!important;margin:28px 0 10px!important}
.pd-meta{color:#456075;font-size:14px;margin:0 0 20px;border-block:1px solid #dbe3e9}
.pd-meta summary{cursor:pointer;padding:10px 0;font-weight:600}
.pd-meta[open]{padding-bottom:12px}
.pd-meta h2{font-size:16px!important;margin:16px 0 6px!important}
.pd-board :is(main,.pd-meta)>table{font-size:14px!important;line-height:1.55!important;
 width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
.pd-board :is(main:not([data-screen]),.pd-meta)>table{table-layout:auto!important;margin-bottom:16px}
.pd-board :is(main:not([data-screen]),.pd-meta)>table>:is(thead,tbody,tfoot)>tr>:is(td,th){min-width:5em}
.pd-board :is(main,.pd-meta)>table>:is(thead,tbody)>tr>:is(td,th){
 padding:9px 12px!important;border:1px solid #d4dee5!important;vertical-align:top;word-break:keep-all}
.pd-board :is(main,.pd-meta)>table>:is(thead,tbody)>tr>th{background:#eaf0f4!important;color:#274059;text-align:left}
.pd-board main>table>tbody>tr:hover{background:#f1f8fa}
.pd-board main>table a,.pd-meta a{color:#145c71;text-decoration-color:#87abb7}
.pd-board main>pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f0f5f8;
 padding:12px 16px;font-size:14px;border-radius:4px}
.pd-board main>svg{display:block;margin:12px auto 24px;max-width:100%;height:auto}
@media(max-width:1279px){
 section.pd-board{margin:16px auto;border-radius:0}
 .pd-board>main:not([data-screen]){width:100%!important;padding:24px!important}
 .pd-board main>table{min-width:560px}
 .pd-board main>svg{min-width:760px}
 .pd-index{gap:12px;padding:0 12px}
}
@media screen and (max-width:1279px){
 .pd-board main:not([data-screen])>table:has(> :is(thead,tbody)>tr>:nth-child(5)){min-width:960px}
}
@media(max-width:680px){.pd-index{flex-wrap:wrap;gap:0 16px;padding-top:10px}
 .pd-index summary{max-width:70vw}.pd-sections{width:100%}.pd-sections:empty{display:none}
 section.pd-board{scroll-margin-top:96px}.pd-board>main>h1{font-size:21px!important}}
@media print{.pd-index{display:none}.pd-meta::details-content{content-visibility:visible}
 section.pd-board{break-before:page;margin:0;box-shadow:none;overflow:visible}tr,svg{break-inside:avoid}}
section.pd-board a{text-underline-offset:3px}
section.pd-board td,section.pd-board th{overflow-wrap:anywhere}

"""


def slug(f):
    return re.sub(r"[^A-Za-z0-9_-]", "-", f[: -len(".dc.html")])


def page_filename(p):
    pid = p["id"]
    name = p.get("name", "").strip()
    # d00은 00, v05-ds와 v05-dr은 V05로 시작하는 제목을 쓴다.
    number, _, title = name.partition(" ")
    if "d" + number == pid or number.lower() == pid.split("-")[0]:
        name = title
    suffix = re.sub(r"[^\w]+", "-", name).strip("-")
    return pid + ("-" + suffix if suffix else "") + ".html"


def page_link(p, cur=None):
    current = ' aria-current="page"' if p["id"] == cur else ""
    return f'<a href="{html.escape(page_filename(p))}"{current}>{html.escape(p.get("name", p["id"]))}</a>'


def nav(pages, page, sections, outline):
    links = "".join(page_link(p, page["id"]) for p in pages)
    title = html.escape(page.get("name", page["id"]))
    jumps = []
    if outline:
        label = "기능 목록" if page["id"] == "d02" else "목차"
        jumps.append(f'<a href="#pd-contents">{label}</a>')
    if len(sections) > 1:
        for i, (target, label) in enumerate(sections, 1):
            jumps.append(f'<a href="#{target}">{i}. {html.escape(label)}</a>')
    return ('<nav class="pd-index" aria-label="문서 탐색"><a href="index.html">목록</a>'
            f'<details><summary>{title}</summary><div>{links}</div></details>'
            f'<div class="pd-sections">{"".join(jumps)}</div></nav>')


def contents(pages):
    groups = {"개발 문서": [], "CSV 밸리데이션": [], "확인할 사항": []}
    for p in pages:
        key = p["id"]
        group = "확인할 사항" if key == "needs" else "CSV 밸리데이션" if re.match(r"v\d", key) else "개발 문서"
        groups[group].append(f"<li>{page_link(p)}</li>")
    return "".join(f'<h2>{title}</h2><ul class="pd-list">{"".join(items)}</ul>'
                   for title, items in groups.items() if items)


def doc(title, head, body):
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>'
            f'{head}<style>{CSS}</style></head><body>{body}</body></html>\n')


def reading_body(body, board):
    """문서 정보만 접고, 한 페이지에 모인 여러 SVG의 화살촉 정의를 분리한다."""
    def svg(match):
        raw = match.group()
        for name in re.findall(r"""<marker\b[^>]*\sid=["']([^"']+)["']""", raw):
            target = f"{board}-{match.start()}-{name}"
            raw = re.sub(r"""(<marker\b[^>]*\sid=["'])""" + re.escape(name) + r"""(["'])""",
                         lambda m: m[1] + target + m[2], raw)
            raw = raw.replace(f"url(#{name})", f"url(#{target})")
        return raw

    body = re.sub(r"<svg\b.*?</svg>", svg, body, flags=re.S)
    # 원문 순서와 링크를 유지하고, 반복되는 문서 번호와 페이지 번호의 시각적 비중만 낮춘다.
    body = re.sub(r"(<h1\b[^>]*>)([^<\n]+?\s+\d+/\d+\s+)(?=\S)",
                  r'\1<span class="pd-prefix">\2</span>', body, count=1)
    first = re.search(r"</h1>\s*(<table\b.*?</table>)", body, re.S)
    if not first:
        return body
    labels = re.findall(r"<tr\b[^>]*>\s*<t[dh]\b[^>]*>\s*([^<]+?)\s*</t[dh]>", first[1])
    if len(labels) != len(re.findall(r"<tr\b", first[1])):
        return body
    if "문서 번호" not in labels or set(labels) - {"항목", "문서 번호", "문서 버전", "기준 릴리스 태그", "기준 커밋", "근거 문서", "사용처"}:
        return body
    end = first.end()
    rule = re.match(r"\s*(?:<h2\b[^>]*>ID 규칙</h2>\s*)?(<table\b.*?</table>)", body[end:], re.S)
    title = "문서 정보"
    if rule and re.sub(r"<[^>]+>|\s", "", rule[1]).startswith("ID형식예시"):
        title += "와 ID 규칙"
        end += rule.end()
    return (body[:first.start(1)] + f'<details class="pd-meta"><summary>{title}</summary>'
            + body[first.start(1):end] + "</details>" + body[end:])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/project-docs")
    a = ap.parse_args(argv)
    try:
        with open(os.path.join(a.out, "docs-state.json"), encoding="utf-8") as f:
            state = json.load(f)
    except FileNotFoundError:
        state = {}
    if state.get("frozen"):
        print("ERROR: 동결된 버전은 다시 빌드하지 않는다")
        return 2
    proj = os.path.join(a.out, "project")
    with open(os.path.join(proj, "canvas.json"), encoding="utf-8") as f:
        canvas = json.load(f)
    pages, boards = canvas.get("pages", []), canvas.get("boards", {})
    page_of = {slug(f): e.get("page") for f, e in boards.items()}
    files = {p["id"]: page_filename(p) for p in pages}
    names = {p["id"]: p.get("name", "") for p in pages}

    def pending_page(m):
        # 순차 작성으로 나중에 생긴 문서의 이름만 연결한다. 항목 이름은 추측하지 않는다.
        target = state.get("docs", {}).get(m[1], {}).get("page")
        name = names.get(target, "")
        if name and html.unescape(m[2]).strip() in (name, name.partition(" ")[2]):
            return f'<a href="{html.escape(files[target])}">{m[2]}</a>'
        return m[0]

    out_dir = os.path.join(a.out, "html")
    rendered, broken = {}, []
    n = 0
    for p in pages:
        pid = p["id"]

        def link(m):
            kind, target = m[2], m[3]
            if kind == "page" and target in files:
                return f'href="{html.escape(files[target])}"'
            if kind == "artboard" and page_of.get(target) in files:
                prefix = "" if page_of[target] == pid else html.escape(files[page_of[target]])
                return f'href="{prefix}#artboard-{target}"'
            broken.append(f"{f} #{kind}-{target}")
            return m.group(0)

        mine = sorted((f for f, e in boards.items() if e.get("page") == pid), key=lambda f: (boards[f].get("y", 0), boards[f].get("x", 0)))
        styles, cards = [], []
        for f in mine:
            with open(os.path.join(proj, f), encoding="utf-8") as fh:
                style, body = board_parts(fh.read())
            if style not in styles:
                styles.append(style)
            body = re.sub(r"""(?<![\w-])href\s*=\s*(["'])#(artboard|page)-([^"']*)\1""", link, body)
            body = re.sub(r'<span data-unowned="([^"]+)">([^<]+)</span>', pending_page, body)
            body = reading_body(body, slug(f))
            cards.append(f'<section class="pd-board" id="artboard-{slug(f)}">{body}</section>')
            n += 1
        sections = []
        for i, f in enumerate(mine, 1):
            label = re.sub(r"^.*?\s+\d+/\d+\s*", "", boards[f].get("title") or "")
            sections.append(("artboard-" + slug(f), label or f"{i}번 보드"))
        outline = document_index.render(p, sections, cards)
        rendered[pid] = doc(p.get("name", pid), "".join(styles), nav(pages, p, sections, outline) + outline + "".join(cards))
    # 모든 보드의 링크를 확인한 뒤에만 기존 열람본을 교체한다.
    if broken:
        for issue in broken:
            print("BUILD FAIL 링크 " + issue)
        return 1
    os.makedirs(out_dir, exist_ok=True)
    for pid, page in rendered.items():
        with open(os.path.join(out_dir, files[pid]), "w", encoding="utf-8") as fh:
            fh.write(page)
    ver = state.get("version") if isinstance(state.get("version"), str) else None
    prev = ", ".join(f'<a href="../{html.escape(v["dir"])}/html/index.html">{html.escape(v["version"])}</a>' for v in state.get("versions", []))
    ver_line = f'<p class="pd-ver">현재 버전 {html.escape(ver)}' + (f", 이전 버전: {prev}" if prev else "") + "</p>" if ver else ""
    title = canvas.get("title", "문서 목록")
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(doc(title, "", f'<main class="pd-home"><h1>{html.escape(title)}</h1>{ver_line}{contents(pages)}</main>'))
    print(f"BUILD OK pages={len(pages)} boards={n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
