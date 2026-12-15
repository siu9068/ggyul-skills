"""분할된 07의 테이블 목록과 참조 표를 하나의 FK 관계도로 그린다."""
from collections import Counter, defaultdict
from html import escape
import re

from diagrams import WIDTH, wrap


def schema(boards):
    tables, ids, edges, keys = {}, set(), {}, {}
    for board in boards:
        for head, row, _ in board.rows:
            if head == ["테이블 ID", "테이블", "용도"]:
                ident, name, purpose = (cell.strip("`") for cell in row)
                if "삭제됨" in row:
                    continue
                if not re.fullmatch(r"TBL-\d{3}", ident) or not name or name in tables or ident in ids:
                    raise ValueError(f"07 테이블 목록 중복 또는 누락 {ident} {name}")
                tables[name] = (ident, purpose)
                ids.add(ident)
    if not tables:
        raise ValueError("07 전체 ERD에 테이블 목록 필요")
    for board in boards:
        for kind, table in board.parts:
            if kind != "table" or table.kind != "erd":
                continue
            for row in table.data:
                if len(row) != 4:
                    raise ValueError("07 ERD 열 개수 오류")
                src, fields, dst, rel = (cell.replace("`", "").strip() for cell in row)
                if src not in tables or (dst and dst not in tables):
                    raise ValueError(f"07 테이블 목록과 ERD 불일치 {src} {dst}")
                if bool(dst) != bool(rel):
                    raise ValueError(f"07 {src} 참조 대상과 관계를 함께 적어야 합니다")
                if not dst:
                    continue
                # 다른 도메인에서도 같은 FK가 등장할 수 있다. 같은 대상의 별개 FK는 유지한다.
                fks = re.findall(r"\bFK\s+([\w.]+)", fields)
                if len(fks) == 1 and re.fullmatch(r"[N1M*]:[N1M*]", rel):
                    rel = f"{fks[0]} {rel}"
                column = rel.split()[0]
                if column in fks and keys.setdefault((src, column), (dst, rel)) != (dst, rel):
                    raise ValueError(f"07 FK 정의 불일치 {src}.{column}")
                edges[src, dst, rel] = None
    # 컬럼 정의와 대조할 수 있는 FK가 전체도에서 사라지지 않도록 한다.
    owners = {ident: name for name, (ident, _) in tables.items()}
    linked = {(a, b, rel.split()[0]) for a, b, rel in edges}
    for board in boards:
        owner = owners.get(board.title.split()[0]) if board.title else None
        for head, row, _ in board.rows:
            if head[:1] != ["컬럼"] or "키" not in head:
                continue
            for dst in re.findall(r"\bFK\s+([\w.]+)\.\w+", row[head.index("키")]):
                if (owner, dst, row[0]) not in linked:
                    raise ValueError(f"07 {board.title} {row[0]} FK {dst} 전체 ERD 관계 누락")
    return tables, list(edges)


