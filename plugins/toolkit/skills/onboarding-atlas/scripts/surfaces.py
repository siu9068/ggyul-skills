"""Static inventory of literal Nest routes, Next app pages and Typer commands.

Only declarations are evidence. Never import a project or run its bootstrap.
"""
import ast
import os
from pathlib import Path
import re


IGNORE = {"node_modules", "dist", "build", "coverage", "vendor", "docs", "test", "tests", "__tests__", "fixtures"}
LITERAL = r"""(?:'[^'\\\n]*'|"[^"\\\n]*")"""
TOKENS = re.compile(LITERAL + r"|//[^\n]*|/\*.*?\*/", re.S)
METHODS = ("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS", "ALL")
ROUTE = re.compile(r"@(" + "|".join(m.title() for m in METHODS) + r")\s*\(([^)]*)\)")


def _source(path):
    # Preserve line numbers and quoted paths when dropping JS comments.
    return TOKENS.sub(lambda m: "\n" * m[0].count("\n") if m[0].startswith("/") else m[0],
                      path.read_text(encoding="utf-8", errors="replace"))


def _ref(repo, path, text, offset):
    return f"{path.relative_to(repo).as_posix()}:{1 + text.count(chr(10), 0, offset)}"


def _literal(value):
    value = value.strip()
    if not value:
        return ""
    if re.fullmatch(LITERAL, value):
        return value[1:-1].strip("/")
    return None


def _nest(repo, main, sources, endpoints, declarations):
    boot = _source(main)
    prefix, exclusions, settings = "", set(), []
    if ".setGlobalPrefix" in boot:
        config = re.search(r"\.setGlobalPrefix\s*\(([^)]*)\)", boot)
        if not config:
            return
        value, _, options = config[1].partition(",")
        prefix = _literal(value)
        if prefix is None:
            return
        settings.append(_ref(repo, main, boot, config.start()))
        if options.strip():
            excluded = re.fullmatch(r"\s*\{\s*exclude\s*:\s*\[(.*?)\]\s*,?\s*\}\s*,?\s*", options, re.S)
            if not excluded:
                return
            for item in re.split(r",(?=\s*(?:\{|['\"]))", excluded[1]):
                item = item.strip().rstrip(",")
                spec = re.fullmatch(r"\{\s*path\s*:\s*(" + LITERAL +
                                    r")\s*,\s*method\s*:\s*RequestMethod\.(\w+)\s*,?\s*\}", item)
                path, method = (_literal(spec[1]), spec[2]) if spec else (_literal(item), "ALL")
                if path is None or re.search(r"[:*{}]", path):
                    return
                exclusions.add((method, path))
    uri = re.search(r"\.enableVersioning\s*\(\s*\{\s*type\s*:\s*VersioningType.URI\s*,?\s*\}\s*\)", boot)
    if uri:
        settings.append(_ref(repo, main, boot, uri.start()))
    elif ".enableVersioning" in boot:
        return

    registered = {}
    for file in sources:
        if file.name.endswith(".module.ts"):
            text = _source(file)
            for match in re.finditer(r"\bcontrollers\s*:\s*\[([^]]*)\]", text):
                for name in match[1].split(","):
                    registered[name.strip()] = _ref(repo, file, text, match.start())

    for file in sources:
        text = _source(file)
        controllers = list(re.finditer(r"@Controller\s*\(([^)]*)\)", text))
        for i, controller in enumerate(controllers):
            end = controllers[i + 1].start() if i + 1 < len(controllers) else len(text)
            body = text[controller.end():end]
            cls = re.search(r"\bclass\s+(\w+)", body)
            if not cls or (registered and cls[1] not in registered):
                continue
            arg = controller[1].strip()
            version = ""
            if arg.startswith("{") and arg.endswith("}"):
                props = dict(re.findall(r"(\w+)\s*:\s*([^,}]+)", arg))
                if "..." in arg or not props or props.keys() - {"path", "version"}:
                    continue
                arg = props.get("path", "")
                version = _literal(props.get("version", ""))
            base = _literal(arg)
            if base is None or version is None or (version and not uri) or "@Version(" in body:
                continue
            refs = [_ref(repo, file, text, controller.start()), *settings]
            if registered:
                refs.append(registered[cls[1]])
            for route in ROUTE.finditer(body):
                method, sub = route[1].upper(), _literal(route[2])
                if sub is None:
                    continue
                path = "/".join(p for p in ("v" + version if version else "", base, sub) if p)
                if prefix and (method, path) not in exclusions and ("ALL", path) not in exclusions:
                    path = (prefix + "/" + path).rstrip("/")
                ref = _ref(repo, file, text, controller.end() + route.start())
                key = f"{method} /{path}"
                endpoints.setdefault(key, []).extend([ref, *refs])
                declarations.setdefault(key, []).append(ref)


