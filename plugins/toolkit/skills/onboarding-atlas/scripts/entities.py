"""Static TypeORM inventory. Do not import application modules or load DB configuration."""
from dataclasses import dataclass, replace
import os
from pathlib import Path
import re


@dataclass
class Column:
    ref: str
    type: str = ""
    pk: bool = False
    fk: str = ""
    join: str = ""
    enum: str = ""


SKIP = {"node_modules", "dist", "build", "coverage", "vendor", "fixtures", "docs", "test", "tests", "__tests__", "docs"}
STRING = r"""'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`"""
COMMENT = re.compile(STRING + r"|//[^\n]*|/\*.*?\*/", re.S)
DECORATOR = re.compile(r"@(\w+)\s*\(")
CLASS = re.compile(r"(?:export\s+)?(?:abstract\s+)?class\s+(\w+)(?:\s+extends\s+(\w+))?")
FIELD = re.compile(r"(?:(?:public|private|protected|readonly|declare)\s+)*(\w+)[?!]?\s*:\s*(\w+)")
COLUMNS = {"Column", "PrimaryColumn", "PrimaryGeneratedColumn", "CreateDateColumn", "UpdateDateColumn",
           "DeleteDateColumn", "VersionColumn"}
PG = {"int": "integer", "timestamptz": "timestamp with time zone", "varchar": "character varying",
      "simple-array": "text", "simple-json": "text"}


def sources(repo):
    for folder, dirs, names in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP)
        for name in sorted(names):
            if name.startswith(".") or not name.endswith(".ts") or name.endswith((".d.ts", ".spec.ts", ".test.ts")):
                continue
            path = Path(folder) / name
            if path.is_symlink():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            if any(token in text for token in ("@", "enum ", "as const", "namingStrategy", "postgres")):
                yield path.relative_to(repo).as_posix(), COMMENT.sub(
                    lambda m: "\n" * m[0].count("\n") if m[0].startswith("/") else m[0], text)


def snake(name):
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()


def option(args, key):
    match = re.search(r"(?:^|[{,])\s*" + key + r"""\s*:\s*['"]([\w -]+)['"]""", args)
    return match[1] if match else ""


def decorators(text, masked):
    """Group adjacent decorators. Ignore parentheses in strings and nested arrow functions."""
    pos = 0
    while match := DECORATOR.search(masked, pos):
        items = {}
        while match:
            depth = 1
            pos = match.end()
            while depth and pos < len(masked):
                depth += (masked[pos] == "(") - (masked[pos] == ")")
                pos += 1
            items[match[1]] = (text[match.end():pos-1].strip(), match.start())
            while pos < len(masked) and masked[pos].isspace():
                pos += 1
            match = DECORATOR.match(masked, pos)
        yield items, pos


def column_type(kind, args, annotation, spreads, postgres):
    literal = re.match(r"""['"]([\w -]+)['"]""", args)
    db = option(args, "type") or (literal[1] if literal else "")
    if not db and re.search(r"\btype\s*:", args):
        return ""
    for spread in re.findall(r"\.\.\.(\w+)", args):
        if not db and len(spreads.get(spread, ())) == 1:
            db = next(iter(spreads[spread]))
    if db == "enum":
        db = option(args, "enumName")
    elif kind == "PrimaryGeneratedColumn" and db in ("", "increment", "identity"):
        db = "int"
    elif not db and postgres and "..." not in args:
        db = {"number": "integer", "boolean": "boolean", "string": "character varying",
              "Date": "timestamp without time zone"}.get(annotation, "")
    if postgres:
        db = PG.get(db, db)
    return db + "[]" if db and re.search(r"\barray\s*:\s*true", args) else db


