"""07의 도메인 목록과 컬럼 정의로 클래스 형태의 테이블 관계도를 만든다."""
from collections import Counter, defaultdict
from html import escape
import re

from diagrams import WIDTH, wrap
from erd_overview import schema


CATALOG = ["테이블 ID", "테이블", "용도"]
BOX = 468


def link(board, label):
    return f'<a href="#artboard-{escape(board.name.removesuffix(".dc.html"))}">{label}</a>'


class Domains:
    def __init__(self, boards):
        self.tables, edges = schema(boards)
        self.domains, self.owner, self.detail = {}, {}, {}
        self.numbers = {}
        self.columns = defaultdict(list)
        self.targets = {}
        self.refs = {(s, r.split()[0]): (d, r.split()[-1]) for s, d, r in edges}
        by_id = {ident: name for name, (ident, _) in self.tables.items()}
        for board in boards:
            names = [row[1].strip("`") for head, row, _ in board.rows if head == CATALOG and "삭제됨" not in row]
            if names:
                self.numbers[board.name] = f"{len(self.domains)+1:02}"
                self.domains[board.name] = (board, names)
                for name in names:
                    self.owner[name] = board
            name = by_id.get(board.title.partition(" ")[0])
            for head, row, _ in board.rows:
                if name and head[:1] == ["컬럼"] and "키" in head and "삭제됨" not in row:
                    self.detail.setdefault(name, board)
                    column = dict(zip(head, row))
                    fk = re.search(r"\bFK\s+([\w.]+)\.(\w+)", column["키"])
                    if fk:
                        self.targets[name, row[0]] = fk.groups()
                    self.columns[name].append((row[0], column.get("타입", ""), column["키"]))

    def index(self):
        cols = min(3, len(self.domains))
        heading = '<th scope="col">도메인</th><th scope="col">테이블 수</th>' * cols
        cells = []
        for board, names in self.domains.values():
            label = f'{self.numbers[board.name]} {escape(board.title)}'
            cells.append(f'<td>{link(board, label)}</td><td>{len(names)}</td>')
        cells.extend(['<td></td><td></td>'] * (-len(cells) % cols))
        rows = "".join("<tr>" + "".join(cells[i:i+cols]) + "</tr>" for i in range(0, len(cells), cols))
        return (f'<table class="erd-index" aria-label="도메인별 ERD"><thead><tr>{heading}</tr></thead>'
                f'<tbody>{rows}</tbody></table>')

    def diagram(self, board):
        if board.name not in self.domains:
            return ""
        _, names = self.domains[board.name]
        if not all(self.columns[n] for n in names):
            return ""
        # 도메인 내부 관계가 없을 때는 여러 테이블이 함께 참조하는 공통 테이블도 그린다.
        targets = Counter(d for (src, _), (d, _) in self.refs.items() if src in names)
        shared = []
        if not targets.keys() & set(names):
            shared = [n for n, count in targets.most_common(1) if count > 1 and self.columns[n]]
        return self._draw(board, names, shared)

    def related(self, board, table, uid):
        names = list(dict.fromkeys(row[0].strip("`") for row in table.data))
        if not all(self.columns[n] for n in names) or len(names) > 12:
            return ""
        sources = [n for n in names if any(row[0].strip("`") == n and row[2] for row in table.data)]
        sources = sources or names
        return self._draw(board, sources, [n for n in names if n not in sources], detail=True, uid=uid)

    def _card(self, name, compact, detail):
        ident, purpose = self.tables[name]
        domain = self.owner[name]
        rows = self.columns[name]
        keys = [r for r in rows if re.search(r"\b(?:PK|FK)\b", r[2])]
        other = [r for r in rows if r not in keys]
        if compact:
            shown = [r for r in rows if "PK" in r[2] or (name, r[0]) in self.targets.values()]
        else:
            shown = keys + (other if detail or len(other) <= 4 else other[:3])
        label = f'{ident}   {domain.title if compact else purpose}'
        title = wrap(name, 410)
        lines = wrap(label, 445)
        y = 18 + 22 * len(title) + 19 * len(lines)
        parts = [f'<rect width="{BOX}" height="{y}" fill="#eaf0f4" stroke="#d4dee5"/>']
        for i, line in enumerate(title + lines):
            large = i < len(title)
            parts.append(f'<text x="16" y="{25+i*22 if large else 22+len(title)*22+(i-len(title))*19}" '
                         f'fill="#274059" font-size="{17 if large else 14}" font-weight="{650 if large else 400}">{escape(line)}</text>')
        header = link(self.detail[name], "".join(parts))
        parts, ports = [header], {}
        for field, typ, key in shown:
            pk = bool(re.search(r"\bPK\b", key))
            fk = self.targets.get((name, field))
            key_label = "/".join(k for k, present in (("PK", pk), ("FK", fk)) if present)
            left = wrap(field, 348)
            right = wrap(typ, 240)
            target = wrap(f'{fk[0]}.{fk[1]} {self.refs[name, field][1]}', 348) if fk else []
            height = 12 + max(len(left), len(right)) * 18 + (4 + 18*len(target) if fk else 0)
            ports[field] = y + 15
            parts.append(f'<g data-field="{escape(field)}" transform="translate(0 {y})">'
                         f'<rect width="{BOX}" height="{height}" fill="white" stroke="#d4dee5"/>'
                         f'<path d="M54 0v{height}M302 0v{height}" stroke="#d4dee5"/>')
            if key_label:
                parts.append(f'<text x="27" y="20" text-anchor="middle" font-weight="600" font-size="12" fill="#274059">{key_label}</text>')
            for i, text in enumerate(left):
                parts.append(f'<text x="64" y="{20+i*18}" font-family="monospace" font-size="13">{escape(text)}</text>')
            for i, text in enumerate(right):
                parts.append(f'<text x="452" y="{20+i*18}" text-anchor="end" font-family="monospace" font-size="12" fill="#53657c">{escape(text)}</text>')
            for i, line in enumerate(target):
                ty = height - 9 - 18*(len(target)-1-i)
                parts.append(link(self.owner[fk[0]], f'<text x="64" y="{ty}" fill="#145c71" font-size="13">{escape(line)}</text>'))
            parts.append('</g>')
            y += height
        if not compact and len(rows) > len(shown):
            parts.append(link(self.detail[name], f'<text x="16" y="{y+21}" fill="#145c71">나머지 컬럼 {len(rows)-len(shown)}개 보기</text>'))
            y += 32
        return y, ports, "".join(parts)

    def _draw(self, board, names, shared, detail=False, uid=None):
        cards = {n: self._card(n, n in shared, detail) for n in names + shared}
        edges = [(s, f, d) for (s, f), (d, _) in self.refs.items() if s in names and d in cards]
        # 두 열 안쪽에만 포트를 둬 다른 테이블을 가로지르지 않는다.
        lanes = [0, 0]
        positions = {}
        for name, (height, _, _) in cards.items():
            lane = int(lanes[0] > lanes[1])
            positions[name] = (lane, lanes[lane]+8)
            lanes[lane] += height + 26
        uid = (uid or board.name.split(".")[0]) + "-fk"
        height = max(lanes)
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" class="erd-domain" role="img" aria-label="{escape(board.title)}" '
                 f'viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" fill="#18334a" font-size="14">',
                 f'<defs><marker id="{uid}" viewBox="0 0 8 8" refX="8" refY="4" markerWidth="5" markerHeight="5" orient="auto">'
                 '<path d="M0 0L8 4L0 8Z" fill="#356887"/></marker></defs>']
        incoming = Counter(self.targets.get((s, f), (d, None)) for s, f, d in edges)
        used = Counter()
        for s, f, d in edges:
            a, y = positions[s]
            b, v = positions[d]
            x, u = (WIDTH-BOX-8 if a else BOX+8), (WIDTH-BOX-8 if b else BOX+8)
            y += cards[s][1].get(f, 26)
            target = self.targets.get((s, f), (d, None))
            used[target] += 1
            v += cards[d][1].get(target[1], 26) + round(24 * (used[target] / (incoming[target]+1) - .5))
            bend = 90 if a != b else 65
            rel = self.refs[s, f][1]
            if rel in ("N:1", "1:1"):
                end = x + (-16 if a else 16)
                marks = f"M{x} {y-7}L{end} {y}L{x} {y+7}" if rel == "N:1" else f"M{end} {y-7}v14"
                parts.append(f'<path d="{marks}" fill="none" stroke="#356887" stroke-width="2"/>')
            parts.append(f'<path data-fk="{escape(s+"."+f)}" d="M{x} {y}h{-16 if a else 16}C{x+(-bend if a else bend)} {y} '
                         f'{u+(-bend if b else bend)} {v} {u} {v}" stroke="#356887" fill="none" stroke-width="2" '
                         f'marker-end="url(#{uid})"><title>{escape(s+"."+f+" 참조 "+d)}</title></path>')
        for name, (h, _, body) in cards.items():
            lane, y = positions[name]
            x = WIDTH-BOX-8 if lane else 8
            parts.append(f'<g data-table="{escape(name)}" transform="translate({x} {y})">'
                         f'<rect data-node="{escape(name)}" width="{BOX}" height="{h}" fill="white" stroke="#d4dee5"/>{body}</g>')
        return "".join(parts) + "</svg>"
