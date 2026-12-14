#!/usr/bin/env python3
"""Design 캔버스 로컬 사본(project/)에서 읽기 전용 md와 INDEX.md를 만든다. 표준 라이브러리만 쓴다.

  python3 dc2md.py <docs/artifacts/<id>>

입력: <dir>/project/canvas.json, <dir>/project/*.dc.html
출력: <dir>/md/<page-id>.md (캔버스 페이지마다 하나, 매번 다시 쓴다), <dir>/INDEX.md
md는 화면 글자만 담는다. 색, 크기, 레이아웃은 project/의 HTML이 원본이다.
"""
import json
import os
import re
import sys
from html.parser import HTMLParser

SKIP = {"script", "style", "helmet", "head", "svg", "template"}
BLOCK = {"p", "div", "section", "article", "header", "footer", "main", "aside", "nav", "figure",
         "figcaption", "blockquote", "form", "fieldset", "label", "button", "details", "summary", "dl", "dt", "dd"}
HEAD = {f"h{i}": i for i in range(1, 7)}


class Extract(HTMLParser):
    """<x-dc> 안의 글자를 md 줄로. 표는 md 표로, 목록은 '- '로."""

    def __init__(self, project_docs=False):
        super().__init__(convert_charrefs=True)
        self.project_docs = project_docs
        self.pre = None
        self.lines, self.buf = [], []
        self.skip = 0
        self.inside = False
        self.prefix = ""
        self.table = None
        self.row = None
        self.cell = None

    def flush(self):
        text = re.sub(r"\s+", " ", "".join(self.buf)).strip()
        self.buf = []
        if text:
            self.lines.append(self.prefix + text)
        self.prefix = ""

    def handle_starttag(self, tag, attrs):
        if tag == "x-dc":
            self.inside = True
            return
        if not self.inside:
            return
        if tag in SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if self.project_docs and tag == "pre" and self.cell is None:
            self.flush()
            self.pre = []
        elif self.pre is not None:
            if tag == "br":
                self.pre.append("\n")
        elif tag == "table":
            self.flush()
            self.table = []
            self.rowspans = {}
        elif tag == "tr" and self.table is not None:
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
            span = dict(attrs).get("rowspan") or ""
            self.rowspan = int(span) if span.isdecimal() else 1
        elif tag == "br":
            (self.cell if self.cell is not None else self.buf).append(" ")
        elif tag in HEAD:
            self.flush()
            self.prefix = "#" * min(HEAD[tag] + (1 if self.project_docs else 2), 6) + " "
        elif tag == "li":
            self.flush()
            self.prefix = "- "
        elif tag in BLOCK:
            self.flush()
        elif tag == "img":
            alt = dict(attrs).get("alt")
            if alt:
                self.buf.append(f" [이미지: {alt}] ")

    def fill_rowspans(self):
        while len(self.row) in self.rowspans:
            col = len(self.row)
            remaining, value = self.rowspans.pop(col)
            self.row.append(value)
            if remaining > 1:
                self.rowspans[col] = remaining - 1, value

    def handle_endtag(self, tag):
        if tag == "x-dc":
            self.flush()
            self.inside = False
            return
        if not self.inside:
            return
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if self.pre is not None:
            if tag == "pre":
                code = "".join(self.pre).strip("\n")
                self.pre = None
                language = ""
                if code.lstrip().startswith(("{", "[")):
                    language = "json"
                elif re.match(r"\s*(?:[A-Z]+ /|HTTP/)", code):
                    language = "http"
                self.lines.extend(["", f"```{language}\n{code}\n```", ""])
            return
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.fill_rowspans()
            value = re.sub(r"\s+", " ", "".join(self.cell)).strip().replace("|", "\\|")
            if self.rowspan > 1:
                self.rowspans[len(self.row)] = self.rowspan - 1, value
            self.row.append(value)
            self.cell = None
        elif tag == "tr" and self.row is not None and self.table is not None:
            self.fill_rowspans()
            if any(self.row):
                self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            rows, self.table = self.table, None
            if rows:
                n = max(len(r) for r in rows)
                rows = [r + [""] * (n - len(r)) for r in rows]
                self.lines.append("")
                self.lines.append("| " + " | ".join(rows[0]) + " |")
                self.lines.append("|" + "---|" * n)
                self.lines.extend("| " + " | ".join(r) + " |" for r in rows[1:])
                self.lines.append("")
        elif tag in HEAD or tag == "li" or tag in BLOCK:
            self.flush()

    def handle_data(self, data):
        if not self.inside or self.skip:
            return
        if self.pre is not None:
            self.pre.append(data)
        else:
            (self.cell if self.cell is not None else self.buf).append(data)


