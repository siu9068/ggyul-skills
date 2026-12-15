"""Independent, read-only discovery for Atlas Markdown. Never load an application's environment."""
from functools import cache
import io
import os
from pathlib import Path
import re
import tokenize

import entities
import surfaces


CREATE = re.compile(r"(?im)^\s*create table (?:if not exists )?(\w+)\s*\((.*?)\);", re.S)
ENV = re.compile(r"""(?:\bprocess\.env\.|\b(?:os\.environ(?:\.get)?|os\.getenv|process\.env)[\[(]\s*['"])([A-Z][A-Z0-9_]+)\b""")
JOI = re.compile(r"^\s*([A-Z][A-Z0-9_]+):\s*(?:Joi\.|optional\(|optionalUri\(|positiveInt\()")


def sqlite(text, file, index, columns):
    # Only simple embedded, line-oriented DDL. No SQL is executed.
    for match in CREATE.finditer(text):
        line = text.count("\n", 0, match.start(1)) + 1
        table = match[1]
        index["tables"][table] = [f"{file}:{line}"]
        pattern = r"(?:^|,)\s*(\w+)\s+(integer|text|blob|real|numeric)\b([^,\n]*)"
        for part in re.finditer(pattern, match[2], re.I):
            i = line + match[2].count("\n", 0, part.start(1))
            key = f"{table}.{part[1]}"
            ref = f"{file}:{i}"
            index["columns"][key] = [ref]
            fk = re.search(r"references\s+(\w+)\s*\((\w+)\)", part[3], re.I)
            columns[key] = entities.Column(ref, part[2], "primary key" in part[3].lower(),
                                           f"{fk[1]}.{fk[2]}" if fk else "")


def env_lines(path, text):
    if path.suffix != ".py":
        return text.splitlines()
    lines = text.split("\n")
    if "#" not in text:
        return lines
    try:
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type == tokenize.COMMENT:
                line, col = token.start
                lines[line - 1] = lines[line - 1][:col].rstrip(" \t")
    except (tokenize.TokenError, SyntaxError):
        pass  # Keep scanning the remaining lines of incomplete Python files.
    return lines


def collect(repo, declarations=None):
    index, columns = entities.inventory(repo)
    index.update(surfaces.scan(repo, declarations))
    env = index["env"] = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in entities.SKIP)
        for name in sorted(files):
            path = Path(root) / name
            if (path.is_symlink() or path.suffix not in (".py", ".ts", ".tsx", ".js", ".mjs", ".jsx")
                    or re.search(r"\.(spec|test|d)\.ts", name)):
                continue
            file = path.relative_to(repo).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            if name.endswith(".py"):
                sqlite(text, file, index, columns)
                if not ENV.search(text) and "process.env" not in text and "Joi.object(" not in text:
                    continue
            else:
                text = entities.COMMENT.sub(lambda m: "\n" * m[0].count("\n") if m[0].startswith("/") else m[0], text)
            joi = "Joi.object(" in text
            wrappers = re.findall(r"\bconst (\w+)\s*=\s*\(key:\s*string[^)]*\)[^;{]*\{[^{}]*process\.env\[key\]", text)
            constants = dict(re.findall(r"""const (\w+)\s*=\s*['"]([A-Z][A-Z0-9_]+)['"]""", text))
            for i, row in enumerate(env_lines(path, text), 1):
                if row.lstrip().startswith("#"):
                    continue
                keys = ENV.findall(row)
                if joi and JOI.match(row):
                    keys.append(JOI.match(row)[1])
                for wrapper in wrappers:
                    keys.extend(re.findall(rf"""\b{wrapper}\(['"]([A-Z][A-Z0-9_]+)['"]""", row))
                for name in re.findall(r"process\.env\[(\w+)\]", row):
                    if name in constants:
                        keys.append(constants[name])
                for key in keys:
                    env.setdefault(key, []).append(f"{file}:{i}")
    index["stateMachines"] = {key: [c.ref] for key, c in columns.items()
                              if re.search(r"(?:\.|_)(status|state|phase|result)$", key) and (c.enum or key.endswith(".status"))}
    return index, columns


