"""The Atlas Markdown subset. No embedded code, layout, HTML or object literals."""
import re

# A trailing ? denotes an optional scalar. Child records are declared separately.
FIELDS = {
    "meta": "project oneLiner lang? repo? commit? generatedAt? stack?",
    "takeaways": "title body section?",
    "coverage": "how",
    "coverage.found": "tables endpoints screens roles stateMachines mechanisms",
    "coverage.omitted": "kind what why",
    "purpose": "problem",
    "purpose.users": "name goal",
    "purpose.story": "who does result?",
    "system": "lanes",
    "system.nodes": "id lane label desc tech? key?",
    "system.edges": "from to label?",
    "process.items": "id title example? group? parent? via? uses? points?",
    "process.items.entry": "kind at",
    "process.items.exits": "result where",
    "flows.items": "id title example",
    "flows.items.steps": "from to label detail reply? payload?",
    "screens": "unit? frame?",
    "screens.items": "id label path? server? parent? desc? blocks? roles? public? group? key? manual?",
    "roles.gate": "title? points?",
    "roles.roles": "id label desc",
    "roles.actions": "label group? note?",
    "data.clusters": "id label desc",
    "data.clusters.tables": "name label desc key? manual?",
    "data.clusters.tables.columns": "name desc type? pk? fk? key? manual?",
    "data.relations": "from to kind label?",
    "states.items": "id title entity? initial group? enum?",
    "states.items.states": "id label desc terminal?",
    "states.items.transitions": "from to trigger actor? note?",
    "api": "headers? unit?",
    "api.items": "method path desc roles? group? server? access? manual?",
    "pitfalls.items": "title what checked impact? key?",
    "codemap.tree": "path role key?",
    "codemap.tasks": "want how open",
    "runbook.local": "cmd desc status note",
    "runbook.deploy": "stage desc",
    "runbook.env": "name desc required?",
    "glossary.items": "term meaning aka? where?",
    "quiz.items": "q choices answer why section?",
    "unknowns": "q why? ask?",
    "extra": "id title headers? key? lead?",
    "extra.rows": "cells",
    "extra.classes": "name fields? methods?",
    "extra.relations": "from to label",
}
CHILDREN = {
    "coverage": "found omitted?", "purpose": "users? story?", "system": "nodes edges?",
    "process.items": "entry exits nodes edges", "flows.items": "steps",
    "roles": "roles actions gate?", "roles.gate": "nodes edges", "roles.actions": "allow",
    "data": "clusters relations?", "data.clusters": "tables", "data.clusters.tables": "columns sample?",
    "states.items": "states transitions", "codemap": "tree tasks?",
    "runbook": "local? deploy? env?", "extra": "rows? classes? relations?",
}
for section in "process flows screens states api pitfalls glossary quiz".split():
    CHILDREN[section] = "items"
for chart in ("process.items", "roles.gate"):
    FIELDS[chart + ".nodes"] = "id label kind? tone? actor? desc? see?"
    FIELDS[chart + ".edges"] = "from to label?"
SECTIONS = {s for s in CHILDREN if "." not in s and s not in ("coverage", "extra")}
for section in SECTIONS:
    FIELDS[section] = FIELDS.get(section, "") + " title? lead? key? points?"
MAPS = {"data.clusters.tables.sample", "roles.actions.allow"}
OBJECTS = SECTIONS | MAPS | {"meta", "coverage", "coverage.found", "roles.gate", "process.items.entry"}
LISTS = set("evidence stack points lanes via uses blocks roles open headers choices cells fields methods".split())
INHERIT = {"data.clusters.tables.columns", "states.items.states", "extra.rows", "extra.classes",
           "extra.relations", "process.items.nodes", "process.items.edges", "roles.gate.nodes", "roles.gate.edges"}


def cells(line):
    if not line.startswith("|") or not line.endswith("|"):
        raise ValueError("table rows must start and end with |")
    return [s.strip().replace(r"\|", "|") for s in re.split(r"(?<!\\)\|", line[1:-1])]


def convert(path, key, value):
    if re.search(r"</?[a-zA-Z][^>]*>|<!--", value):
        raise ValueError(f"{path}.{key}: HTML is not allowed")
    if key == "id" and value in ("__proto__", "prototype", "constructor"):
        raise ValueError(f"{path}: reserved id")
    if path in MAPS:
        if path.endswith(".allow") and value in ("true", "false"):
            return value == "true"
        return value
    if key == "manual" and value.lower() in ("true", "false"):
        raise ValueError(f"{path}.manual: explain the reason the declaration was missed")
    if path == "coverage.found" or key in LISTS:
        parts = [s.strip().replace(r"\,", ",") for s in re.split(r"(?<!\\),", value)] if value else []
        if any(not s for s in parts):
            raise ValueError(f"{path}.{key}: empty list item")
        return parts
    if key == "answer":
        return int(value)
    if key in {"terminal", "public", "pk", "reply"} or (key == "key" and "." in path) or (
            path == "screens.items" and key == "group") or (key == "required" and value in ("true", "false")):
        if value not in ("true", "false"):
            raise ValueError(f"{path}.{key}: expected true or false")
        return value == "true"
    return value


def record(path, values):
    if "skip" in values and path in SECTIONS:
        if set(values) != {"skip"}:
            raise ValueError("skip must be the only field")
        return {"skip": convert(path, "skip", values["skip"])}
    if path not in MAPS:
        spec = FIELDS[path].split()
        if not path.startswith("coverage"):
            spec.append("evidence?" if path in INHERIT else "evidence")
        unknown = values.keys() - {k.rstrip("?") for k in spec}
        if unknown:
            raise ValueError(f"{path}: unknown fields {sorted(unknown)}")
        for key in spec:
            if not key.endswith("?") and (key not in values or not values[key] and path != "coverage.found"):
                raise ValueError(f"{path}: missing {key}")
    return {k: convert(path, k, v) for k, v in values.items() if v or path == "coverage.found" or k == "via"}


