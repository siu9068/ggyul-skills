"""등록 보드 인덱스를 출력한다. --doc K를 주면 K의 확정 가능한 참조만 연결한다."""
import argparse
import html
import json
import re
from collections import Counter
from pathlib import Path

import docs_state as ds
from build_html import slug


class References(ds.Scan):
    """HTML을 다시 직렬화하지 않고 단순한 참조 span의 원문 위치만 수집한다."""
    BLOCKED = ds.Scan.SKIP | {"svg", "pre", "template", "textarea"}

    def __init__(self, raw):
        super().__init__()
        self.raw = raw
        self.lines = [0] + [m.end() for m in re.finditer("\n", raw)]
        self.refs, self.visible, self.pending = [], [], 0
        self.feed(raw)
        self.close()

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        a = dict(attrs)
        if tag in self.BLOCKED or any(node.tag in self.BLOCKED for node in self.stack):
            return
        if a.get("id") and tag != "marker":
            self.visible.append(a["id"])
        if tag != "span" or "data-unowned" not in a:
            return
        self.pending += 1
        if (len(a) != len(attrs) or a.keys() - {"data-unowned", "data-ref"}
                or any(node.tag == "a" for node in self.stack)):
            return
        line, col = self.getpos()
        start = self.lines[line - 1] + col
        label = re.compile(r"([^<]+)</span>", re.I).match(self.raw, start + len(self.get_starttag_text()))
        if not label:
            return
        text = html.unescape(label[1]).strip()
        ref = a.get("data-ref", text)
        owner = a["data-unowned"]
        if not text or not ref or not owner or (ref == "page" and "data-ref" not in a):
            return
        if text != ref and ds.id_owner(text):
            if ref != "page" or ds.id_owner(text) != "00" or not text.endswith("-" + owner):
                return
        self.refs.append((start, label.end(), owner, ref, label[1]))


def run(out, doc=None, preview=False):
    state = ds.live(out) if doc else ds.load(out)
    if doc and doc in ds.blocked_docs(state):
        raise ds.Fail(f"{doc} 이번 실행에서 검토 중단")
    project = Path(ds.project_dir(out))
    index, targets, selected = {}, {}, {}
    ids, slugs, pages = Counter(), Counter(), Counter()
    for key, entry in state["docs"].items():
        if not entry.get("boards"):
            continue
        page = entry["page"]
        pages[page] += 1
        boards = []
        index[key] = {"page": page, "boards": boards}
        for board in entry["boards"]:
            name = board["file"]
            path = project / name
            if (not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*\.dc\.html", name)
                    or project.is_symlink() or path.is_symlink() or not path.is_file()):
                raise ds.Fail(f"보드 경로 오류: {name}")
            scan = References(path.read_bytes().decode())
            boards.append({"file": name, "title": board["title"], "ids": scan.visible})
            ids.update(scan.ids)
            slugs[slug(name)] += 1
            for ident in scan.visible:
                if ds.id_owner(ident) == key:
                    targets[key, ident] = slug(name)
            if key == doc:
                selected[path] = scan
    if not doc:
        return index
    if not selected or any(slugs[slug(p.name)] != 1 for p in selected):
        raise ds.Fail(f"{doc} 보드가 없거나 중복됨")

    bodies = state.get("run", {}).get("bodies", {})
    boards = state["docs"][doc]["boards"]
    if doc in bodies and ds.body_digest(project, boards) != bodies[doc]:
        raise ds.Fail(f"{doc} 등록 후 본문 변경, 작성 결과를 먼저 기록한다")
    changed, unresolved = {}, {}
    for path, scan in selected.items():
        raw = scan.raw
        for start, end, owner, ref, label in reversed(scan.refs):
            if owner == doc or owner not in index:
                continue
            page = index[owner]["page"]
            target = targets.get((owner, ref))
            if ref == "page" and pages[page] == 1 and re.fullmatch(r"[A-Za-z0-9_-]+", page):
                href = f"#page-{page}"
            elif target and ids[ref] == 1 and slugs[target] == 1:
                href = f"#artboard-{target}"
            else:
                continue
            raw = raw[:start] + f'<a href="{href}">{label}</a>' + raw[end:]
            scan.pending -= 1
        if scan.pending:
            unresolved[path.name] = scan.pending
        if raw != scan.raw:
            if not preview:
                path.write_bytes(raw.encode())
            changed[path.name] = raw
    if preview:
        return changed
    if changed and doc in bodies:
        bodies[doc] = ds.body_digest(project, boards)
        ds.save(out, state)
    return {"doc": doc, "changed": list(changed), "unresolved": unresolved}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--doc", choices=ds.KEYS + [ds.NEEDS])
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.out, args.doc), ensure_ascii=False))
    except (ds.Fail, OSError) as error:
        parser.error(str(error))