def extract(path, project_docs=False):
    p = Extract(project_docs)
    with open(path, encoding="utf-8") as f:
        p.feed(f.read())
    p.flush()
    out, prev = [], None
    for line in p.lines:
        if line == prev and line:
            continue
        out.append(line)
        prev = line
    return "\n".join(out).strip()


def main(d):
    project = os.path.join(d, "project")
    with open(os.path.join(project, "canvas.json"), encoding="utf-8") as f:
        canvas = json.load(f)
    pages = canvas.get("pages") or [{"id": "main", "name": canvas.get("title", "main")}]
    first = pages[0]["id"]
    boards = canvas.get("boards", {})
    order = canvas.get("order") or list(boards)
    order += [b for b in boards if b not in order]
    by_page = {p["id"]: [] for p in pages}
    for b in order:
        if b in boards:
            by_page.setdefault(boards[b].get("page", first), []).append(b)
    notes = {}
    for n in canvas.get("notes", {}).values():
        if not n.get("kind") and n.get("text"):
            notes.setdefault(n.get("page", first), []).append(n["text"])

    md_dir = os.path.join(d, "md")
    if os.path.isfile(os.path.join(d, "docs-state.json")) and (
            os.path.isfile(os.path.join(md_dir, "inventory.md")) or
            any(os.path.isdir(os.path.join(md_dir, sub)) for sub in ("dev", "csv", "reviews"))):
        print("Markdown 원본은 project-docs의 pipeline.py로 빌드한다", file=sys.stderr)
        return 2
    os.makedirs(md_dir, exist_ok=True)
    for old in os.listdir(md_dir):
        if old.endswith(".md"):
            os.remove(os.path.join(md_dir, old))
    title = canvas.get("title", os.path.basename(os.path.abspath(d)))
    project_docs = os.path.isfile(os.path.join(d, "docs-state.json"))
    if project_docs:
        guide = "[프로젝트 문서 열기](html/index.html)" if os.path.isfile(os.path.join(d, "html", "index.html")) else ""
        index = [f"# {title}", "", guide, ""]
    else:
        guide = "열람: `html/`에서 `python3 -m http.server` 뒤 `<보드>.dc.html`을 연다. 아카이브: `pdf/<page>.pdf`."
        index = [f"# {title}", "",
                 "`project/`가 원본이다. `md/`, `INDEX.md`는 `dc2md.py`가 다시 만든다. 직접 고치지 않는다.",
                 guide, ""]
    names = {p["id"]: p.get("name", p["id"]) for p in pages}
    missing = []
    for pid, blist in by_page.items():
        if not blist and not notes.get(pid):
            continue
        name = names.get(pid, pid)
        body = [f"# {name}", ""]
        if project_docs:
            index.append(f"- [{name}](md/{pid}.md)")
        else:
            body += [f"캔버스 페이지 `{pid}`. 원본: `../project/`.", ""]
            index += [f"## {name} (`{pid}`)", "", f"md: [md/{pid}.md](md/{pid}.md)", "",
                      "| 보드 | 파일 |", "|---|---|"]
        if notes.get(pid):
            body += ["## 캔버스 메모", ""] + [f"- {t}" for t in notes[pid]] + [""]
        for b in blist:
            bt = boards[b].get("title") or b
            src = os.path.join(project, b)
            if not project_docs:
                index.append(f"| {bt} | `project/{b}` |")
            if not os.path.exists(src):
                missing.append(b)
                continue
            content = extract(src, project_docs)
            if project_docs:
                first_line, _, rest = content.partition("\n")
                if first_line == f"## {bt}":
                    content = rest.lstrip("\n")
                body += [f"## {bt}", "", content, ""]
            else:
                body += [f"## {bt}", "", f"`project/{b}`", "", content, ""]
        if not project_docs:
            index.append("")
        with open(os.path.join(md_dir, f"{pid}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(body).rstrip() + "\n")
    with open(os.path.join(d, "INDEX.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(index).rstrip() + "\n")
    for b in missing:
        print(f"WARN 보드 파일 없음: project/{b}", file=sys.stderr)
    print(f"DC2MD OK pages={sum(1 for v in by_page.values() if v)} boards={len(order) - len(missing)} missing={len(missing)}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