def survey(repo):
    index, columns = collect(repo)
    lines = ["# Atlas survey", "", "| kind | identity | type | pk | fk | evidence |", "|---|---|---|---|---|---|"]
    for kind, items in index.items():
        for name, refs in sorted(items.items()):
            col = columns.get(name) if kind == "columns" else None
            fields = [kind, name, col.type if col else "", "true" if col and col.pk else "",
                      col.fk if col else "", ", ".join(dict.fromkeys(refs + ([col.join] if col and col.join else [])))]
            lines.append("| " + " | ".join(v.replace("|", r"\|") for v in fields) + " |")
        print(f"{kind}: {len(items)}")
    return "\n".join(lines) + "\n"


def overlaps(evidence, refs):
    for entry in evidence:
        file, span = entry.rsplit(":", 1)
        ends = span.split("-")
        for ref in refs:
            other, line = ref.rsplit(":", 1)
            if file == other and int(ends[0]) <= int(line) <= int(ends[-1]):
                return True
    return False


def check(data, repo):
    declarations = {}
    index, columns = collect(repo, declarations)
    errors, seen, cited = [], set(), set()
    shown = {k: set() for k in ("tables", "endpoints", "screens", "columns", "env")}

    @cache
    def evidence_lines(file):
        path = repo / file
        if path.suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs"):
            return surfaces._source(path).splitlines()
        return env_lines(path, path.read_text(encoding="utf-8"))

    def cited_lines(ref):
        file, span = ref.rsplit(":", 1)
        ends = span.split("-")
        return evidence_lines(file)[int(ends[0]) - 1:int(ends[-1])]

    def record(kind, name, row, parent=None):
        key = (kind, row.get("server"), name)
        if key in seen:
            errors.append(f"{kind}: duplicate {name}")
        seen.add(key)
        shown[kind].add(name)
        evidence = row.get("evidence") or (parent or {}).get("evidence", [])
        refs = index[kind].get(name)
        if refs:
            if kind == "endpoints":
                refs = declarations[name]
            elif kind == "screens" and not name.startswith("/"):
                refs = refs[:1]
            matches = [ref for ref in refs if overlaps(evidence, [ref])]
            if not matches:
                errors.append(f"{kind}: {name} needs declaration evidence {refs[0]}")
            elif kind in ("screens", "endpoints"):
                if len(matches) != 1 or (kind, name, matches[0]) in cited:
                    errors.append(f"{kind}: ambiguous or repeated declaration for {name}")
                cited.add((kind, name, matches[0]))
        elif row.get("manual") or parent and parent.get("manual"):
            # Check literal identifiers here. Reviewers trace how the pieces compose.
            code = "\n".join(line for ref in evidence if not ref.split(":")[0].endswith(".md")
                             for line in cited_lines(ref))
            token = name
            if kind == "columns":
                token = row["name"]
            elif kind == "screens":
                token = name.split()[-1]
            elif kind == "endpoints":
                token = row["path"]
                method = row["method"]
                if method in surfaces.METHODS and not re.search(rf"\b{method}(?:Mapping)?\b", code, re.I):
                    errors.append(f"{kind}: missing method in evidence for {name}")
            parts = re.findall(r"[\w-]+", token) or [token]
            if not all(re.search(rf"(?<![\w-]){re.escape(part)}(?![\w-])", code) for part in parts):
                errors.append(f"{kind}: missing name in manually cited evidence for {name}")
        elif index[kind] and kind != "env":
            errors.append(f"{kind}: unknown declaration {name}; check spelling or cite the declaration and explain the discovery gap in manual")

    for api in data["api"].get("items", []):
        record("endpoints", api["method"] + " " + api["path"], api)
    for screen in data["screens"].get("items", []):
        if not screen.get("group"):
            record("screens", screen.get("path", screen["id"]), screen)

    for env in data["runbook"].get("env", []):
        record("env", env["name"], env)
        if env["name"] in index["env"]:
            continue
        name = re.compile(r"(?<!\w)" + re.escape(env["name"]) + r"(?!\w)")
        if not any(name.search(row) for ref in env["evidence"] for row in cited_lines(ref)):
            errors.append(f"env: missing name in evidence for {env['name']}")
    for cluster in data["data"].get("clusters", []):
        for table in cluster["tables"]:
            record("tables", table["name"], table)
            for col in table["columns"]:
                key = table["name"] + "." + col["name"]
                record("columns", key, col, table)
                actual = columns.get(key)
                if actual:
                    if actual.type and col.get("type", "").lower() != actual.type.lower():
                        errors.append(f"{key}: expected type {actual.type}")
                    if actual.pk != col.get("pk", False) or actual.fk != col.get("fk", ""):
                        errors.append(f"{key}: expected pk={actual.pk}, fk={actual.fk}")
    omissions = data["coverage"].get("omitted", [])
    shown["stateMachines"] = {s.get("entity", s["id"]) for s in data["states"].get("items", [])}
    for kind, names in shown.items():
        excluded = {r["what"] for r in omissions if r["kind"] == kind}
        if kind in ("env", "columns"):
            if excluded & names or excluded - index[kind].keys() or len(excluded) != sum(r["kind"] == kind for r in omissions):
                errors.append(f"{kind}: invalid or duplicate omission")
        if kind in ("endpoints", "screens"):
            excluded |= {k for k in index[kind] if any(x.endswith(" " + k) for x in excluded)}
        if kind == "columns":
            excluded.update(k for k in columns if k.partition(".")[0] not in shown["tables"])
        missing = set(index[kind]) - names - excluded
        if missing:
            errors.append(f"{kind}: missing from code survey {sorted(missing)[:8]}")
    for name, refs in declarations.items():
        if len(refs) > 1 and not any(row["kind"] == "endpoints" and row["what"].endswith(" " + name)
                                     for row in omissions):
            if any(("endpoints", name, ref) not in cited for ref in refs):
                errors.append(f"endpoints: missing server declaration for {name}")
    for item in data["process"].get("items", []):
        entry = item["entry"]
        kind = {"http": "endpoints", "cli": "screens"}.get(entry["kind"])
        if not kind:
            continue
        if entry["at"] not in shown[kind]:
            errors.append(f"{item['id']}: unknown {entry['kind']} entry {entry['at']}")
        else:
            refs = (declarations.get(entry["at"], []) if kind == "endpoints" else
                    index[kind].get(entry["at"], [])[:1])
            if refs and not overlaps(entry["evidence"], refs):
                errors.append(f"{item['id']}: entry evidence must cite {entry['at']}")
    for item in data["states"].get("items", []):
        column = columns.get(item.get("entity"))
        if column and column.enum and item.get("enum") and item["enum"] != column.enum:
            errors.append(f"{item['id']}: expected enum {column.enum}")
        enum = item.get("enum") or (column.enum if column else "")
        if enum:
            prefix = enum + "."
            expected = {v[len(prefix):] for v in index["enums"] if v.startswith(prefix)}
            ids = {s["id"] for s in item["states"]}
            if (item.get("enum") and ids != expected) or (expected and ids - expected - {"NULL"}):
                errors.append(f"{item['id']}: states must match {prefix} {sorted(expected)}")
        terminal = {s["id"] for s in item["states"] if s.get("terminal")}
        if terminal.intersection(t["from"] for t in item["transitions"]):
            errors.append(f"{item['id']}: transition from terminal state")
    role_ids = {row["id"] for row in data["roles"].get("roles", [])}
    role_ids.update(row["what"] for row in omissions if row["kind"] == "roles")
    for prefix in {role.split(".")[0] for role in role_ids if "." in role}:
        expected = {name for name in index["enums"] if name.startswith(prefix + ".")}
        actual = {name for name in role_ids if name.startswith(prefix + ".")}
        if expected and expected != actual:
            errors.append(f"roles: {prefix} mismatch {sorted(expected ^ actual)}")
    for row in data["quiz"].get("items", []):
        if len(set(row["choices"])) != len(row["choices"]):
            errors.append("quiz: duplicate choice")
    if errors:
        raise ValueError("\n".join(errors[:20]))