def _typer(repo, config, screens):
    scripts = False
    for line, raw in enumerate(config.read_text(encoding="utf-8").splitlines(), 1):
        if raw.strip().startswith("["):
            scripts = raw.strip() == "[project.scripts]"
        entry = re.fullmatch(r"""\s*([\w.-]+)\s*=\s*['"]([\w.]+):(\w+)['"]\s*""", raw)
        if not scripts or not entry:
            continue
        cmd, module, root = entry.groups()
        rel = module.replace(".", "/") + ".py"
        file = next((p for p in (config.parent / rel, config.parent / "src" / rel)
                     if p.is_file() and repo.resolve() in p.resolve().parents), None)
        if not file:
            continue
        try:
            nodes = ast.parse(file.read_text(encoding="utf-8")).body
        except SyntaxError:
            continue
        apps = {n.targets[0].id for n in nodes if isinstance(n, ast.Assign)
                and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call)
                and ast.unparse(n.value.func) == "typer.Typer"}
        if root not in apps:
            continue
        groups = {root: (cmd, [f"{config.relative_to(repo)}:{line}"])}
        for n in nodes:
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call):
                call = n.value
                if ast.unparse(call.func) == root + ".add_typer" and call.args:
                    child = ast.unparse(call.args[0])
                    for kw in call.keywords:
                        if child in apps and kw.arg == "name" and isinstance(kw.value, ast.Constant):
                            groups[child] = (f"{cmd} {kw.value.value}", [*groups[root][1],
                                            f"{file.relative_to(repo)}:{call.lineno}"])
        for n in nodes:
            if not isinstance(n, ast.FunctionDef):
                continue
            for dec in n.decorator_list:
                if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
                    continue
                owner = ast.unparse(dec.func.value)
                if owner not in groups or dec.func.attr != "command":
                    continue
                prefix, refs = groups[owner]
                name = next((kw.value for kw in dec.keywords if kw.arg == "name"), None)
                name = dec.args[0] if dec.args else name
                if name is not None and not isinstance(name, ast.Constant):
                    continue
                token = name.value if name else n.name.lower().replace("_", "-")
                screens[f"{prefix} {token}"] = [f"{file.relative_to(repo)}:{dec.lineno}", *refs]


def scan(repo: Path, declarations=None) -> dict[str, dict[str, list[str]]]:
    endpoints, screens, ts = {}, {}, []
    if declarations is None:
        declarations = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in IGNORE and not d.startswith("."))
        for name in sorted(files):
            file = Path(root) / name
            if file.is_symlink():
                continue
            if name == "pyproject.toml":
                _typer(repo, file, screens)
            elif re.fullmatch(r"page\.[jt]sx?", name) and "app" in file.relative_to(repo).parts:
                parts = file.relative_to(repo).parts
                parts = parts[parts.index("app") + 1:-1]
                if any(p.startswith(("_", "@", "(.")) for p in parts):
                    continue
                text = _source(file)
                default = re.search(r"\bexport\s+default\b", text)
                if default:
                    path = "/" + "/".join(p for p in parts if not re.fullmatch(r"\(.+\)", p))
                    screens.setdefault(path, []).append(_ref(repo, file, text, default.start()))
            elif name.endswith(".ts") and not name.endswith((".spec.ts", ".test.ts", ".d.ts")):
                ts.append(file)
    for main in ts:
        if main.name == "main.ts":
            _nest(repo, main, [p for p in ts if main.parent in p.parents], endpoints, declarations)
    return {"endpoints": endpoints, "screens": screens}
