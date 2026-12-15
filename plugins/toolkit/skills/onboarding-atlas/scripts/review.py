"""Fingerprint source files and track independent review in Markdown."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from markdown_data import cells

SEAL = "> Atlas v1 "
REVIEW = "# Atlas review"
HEADER = "| section | digest | verdict | reviewer | checked |"


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def verify_sources(data, repo):
    """Bind the review to the surveyed tree and to cited files, including ignored files."""
    cited, sections = {}, {}
    commit = data["meta"].get("commit")
    if commit:
        proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True)
        if not re.fullmatch(r"[a-f0-9]{7,64}", commit) or not proc.stdout.strip().startswith(commit):
            raise ValueError("meta.commit does not match repository HEAD")

    def walk(obj, at):
        if isinstance(obj, list):
            ids = [row["id"] for row in obj if isinstance(row, dict) and "id" in row]
            if len(ids) != len(set(ids)):
                raise ValueError(f"{at}: duplicate id")
            for i, item in enumerate(obj):
                walk(item, f"{at}[{i}]")
        elif isinstance(obj, dict):
            for ref in obj.get("evidence", []):
                file, _, span = ref.partition(":")
                path = (repo / file).resolve()
                if (not re.fullmatch(r"[1-9]\d*(-[1-9]\d*)?", span) or Path(file).is_absolute()
                        or not path.is_relative_to(repo) or not path.is_file()
                        or path.name == ".env" or path.name.startswith(".env.") and
                        not path.name.endswith((".example", ".template", ".sample", ".dist"))):
                    raise ValueError(f"{at}: invalid evidence {ref!r}, need repo file:line[-line]")
                if file not in cited:
                    raw = path.read_bytes()
                    if (raw.startswith((SEAL.encode(), REVIEW.encode(), b"# Atlas survey\n", b"# Atlas survey\r\n"))
                            or b'id="atlas-data" type="application/json"' in raw):
                        raise ValueError(f"{at}: generated Atlas is not source evidence")
                    cited[file] = (hashlib.sha256(raw).hexdigest(), raw.splitlines())
                dependencies[file] = cited[file][0]
                first, last = int(span.split("-")[0]), int(span.split("-")[-1])
                if not first <= last <= len(cited[file][1]) or not any(x.strip() for x in cited[file][1][first-1:last]):
                    raise ValueError(f"{at}: invalid evidence range {ref!r}")
            for key, item in obj.items():
                walk(item, f"{at}.{key}")

    for name, value in data.items():
        dependencies = sections[name] = {}
        walk(value, name)
    sections["coverage"]["/tree"] = source_id(data, repo)
    return sections


def seal(source, clean):
    return SEAL + sha(json.dumps(source, sort_keys=True) + clean)


def source_id(d, repo):
    """Use Git's blob IDs for clean files and hash local changes, or the whole tree outside Git."""
    if not os.path.isdir(repo): raise SystemExit(f"missing repository: {repo}")
    def files(*args):
        data = subprocess.check_output(["git", "ls-files", "-z", *args], cwd=repo, stderr=subprocess.DEVNULL)
        return [os.fsdecode(x) for x in data.split(b"\0") if x]
    try:
        entries = {}
        for entry in files("--stage"):
            info, path = entry.split("\t", 1)
            entries[path] = info
        changed = files("--modified", "--others", "--exclude-standard")
        git_hash = subprocess.check_output(["git", "rev-parse", "--show-object-format"], cwd=repo, text=True).strip()
        # Static discovery also sees ignored code in source directories.
        from entities import SKIP
        known = set(entries) | set(changed)
        for root, dirs, names in os.walk(repo):
            dirs[:] = [n for n in dirs if not n.startswith(".") and n not in SKIP and n != "docs"]
            for file in names:
                if file.endswith((".d.ts", ".spec.ts", ".test.ts")):
                    continue
                if file.endswith((".py", ".ts", ".tsx", ".js", ".mjs", ".jsx")) or file == "pyproject.toml":
                    name = os.path.relpath(os.path.join(root, file), repo)
                    if name not in known:
                        changed.append(name)
    except (FileNotFoundError, subprocess.CalledProcessError):
        git_hash = None
        entries, changed = {}, []
        for root, dirs, names in os.walk(repo):
            dirs[:] = [n for n in dirs if n not in (".git", "node_modules", ".venv", "__pycache__")]
            changed.extend(os.path.relpath(os.path.join(root, n), repo) for n in names)
    def include(name):
        base = os.path.basename(name)
        if base == ".env" or base.startswith(".env."):
            return base.endswith((".example", ".template", ".sample", ".dist"))
        return not name.endswith(".md") and not name.startswith("docs/")

    entries = {name: info for name, info in entries.items() if include(name)}
    for name in set(changed) | {p for p in entries if p.endswith(".html")}:
        if not include(name):
            continue
        if name not in entries and "__pycache__" in Path(name).parts and name.endswith(".pyc"):
            continue
        path = Path(repo) / name
        entries.pop(name, None)
        if path.is_symlink():
            entries[name] = "link " + os.readlink(path)
        elif path.is_file():
            # Match the index representation so staging the same bytes keeps the review.
            # HTML is always read, even when clean. Keep its existing SHA256.
            blob = git_hash and not name.endswith(".html")
            h = hashlib.new(git_hash if blob else "sha256")
            with path.open("rb") as f:
                stat = os.fstat(f.fileno())
                if blob:
                    h.update(f"blob {stat.st_size}\0".encode())
                first = f.read(65536)
                if name.endswith(".html") and b'<script id="atlas-data" type="application/json">{' in first:
                    continue
                h.update(first)
                for chunk in iter(lambda: f.read(1048576), b""):
                    h.update(chunk)
            mode = "100755" if stat.st_mode & 0o100 else "100644"
            entries[name] = f"{mode} {h.hexdigest()} 0" if blob else h.hexdigest()
    return hashlib.sha256(json.dumps([d.get("meta", {}).get("commit"), entries], sort_keys=True).encode()).hexdigest()


