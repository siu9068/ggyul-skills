#!/usr/bin/env python3
"""Check a Markdown draft, confirm reviewed content, or render a confirmed Atlas."""
import argparse
import os
from pathlib import Path
import re
import tempfile

import build
from markdown_data import parse
from review import SEAL, confirm, review_text, seal, verify_sources


def validate(data, repo):
    build.errors.clear()
    build.warns.clear()
    shown, _, count = build.validate(data, str(repo), strict=True)
    for message in build.warns:
        print("WARN", message)
    if build.errors:
        raise ValueError("\n".join(build.errors))
    if data["meta"].get("lang", "ko") not in ("ko", "en"):
        raise ValueError("meta.lang must be ko or en")
    for item in data["runbook"].get("local", []):
        if item["status"] not in ("ran", "failed"):
            raise ValueError("runbook.local: omit commands without an observed result")
    for item in data.get("extra", []):
        if item["id"] in data or item["id"] == "top" or not re.fullmatch(r"[a-zA-Z][\w-]*", item["id"], re.ASCII):
            raise ValueError("invalid or reserved extra id")
    for item in data["takeaways"] + data["quiz"].get("items", []):
        if item.get("section") and not build.on(data, item["section"]) and not any(
                p["id"] == item["section"] for p in data.get("extra", [])):
            raise ValueError(f"link to skipped section {item['section']}")
    parents = {item["id"]: item.get("parent") for item in data["screens"].get("items", [])}
    for node in parents:
        seen = set()
        while node:
            if node in seen:
                raise ValueError("screens: parent cycle")
            seen.add(node)
            node = parents[node]
    from inventory import check
    check(data, repo)
    print(f"checked {count} evidenced records, {shown}")


def render(text, repo):
    marker, _, body = text.partition("\n\n")
    if not marker.startswith(SEAL):
        raise ValueError("render requires confirmed Markdown")
    data, clean, omitted = parse(body)
    source, _ = verify_sources(data, repo)
    if omitted or clean != body or marker != seal(source, body):
        raise ValueError("Markdown or source changed since confirmation")
    build.errors.clear()
    build.place(data)
    if build.errors:
        raise ValueError("\n".join(build.errors))
    from templates import render as assemble
    return assemble(data)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(text)
            f.close()
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    cmd = commands.add_parser("survey")
    cmd.add_argument("--repo", type=Path, required=True)
    cmd.add_argument("--out", type=Path, required=True)
    for action in ("check", "confirm", "render"):
        cmd = commands.add_parser(action)
        cmd.add_argument("input", type=Path)
        cmd.add_argument("--repo", type=Path, required=True)
        cmd.add_argument("--out", type=Path, required=True)
        if action == "confirm":
            cmd.add_argument("--review", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    if args.action == "survey":
        if args.out.suffix != ".md" or not repo.is_dir():
            parser.error("survey requires a repository and .md output")
        from inventory import survey
        write(args.out, survey(repo))
        return
    suffix = ".html" if args.action == "render" else ".md"
    if args.input.suffix != ".md" or args.out.suffix != suffix or (args.action == "confirm" and args.review.suffix != ".md"):
        parser.error(f"expected .md input and {suffix} output")
    if args.out.resolve() in {args.input.resolve(), getattr(args, "review", args.input).resolve()}:
        parser.error("input, review and output must be distinct")
    try:
        text = args.input.read_text(encoding="utf-8")
        if args.action == "render":
            result = render(text, repo)
        else:
            data, clean, omitted = parse(text)
            for i in omitted:
                print(f"OMIT line {i + 1}")
            source, inputs = verify_sources(data, repo)
            validate(data, repo)
            if omitted:
                # Review exclusions without publishing their contents or changing the clean seal.
                lines = text.splitlines()
                data["coverage"]["_excluded_rows"] = [lines[i] for i in omitted]
            if args.action == "check":
                result = review_text(data, inputs, args.out)
            else:
                result = confirm(data, source, inputs, args.review, clean)
        write(args.out, result)
        print(f"{args.action}: {args.out} ({len(result.encode())} bytes)")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        parser.exit(1, f"ERROR {ex}\n")


if __name__ == "__main__":
    main()
