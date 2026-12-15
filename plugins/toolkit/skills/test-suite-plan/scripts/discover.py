"""Read manifest and test path hints only. Never run project code or print script bodies."""
import argparse, json, os, re, sys
from pathlib import Path

sys.dont_write_bytecode = True
from suite import LEVELS, select

# Language, manifests, source suffixes, framework hints, runner hints.
STACKS = [
    ("javascript", "package.json", ".js .ts .jsx .tsx .mjs .cjs .mts .cts", "next @nestjs/core react vue express fastify svelte", "vitest jest mocha playwright cypress node:test"),
    ("python", "pyproject.toml setup.py setup.cfg requirements.txt pytest.ini Pipfile", ".py", "fastapi django flask starlette", "pytest unittest nose"),
    ("rust", "Cargo.toml", ".rs", "axum actix-web rocket", "cargo test"),
    ("go", "go.mod", ".go", "gin-gonic/gin gofiber/fiber labstack/echo", "go test"),
    ("java", "pom.xml build.gradle build.gradle.kts", ".java .kt .groovy", "com.android spring-boot ktor", "junit testng kotest"),
    ("swift", "Package.swift", ".swift", "vapor", "swift test"),
]
IGNORE = {"node_modules", "vendor", "build", "target", "dist", "coverage", "Pods", "__pycache__", "venv"}
LOCKS = {"pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn", "bun.lock": "bun", "bun.lockb": "bun", "package-lock.json": "npm"}


def category(name):
    # Require a single explicit test type, never infer unit from an unqualified test.
    tokens = re.sub(r"([A-Z])([A-Z][a-z])", r"\1-\2", name)
    tokens = re.sub(r"([a-z])([A-Z])", r"\1-\2", tokens).lower()
    words = set(re.findall("[a-z0-9]+", tokens))
    if not words.intersection({"test", "tests", "spec", "specs", "e2e"}): return None
    if words & {"load", "stress"}: words.add("load-stress")
    if "a11y" in words: words.add("accessibility")
    kinds = words.intersection(LEVELS)
    return kinds.pop() if len(kinds) == 1 else None


def node_scripts(raw, manager, levels):
    try: package = json.loads(raw)
    except json.JSONDecodeError: return [], {}
    scripts = package.get("scripts") if isinstance(package, dict) else None
    if not isinstance(scripts, dict): return [], {}
    names = sorted(k for k in scripts if re.search(r"(^|[:.-])(tests?|e2e)([:.-]|$)", k))
    commands = {}
    for name in names:
        level = category(name)
        if level in levels and re.fullmatch(r"[\w][\w:.-]*", name):
            commands.setdefault(level, []).append(f"{manager} run {name}")
    return names, commands


def discover(root, target, levels):
    root = Path(root).resolve()
    target = (root / target).resolve()
    if not target.is_dir() or root not in (target, *target.parents):
        raise ValueError("--target must be a directory inside --root")
    levels, _ = select(levels)
    rows, owners, managers = [], {}, {}
    for current, dirs, files in os.walk(root):
        folder = Path(current)
        dirs[:] = sorted(d for d in dirs if d not in IGNORE and not d.startswith(".")
                         and (folder / d).relative_to(root).as_posix() not in {"docs/test", "docs/tests"}
                         and (folder / d in target.parents or target == folder / d or target in (folder / d).parents))
        files = sorted(f for f in files if not (folder / f).is_symlink() and (folder / f).is_file())
        managers[folder] = next((LOCKS[f] for f in files if f in LOCKS), managers.get(folder.parent, "npm"))
        for language, manifests, extensions, frameworks, runners in STACKS:
            found = [f for f in manifests.split() if f in files]
            if found:
                raw = "\n".join((folder / f).read_text(errors="replace") for f in found)
                scripts, commands = [], {}
                if language == "javascript":
                    if "tsconfig.json" in files or '"typescript"' in raw: language = "typescript"
                    scripts, commands = node_scripts(raw, managers[folder], levels)
                if language == "java" and ("kotlin" in raw or "build.gradle.kts" in files): language = "kotlin"
                hints = raw.lower()
                framework = next((f for f in frameworks.split() if re.search(r"(?<!\w)" + re.escape(f) + r"(?!\w)", hints)), "")
                tools = [runners] if runners in ("cargo test", "go test", "swift test") else [
                    r for r in runners.split() if r in hints or (r == "node:test" and "node --test" in hints)]
                row = dict(path=folder.relative_to(root).as_posix(), language=language, framework=framework,
                           runners=tools, scripts=scripts, commands=commands, tests={l: [] for l in levels})
                owners[folder, extensions] = row
                if folder not in target.parents: rows.append(row)
            elif (folder.parent, extensions) in owners:
                owners[folder, extensions] = owners[folder.parent, extensions]
            else:
                continue
            if folder in target.parents: continue
            row = owners[folder, extensions]
            for f in files:
                if not f.endswith(tuple(extensions.split())): continue
                if row["language"] == "javascript" and f.endswith((".ts", ".tsx", ".cts", ".mts")):
                    row["language"] = "typescript"
                if row["language"] == "java" and f.endswith(".kt"):
                    row["language"] = "kotlin"
                if row not in rows:
                    row["commands"] = {}
                    rows.append(row)
                file = folder / f
                level = category(file.relative_to(root / row["path"]).as_posix())
                if level in levels and len(row["tests"][level]) < 10:
                    row["tests"][level].append(file.relative_to(root).as_posix())
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--target", default=".")
    parser.add_argument("--levels", nargs="+", required=True)
    args = parser.parse_args()
    try: print(json.dumps(discover(args.root, args.target, args.levels), ensure_ascii=False, indent=2))
    except (ValueError, OSError) as e: parser.error(str(e))
