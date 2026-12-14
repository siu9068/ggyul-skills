"""16의 영역별 흐름과 실제 메뉴 정의를 하나의 탐색 트리로 합친다."""
from collections import defaultdict
from html import escape
import re


def render(boards):
    children, parents, menus, ids = defaultdict(list), {}, {}, set()
    for board in boards:
        for kind, table in board.parts:
            if kind != "table":
                continue
            if table.kind == "flow":
                for source, target, _ in table.data:
                    if not source or not target or parents.get(target, source) != source:
                        raise ValueError(f"16 상위 메뉴 누락 또는 충돌 {target}")
                    if target not in parents:
                        children[source].append(target)
                        parents[target] = source
            elif table.head[:2] == ["메뉴 ID", "메뉴"]:
                for ident, name, parent, screen, roles in table.data:
                    if "삭제됨" in (name, parent, screen, roles):
                        continue
                    if not re.fullmatch(r"NAV-\d{3}", ident) or not all((name, parent, screen)):
                        raise ValueError(f"16 메뉴 정의 누락 또는 ID 오류 {ident}")
                    if name in menus or ident in ids:
                        raise ValueError(f"16 메뉴 이름 또는 ID 중복 {ident} {name}")
                    ids.add(ident)
                    menus[name] = (ident, parent, screen, roles, board.name.removesuffix(".dc.html"))

    for name, (ident, parent, *_) in menus.items():
        if parents.get(name) != parent:
            raise ValueError(f"16 메뉴 흐름과 상위 불일치 {ident} {name}")
    missing = parents.keys() - children.keys() - menus.keys()
    if missing:
        raise ValueError("16 메뉴 정의 누락 " + ", ".join(sorted(missing)))
    roots = children.keys() - parents.keys()
    if len(roots) != 1:
        raise ValueError("16 공통 시작점 하나 필요. 순환이나 끊긴 메뉴를 확인한다")
    root = roots.pop()
    reached = set()

    def branch(name):
        reached.add(name)
        label = escape(name)
        if name in menus:
            ident, _, screen, roles, target = menus[name]
            label = (f'<a href="#artboard-{escape(target)}" title="{escape(roles)}">'
                     f'<strong>{label}</strong><small>{ident}</small><code>{escape(screen)}</code></a>')
        else:
            label = f'<b>{label}</b>'
        if name in children:
            label += "<ul>" + "".join(branch(child) for child in children[name]) + "</ul>"
        return "<li>" + label + "</li>"

    # 같은 상위가 여러 보드에 나오면 최초 등장 순서대로 한 번만 배치한다.
    groups = children[root]
    rows = "".join('<ul class="ia-branches">' + "".join(branch(name) for name in groups[i:i+4]) + "</ul>"
                   for i in range(0, len(groups), 4))
    if reached != parents.keys():
        raise ValueError("16 메뉴 순환 " + ", ".join(sorted(parents.keys() - reached)))
    return (f'<nav class="ia-tree" aria-label="전체 메뉴 트리"><div class="ia-root">'
            f'<strong>{escape(root)}</strong><span>메뉴 노드 {len(menus)}개</span></div>{rows}</nav>')
