"""검토용 보드, 기본 스타일을 채운 새 보드, 제공 정보 후보를 표준 출력으로만 낸다."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import docs_state as ds


SKELETON = (Path(__file__).resolve().parents[1] / "references/board-skeleton.dc.html").read_text(encoding="utf-8")
STYLES = dict(re.findall(r'<(h1|h2|table|th|td) (style="[^"]*")', SKELETON))
DECORATION = re.compile(r"(?:border[\w-]*|padding[\w-]*|margin[\w-]*|text-align|vertical-align|"
                        r"background(?:-color)?|font-(?:size|weight)|line-height|width)\s*:", re.I)
PRESERVE = re.compile(r"url\s*\(|(?:font-size|width|line-height)\s*:\s*0", re.I)
ATTR = re.compile(r"""("[^"]*"|'[^']*')|(\s+style\s*=\s*(?:"[^"]*"|'[^']*'))""", re.I)


class StyleEdits(HTMLParser):
    """시작 태그만 바꾸고 나머지 원문은 다시 직렬화하지 않는다."""

    def __init__(self, text, render):
        super().__init__()
        self.render = render
        self.svg = 0
        self.lines = [0] + [m.end() for m in re.finditer("\n", text)]
        self.edits = []
        self.styles = {}
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        if tag == "svg":
            self.svg += 1
        if self.svg:
            return
        raw = self.get_starttag_text()
        fields = dict(attrs)
        style = fields.get("style")
        if self.render and tag in STYLES and "style" not in fields:
            replacement = re.sub(r"(/?>)$", " " + STYLES[tag] + r"\1", raw)
        elif (not self.render and style and not PRESERVE.search(style)
              and all(DECORATION.match(s.strip()) for s in style.split(";") if s.strip())):
            replacement = ATTR.sub(r"\1", raw)
        elif (not self.render and style and len(style) >= 45 and not PRESERVE.search(style)
              and not re.search(r"display\s*:\s*none|visibility|opacity|clip-path|overflow", style, re.I)):
            # 시안의 반복 스타일은 첫 원문을 남기고 같은 보드 안에서만 참조한다.
            ref = self.styles.get(style)
            if ref is None:
                self.styles[style] = len(self.styles) + 1
                replacement = re.sub(r"(/?>)$", f' data-style-id="{self.styles[style]}"' + r"\1", raw)
            else:
                replacement = ATTR.sub(lambda m: m[1] or f' data-style-ref="{ref}"', raw)
        else:
            return
        line, col = self.getpos()
        start = self.lines[line - 1] + col
        self.edits.append((start, start + len(raw), replacement))

    def handle_endtag(self, tag):
        if tag == "svg":
            self.svg -= 1


def styled(text, render=False):
    parts, pos = [], 0
    for start, end, replacement in StyleEdits(text, render).edits:
        parts.extend((text[pos:start], replacement))
        pos = end
    parts.append(text[pos:])
    body = "".join(parts)
    if render:
        start = SKELETON.index("<h1")
        end = SKELETON.index("</main>")
        return SKELETON[:start] + body + "\n  " + SKELETON[end:]
    return body


class Gaps(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.rows = [], []
        self.in_row, self.line = False, 1

    def flush(self):
        value = " ".join("".join(self.cells).split())
        if "기록 없음" in value or "미정" in value:
            self.rows.append((value, self.line))
        self.cells.clear()

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.flush()
            self.in_row, self.line = True, self.getpos()[0]
        elif tag in ("td", "th", "br"):
            self.cells.append(" ")
        elif not self.in_row and tag in ("div", "p", "li", "section", "h1", "h2", "h3"):
            self.flush()

    def handle_endtag(self, tag):
        if tag == "tr":
            self.in_row = False
        if not self.in_row and tag in ("tr", "div", "p", "li", "section", "h1", "h2", "h3"):
            self.flush()

    def handle_data(self, data):
        if not self.cdata_elem:
            if not self.in_row and not self.cells:
                self.line = self.getpos()[0]
            self.cells.append(data)


def needs(out):
    project = Path(ds.project_dir(out))
    result = {}
    for key, doc in ds.load(out)["docs"].items():
        if key == ds.NEEDS:
            continue
        for board in doc["boards"]:
            name = board["file"]
            path = project / name
            if Path(name).name != name or path.is_symlink() or project.is_symlink():
                raise ds.Fail(f"보드 경로 오류: {name}")
            gaps = Gaps()
            gaps.feed(path.read_text(encoding="utf-8"))
            gaps.close()
            gaps.flush()
            for row, line in gaps.rows:
                result.setdefault(row, []).append([key, name, line])
    return [{"row": row, "sources": sources} for row, sources in result.items()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("render").add_argument("fragment", type=Path)
    commands.add_parser("review").add_argument("boards", type=Path, nargs="+")
    commands.add_parser("needs").add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        if args.cmd == "needs":
            print(json.dumps(needs(args.out), ensure_ascii=False, separators=(",", ":")))
        elif args.cmd == "render":
            print(styled(args.fragment.read_text(encoding="utf-8"), render=True), end="")
        else:
            for path in args.boards:
                print(f"<!-- {path.name} -->")
                print(styled(path.read_bytes().decode()))
    except (ds.Fail, OSError) as error:
        parser.error(str(error))
