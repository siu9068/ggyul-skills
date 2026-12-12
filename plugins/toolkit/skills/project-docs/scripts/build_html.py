#!/usr/bin/env python3
"""project/의 보드를 로컬에서 여는 정적 html로 만든다. 표준 라이브러리만 쓴다.

  python3 build_html.py [--out <출력 폴더>]   (기본 docs/project-docs)

canvas.json의 pages 순서대로 <out>/html/<page>.html을 만든다. 보드는 폭 1280 카드로 세로로 잇고 id="artboard-<보드>"를 붙인다.
보드 안 조각 링크를 바꾼다: #artboard-X는 X가 다른 페이지 보드면 <그 page>.html#artboard-X, #page-P는 P.html.
support.js와 data-dc-script 같은 스크립트는 넣지 않는다. <out>/html/index.html은 문서 목록이다.
docs-state.json에 버전이 있으면 목록 위에 현재 버전과 이전 버전 링크를 둔다. 동결본(frozen)은 다시 빌드하지 않는다.
"""
import argparse
import html
import json
import os
import re
import sys

from measure_heights import board_parts

CSS = ("body{margin:0;background:#eceff3}nav.pd-index{position:sticky;top:0;z-index:10;background:#fff;border-bottom:1px solid #ccc;"
       "padding:10px 20px;font:14px sans-serif;display:flex;flex-wrap:wrap;gap:6px 16px}nav.pd-index a{color:#1c1c1c}"
       "nav.pd-index a.on{font-weight:bold}section.pd-board{width:1280px;margin:40px auto;background:#fff;"
       "box-shadow:0 1px 4px rgba(0,0,0,.15);scroll-margin-top:60px}ul.pd-list{font:16px sans-serif;line-height:2;padding:20px 60px}"
       "p.pd-ver{font:14px sans-serif;padding:0 60px}")


def slug(f):
    return re.sub(r"[^A-Za-z0-9_-]", "-", f[: -len(".dc.html")])


def nav(pages, cur):
    links = ['<a href="index.html">목록</a>'] + [
        f'<a href="{html.escape(p["id"])}.html"{" class=on" if p["id"] == cur else ""}>{html.escape(p.get("name", p["id"]))}</a>' for p in pages]
    return f'<nav class="pd-index">{"".join(links)}</nav>'


def doc(title, head, body):
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f'<style>{CSS}</style>{head}</head><body>{body}</body></html>\n')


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
    pids = {p["id"] for p in pages}
    out_dir = os.path.join(a.out, "html")
    os.makedirs(out_dir, exist_ok=True)
    n = 0
    for p in pages:
        pid = p["id"]

        def link(m):
            kind, target = m.group(2), m.group(3)
            if kind == "page" and target in pids:
                return f'{m.group(1)}{target}.html"'
            if kind == "artboard" and page_of.get(target) not in (None, pid):
                return f'{m.group(1)}{page_of[target]}.html#artboard-{target}"'
            return m.group(0)

        mine = sorted((f for f, e in boards.items() if e.get("page") == pid), key=lambda f: (boards[f].get("y", 0), boards[f].get("x", 0)))
        styles, cards = [], []
        for f in mine:
            with open(os.path.join(proj, f), encoding="utf-8") as fh:
                style, body = board_parts(fh.read())
            styles.append(style)  # shortcut: 보드 style은 페이지 전체에 걸린다. 같은 선택자를 보드마다 다르게 쓰면 뒤 보드 값이 이긴다, 그때 보드별 범위를 씌운다
            body = re.sub(r'(href=")#(artboard|page)-([^"]*)"', link, body)
            cards.append(f'<section class="pd-board" id="artboard-{slug(f)}">{body}</section>')
            n += 1
        with open(os.path.join(out_dir, f"{pid}.html"), "w", encoding="utf-8") as fh:
            fh.write(doc(p.get("name", pid), "".join(styles), nav(pages, pid) + "".join(cards)))
    ver = state.get("version") if isinstance(state.get("version"), str) else None
    prev = ", ".join(f'<a href="../{html.escape(v["dir"])}/html/index.html">{html.escape(v["version"])}</a>' for v in state.get("versions", []))
    ver_line = f'<p class="pd-ver">현재 버전 {html.escape(ver)}' + (f", 이전 버전: {prev}" if prev else "") + "</p>" if ver else ""
    items = "".join(f'<li><a href="{html.escape(p["id"])}.html">{html.escape(p.get("name", p["id"]))}</a></li>' for p in pages)
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(doc(canvas.get("title", "문서 목록"), "", nav(pages, None) + ver_line + f'<ul class="pd-list">{items}</ul>'))
    print(f"BUILD OK pages={len(pages)} boards={n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