def inventory(repo):
    tables, enums, classes, spreads = {}, {}, {}, {}
    use_snake = postgres = False
    for path, text in sources(repo):
        def ref(offset):
            return f"{path}:{text.count(chr(10), 0, offset) + 1}"

        masked = re.sub(STRING, lambda m: " " * len(m[0]), text)
        use_snake |= bool(re.search(r"namingStrategy\s*:\s*new\s+SnakeNamingStrategy\(", masked))
        postgres |= bool(re.search(r"""\btype\s*:\s*['"]postgres['"]""", text))
        for match in re.finditer(r"\b(enum|const)\s+(\w+)\s*(?:=\s*)?\{([^{}]*)\}", text):
            kind, name, body = match.groups()
            if masked[match.start()] == " ":
                continue
            if kind == "const":
                if not re.match(r"\s*as\s+const\b", text[match.end():]):
                    continue
                if option(body, "type"):
                    spreads.setdefault(name, set()).add(option(body, "type"))
            for pair in re.finditer(r"""(\w+)\s*[:=]\s*['"]([\w-]+)['"]""", body):
                if kind == "enum" or (pair[1] == pair[2] and pair[1].isupper()):
                    enums.setdefault(f"{name}.{pair[2]}", []).append(ref(match.start(3) + pair.start()))

        if "typeorm" not in text:
            continue
        declarations = {m.start(): m for m in CLASS.finditer(masked)}
        for decl in declarations.values():
            classes[decl[1]] = {"base": decl[2], "table": "", "fields": []}
        for items, pos in decorators(text, masked):
            if "Entity" in items and pos in declarations:
                name = declarations[pos][1]
                args, at = items["Entity"]
                literal = re.match(r"""['"]([\w-]+)['"]""", args)
                table = literal[1] if literal else option(args, "name")
                if not table and (not args or (args.startswith("{") and "name" not in args)):
                    table = snake(name)
                if table:
                    classes[name]["table"] = table
                    tables.setdefault(table, []).append(ref(at))
            field = FIELD.match(masked, pos)
            owner = max((i for i in declarations if i < pos), default=None)
            if field and owner is not None:
                for kind, (args, at) in items.items():
                    if kind in COLUMNS or kind in ("JoinColumn", "JoinTable"):
                        rel = next((k for k in ("OneToOne", "ManyToOne", "ManyToMany") if k in items), "")
                        target = re.search(r"=>\s*(\w+)", items[rel][0]) if rel else None
                        classes[declarations[owner][1]]["fields"].append(
                            (field[1], field[2], kind, args, ref(at), target[1] if target else ""))

    cols, props, joins = {}, {}, []
    for model in classes.values():
        table = model["table"]
        if not table:
            continue
        lineage = []
        while model and model not in lineage:
            lineage.append(model)
            model = classes.get(model["base"])
        for parent in reversed(lineage):
            for prop, annotation, kind, args, source, target in parent["fields"]:
                if kind.startswith("Join"):
                    joins.append((table, kind, args, source, target))
                    continue
                if re.search(r"\bname\s*:", args) and not option(args, "name"):
                    continue  # dynamic names are not evidence for a guessed property name
                name = option(args, "name") or (snake(prop) if use_snake else prop)
                db = column_type(kind, args, annotation, spreads, postgres)
                props[table, prop] = f"{table}.{name}"
                pk = kind.startswith("Primary") or bool(re.search(r"\bprimary\s*:\s*true", args))
                enum = re.search(r"\benum\s*:\s*(\w+)", args)
                cols[f"{table}.{name}"] = Column(source, db, pk, enum=enum[1] if enum else "")

    primary = {}
    for key, column in cols.items():
        if column.pk:
            primary.setdefault(key.partition(".")[0], []).append(key)
    for table, kind, args, source, target in joins:
        other = classes.get(target, {}).get("table")
        if not other:
            continue
        if kind == "JoinTable":
            keys = dict(re.findall(r"\b(joinColumn|inverseJoinColumn)\s*:\s*\{([^{}]+)\}", args))
            junction = option(re.sub(r"\{[^{}]+\}", "", args.strip("{}")), "name")
            if not junction or len(keys) != 2:
                continue
            tables[junction] = [source]
            links = [(table, keys["joinColumn"]), (other, keys["inverseJoinColumn"])]
            table = junction
        elif args.startswith("{"):
            links = [(other, args)]
        else:
            continue
        for dest, key in links:
            name = option(key, "name")
            fk = props.get((dest, option(key, "referencedColumnName")))
            if "referencedColumnName" not in key and len(primary.get(dest, ())) == 1:
                fk = primary[dest][0]
            if name and fk:
                full = f"{table}.{name}"
                old = cols.get(full, Column(source, cols[fk].type, kind == "JoinTable"))
                cols[full] = replace(old, fk=fk, join=source)
    return {"tables": tables, "columns": {k: [v.ref] for k, v in cols.items()}, "enums": enums}, cols


def scan(repo: Path) -> dict[str, dict[str, list[str]]]:
    return inventory(repo)[0]


def schema(repo: Path) -> dict[str, Column]:
    return inventory(repo)[1]


def column_types(repo: Path) -> dict[str, str]:
    return {k: v.type for k, v in schema(repo).items() if v.type}