def review_rows(data, source):
    # Include dependencies transitively, even when the current section text is unchanged.
    links = {"flows": {"system", "roles", "process"}, "process": {"api", "roles", "screens"},
             "screens": {"roles"}, "api": {"roles"}, "states": {"data"}}
    if any(node.get("see") for node in data["roles"].get("gate", {}).get("nodes", [])):
        links["roles"] = {"process"}
    for section, rows in (("takeaways", data["takeaways"]), ("quiz", data["quiz"].get("items", []))):
        links[section] = {row["section"] if row["section"] in data else "extra"
                          for row in rows if row.get("section")}
    for section, payload in data.items():
        if not payload:
            continue
        deps, todo = {}, [section]
        while todo:
            name = todo.pop()
            if name in deps:
                continue
            deps[name] = [source[name], data[name]]
            todo.extend(links.get(name, ()))
        yield section, sha(section + json.dumps(deps, ensure_ascii=False, sort_keys=True))


def read_review(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines[:4] != [REVIEW, "", HEADER, "|---|---|---|---|---|"]:
        raise ValueError(f"{path}: invalid review header")
    rows = {}
    for line in lines[4:]:
        name, digest, verdict, reviewer, checked = cells(line)
        if name in rows:
            raise ValueError(f"duplicate review of {name}")
        rows[name] = (digest, verdict, reviewer, checked)
    return rows


def review_text(data, source, path):
    old = read_review(path) if path.exists() else {}
    rows = [REVIEW, "", HEADER, "|---|---|---|---|---|"]
    pending = []
    for name, digest in review_rows(data, source):
        entry = old.get(name)
        fields = entry if entry and entry[0] == digest else (digest, "pending", "", "")
        if fields[1] != "pass" or not all(fields[2:]):
            pending.append(name)
        rows.append("| " + " | ".join(s.replace("|", r"\|") for s in (name, *fields)) + " |")
    print("REVIEW", ", ".join(pending) or "none")
    return "\n".join(rows) + "\n"


def confirm(data, source, review, clean):
    rows = read_review(review)
    current = dict(review_rows(data, source))
    if rows.keys() != current.keys():
        raise ValueError("review sections changed")
    for name, digest in current.items():
        old, verdict, by, checked = rows[name]
        if old != digest or verdict != "pass" or not by or not checked:
            raise ValueError(f"{name}: review missing, blocked or stale")
    return seal(source, clean) + "\n\n" + clean