def parse(text):
    """Return data, cleaned Markdown and omitted source lines. Never ignore unparsed input."""
    lines = text.splitlines()
    omitted = {}
    root, stack = {}, []
    headings = []
    for i, line in enumerate(lines):
        match = re.fullmatch(r"(#{1,6}) ([A-Za-z]+)", line.strip())
        if match:
            headings.append((i, len(match[1]), match[2]))
        elif not headings and line.strip():
            raise ValueError(f"line {i + 1}: expected a section heading")
    for j, (start, depth, name) in enumerate(headings):
        try:
            stack = stack[:depth - 1]
            if len(stack) != depth - 1:
                raise ValueError("skipped heading level")
            parent_path, parent = stack[-1] if stack else ("", root)
            path = f"{parent_path}.{name}" if parent_path else name
            if path not in FIELDS and path not in MAPS:
                raise ValueError(f"unknown section {path}")
            if parent is None or "skip" in parent:
                raise ValueError("cannot nest under a table or skipped section")
            end = headings[j + 1][0] if j + 1 < len(headings) else len(lines)
            body = [(i, lines[i].strip()) for i in range(start + 1, end) if lines[i].strip()]
            if body and body[0][1].startswith("|"):
                if path in OBJECTS or len(body) < 3:
                    raise ValueError("expected a record list with header, separator and rows")
                keys = cells(body[0][1])
                sep = cells(body[1][1])
                if len(set(keys)) != len(keys) or len(keys) != len(sep) or not all(re.fullmatch(":?-+:?", x) for x in sep):
                    raise ValueError("duplicate header or invalid separator")
                rows = parent.setdefault(name, [])
                for i, line in body[2:]:
                    parts = cells(line)
                    if len(parts) != len(keys):
                        raise ValueError(f"line {i + 1}: row width differs from header")
                    values = dict(zip(keys, parts))
                    reason = values.pop("omit", "")
                    if reason:
                        omitted[i] = reason
                        continue
                    rows.append(record(path, values))
                if not rows:
                    raise ValueError("all rows omitted, remove the table or skip the section")
                obj = None
            else:
                values = {}
                for i, line in body:
                    m = re.fullmatch(r"- ([\w.-]+):\s*(.*)", line)
                    if not m or m[1] in values:
                        raise ValueError(f"line {i + 1}: expected a unique '- field: value'")
                    values[m[1]] = m[2]
                obj = record(path, values)
                if path in OBJECTS:
                    if name in parent:
                        raise ValueError(f"duplicate heading {path}")
                    parent[name] = obj
                else:
                    parent.setdefault(name, []).append(obj)
            stack.append((path, obj))
        except ValueError as ex:
            raise ValueError(f"line {start + 1} ({name}): {ex}") from ex

    def required(path, data):
        if "skip" in data:
            return
        for child in CHILDREN.get(path, "").split():
            key = child.rstrip("?")
            if not child.endswith("?") and not data.get(key):
                raise ValueError(f"{path}: missing {key}")
            subpath = path + "." + key
            if subpath in CHILDREN and key in data:
                for item in data[key] if isinstance(data[key], list) else [data[key]]:
                    required(subpath, item)

    for key in set(CHILDREN) & root.keys():
        for item in root[key] if key == "extra" else [root[key]]:
            required(key, item)
    for panel in root.get("extra", []):
        validate_extra(panel)
    root.setdefault("unknowns", [])
    clean = "\n".join(line for i, line in enumerate(lines) if i not in omitted).strip() + "\n"
    return root, clean, omitted


def validate_extra(panel):
    """An extra section is a rectangular table or a class diagram, never markup."""
    def text(value):
        return isinstance(value, str) and bool(value.strip())

    def strings(values):
        return isinstance(values, list) and all(text(v) for v in values)

    if not isinstance(panel, dict) or not text(panel.get("id")) or not text(panel.get("title")):
        raise ValueError("extra needs id and title")
    if "html" in panel or "svg" in panel:
        raise ValueError("extra must use table rows or classes, not raw markup")
    if "classes" not in panel:
        headers, rows = panel.get("headers"), panel.get("rows")
        if not headers or not strings(headers) or not rows or not isinstance(rows, list) or "relations" in panel:
            raise ValueError("extra table needs headers and rows")
        for row in rows:
            if not isinstance(row, dict) or not strings(row.get("cells")) or len(row["cells"]) != len(headers):
                raise ValueError("extra table needs one text cell per header")
        return

    classes, relations = panel["classes"], panel.get("relations", [])
    if not classes or not isinstance(classes, list) or not isinstance(relations, list) or "rows" in panel or "headers" in panel:
        raise ValueError("extra class diagram needs classes and optional relations only")
    names, edges = set(), set()
    for item in classes:
        if not isinstance(item, dict) or not text(item.get("name")) or item["name"] in names:
            raise ValueError("extra class needs a unique name")
        if not strings(item.get("fields", [])) or not strings(item.get("methods", [])):
            raise ValueError("extra class fields and methods must be lists of text")
        names.add(item["name"])
    for rel in relations:
        if not isinstance(rel, dict) or not all(text(rel.get(k)) for k in ("from", "to", "label")):
            raise ValueError("extra class relation needs from, to and label")
        edge = rel["from"], rel["to"]
        if edge in edges or edge[0] == edge[1] or not names.issuperset(edge):
            raise ValueError(f"invalid or duplicate extra class relation {edge!r}")
        edges.add(edge)