def _columns(tables, edges, incoming):
    # 참조가 집중된 테이블은 가운데 둔다. 그 외에는 연결된 묶음을 한쪽에 모아 중앙 관통을 피한다.
    ranked = sorted(incoming, key=lambda name: -incoming[name])
    count = min(max(1, len(tables) // 3), max(1, sum(incoming[n] > 1 for n in ranked)))
    hubs = ranked[:count]
    hubs = hubs[1::2][::-1] + hubs[::2]
    graph = {name: set() for name in tables}
    for src, dst, _ in edges:
        graph[src].add(dst)
        graph[dst].add(src)
    seen, groups = set(hubs), []
    for name in tables:
        if name in seen:
            continue
        group, stack = [], [name]
        while stack:
            member = stack.pop()
            if member not in seen:
                seen.add(member)
                group.append(member)
                stack.extend(sorted(graph[member] - seen))
        groups.append(group)

    def rank(group):
        links = [hubs.index(other) for name in group for other in graph[name] if other in hubs]
        return sum(links) / len(links) if links else len(hubs)

    left, right = [], []
    for group in sorted(groups, key=rank):
        min(left, right, key=len).extend(group)
    return left, hubs, right


def overview(boards, domains=None):
    tables, edges = schema(boards)
    incoming = Counter(dst for _, dst, _ in edges)
    outgoing = Counter(src for src, _, _ in edges)
    columns = _columns(tables, edges, incoming)
    size = 250
    labels = {n: (wrap(n, 284), wrap("   ".join(tables[n]), 270)) for n in tables}
    heights = {n: max(16 + 18 * (len(a) + len(b)), 20 + 2 * (incoming[n] + outgoing[n]))
               for n, (a, b) in labels.items()}
    total = max(sum(heights[n] + 10 for n in col) for col in columns)
    positions = {}
    for c, names in enumerate(columns):
        gap = (total - sum(heights[n] for n in names)) / max(1, len(names))
        y = 76
        for n in names:
            positions[n] = (c, (56, (WIDTH-size)//2, WIDTH-size-56)[c], round(y + (gap + heights[n])/2))
            y += gap + heights[n]

    # 포트를 상대 테이블의 높이 순으로 분배한다. 같은 열의 연결은 열 바깥으로 휜다.
    ports = defaultdict(list)
    for i, (src, dst, _) in enumerate(edges):
        a, _, y = positions[src]
        b, _, v = positions[dst]
        side = (1 if a < b else -1) if a != b else (-1 if a == 0 or (a == 1 and i % 2) else 1)
        ports[src, side].append((v, i, 0))
        ports[dst, -side if a != b else side].append((y, i, 1))
    ends = {}
    for (name, side), links in ports.items():
        _, x, y = positions[name]
        pitch = min(14, (heights[name]-14)/len(links))
        for j, (_, i, end) in enumerate(sorted(links)):
            ends[i, end] = (x + size if side > 0 else x, y + round((j-(len(links)-1)/2)*pitch), side)

    ids = {name: i for i, name in enumerate(tables)}
    isolated = sum(not incoming[n] and not outgoing[n] for n in tables)
    parts = [f'<text x="12" y="24" font-weight="700" font-size="18" xml:space="preserve">'
             f'테이블 {len(tables)}개    FK 관계 {len(edges)}개    독립 {isolated}개</text>',
             '<text x="12" y="53">화살표는 외래 키가 참조하는 테이블을 가리킵니다.</text>',
             '<text x="1148" y="24" text-anchor="end">테이블에 마우스를 올리거나 키보드로 선택하면 연결을 강조합니다.</text>']
    for x, dash, caption in [(724, "none", "N:1"), (844, "7 4", "1:1"), (964, "2 4", "기타 관계")]:
        parts.append(f'<path d="M{x} 48h42" stroke="#486481" stroke-width="2" stroke-dasharray="{dash}"/>'
                     f'<text x="{x+54}" y="53">{caption}</text>')
    parts.append('<defs><marker id="schema-tip" viewBox="0 0 8 8" refX="8" refY="4" markerWidth="6" '
                 'markerHeight="6" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#264e61"/></marker></defs>')
    adjacent = defaultdict(set)
    for i, (src, dst, rel) in enumerate(edges):
        x, y, sign = ends[i, 0]
        u, v, _ = ends[i, 1]
        bend = sign * (min(64, 28 + abs(v-y)//8) if x == u else 74)
        if x == u and positions[src][0] == 1:
            # 가운데 열은 양옆 여백을 써서 길이가 다른 연결선의 굽힘을 분산한다.
            bend = sign * (28 + min(70, round(abs(v-y)/18)))
        line = f"M{x} {y}C{x+bend} {y} {u+(bend if x == u else -bend)} {v} {u} {v}"
        dash = {"1:1": "7 4", "N:1": "none"}.get(rel.split()[-1], "2 4")
        parts.append(f'<path class="fk r{ids[src]} r{ids[dst]}" data-source="{escape(src)}" '
                     f'data-target="{escape(dst)}" data-relation="{escape(rel)}" d="{line}" fill="none" '
                     f'stroke="#486481" stroke-dasharray="{dash}" marker-end="url(#schema-tip)">'
                     f'<title>{escape(src)} 참조 대상 {escape(dst)}, {escape(rel)}</title></path>')
        adjacent[src].add(ids[dst])
        adjacent[dst].add(ids[src])

    css = [".schema-map .fk{opacity:.68;stroke-width:1.5}", "@media screen{",
           ".schema-map:has(.entity:is(:hover,:focus)) :where(.fk,.entity){opacity:.12}",
           ".schema-map .fk:hover{opacity:1;stroke-width:3}"]
    for n, (_, x, y) in positions.items():
        t = y - heights[n]//2
        related = " ".join(f"r{i}" for i in sorted(adjacent[n] | {ids[n]}))
        name, description = labels[n]
        owner = domains.owner[n] if domains else None
        number = domains.numbers[owner.name] if owner else ""
        href = f' href="#artboard-{owner.name.removesuffix(".dc.html")}"' if owner else ""
        top = t + 8 + 18 * len(name)
        parts.append(f'<a class="entity n{ids[n]} {related}" tabindex="0"{href}>'
                     f'<title>{escape(n)} 참조 {outgoing[n]}개, 이 테이블을 참조하는 FK {incoming[n]}개</title>'
                     f'<rect data-node="{escape(n)}" x="{x}" y="{t}" width="{size}" height="{heights[n]}" '
                     f'fill="white" stroke="#d4dee5"/>'
                     f'<rect x="{x}" y="{t}" width="{size}" height="{top-t}" fill="#eaf0f4" stroke="#d4dee5"/>')
        for j, text in enumerate(name):
            parts.append(f'<text x="{x+10}" y="{t+18+j*18}" font-weight="600" fill="#274059">{escape(text)}</text>')
        for j, text in enumerate(description):
            parts.append(f'<text x="{x+10}" y="{top+18+j*18}">{escape(text)}</text>')
        if number:
            parts.append(f'<text x="{x+size-8}" y="{t+18}" text-anchor="end" fill="#435e75" font-size="12">{number}</text>')
        parts.append("</a>")
        css.append(f".schema-map:has(.n{ids[n]}:hover) .r{ids[n]},"
                   f".schema-map:not(:has(.entity:hover)):has(.n{ids[n]}:focus) .r{ids[n]}{{opacity:1;stroke-width:2.5}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" class="schema-map" data-erd-overview="07" '
            f'viewBox="0 0 {WIDTH} {total+84}" width="{WIDTH}" height="{total+84}" role="img" '
            f'aria-label="전체 테이블 관계도" font-size="14" font-family="sans-serif" fill="#20354a">'
            '<style>' + "".join(css) + '}</style>' + "".join(parts) + '</svg>')
