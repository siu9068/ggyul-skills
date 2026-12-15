"""Run one reviewed argv from the project root. Store fresh runner output and replace its run row."""
import argparse, json, re, shlex, subprocess, sys
from datetime import datetime
from pathlib import Path

from measurements import validate_profile
from suite import live, select


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--stack", required=True)
    parser.add_argument("--level", required=True)
    parser.add_argument("--slot", type=int, default=1)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    path = Path(args.plan).resolve()
    d = json.loads(path.read_text(encoding="utf-8"))
    levels, directory = select(d["levels"])
    folder = Path.cwd() / directory
    if (d.get("version") != 2 or path.name not in ("plan.json", "run.json")
            or folder not in (path.parent, path.parent.parent) or levels != d["levels"]):
        parser.error("use the selected version 2 plan or run directory")
    if args.level not in levels or args.level in d.get("deferred", {}):
        parser.error("level outside the active selection")
    if not re.fullmatch(r"[\w.-]+", args.stack) or args.stack not in {s["id"] for s in d["project"]["stacks"]}:
        parser.error("unknown or unsafe stack id")
    if args.slot < 1 or args.command[:1] != ["--"] or len(args.command) < 2:
        parser.error("supply -- followed by the reviewed runner command")
    if path.name == "plan.json" and not any(live(c) and c["stack"] == args.stack and c["level"] == args.level for c in d["cases"]):
        parser.error("no live case for this stack and level")
    if args.level == "load-stress" and "capacity" in d:
        if not isinstance(d["capacity"], dict) or not d["capacity"]:
            parser.error("capacity requires a profile per capacity case")
        for profile in d["capacity"].values():
            try: validate_profile(profile)
            except ValueError as e: parser.error(str(e))
        if any(r["stack"] == args.stack and r["level"] == args.level
               and (r.get("slot", 1) == args.slot or r.get("command") == shlex.join(args.command[1:]))
               for r in d.get("runs", [])):
            parser.error("capacity run already captured, do not retry")
    runs = path.parent / "runs"
    runs.mkdir(exist_ok=True)
    if runs.is_symlink(): parser.error("runs must be a local directory")
    stem = f"{args.stack}-{args.level}" + (f"-{args.slot}" if args.slot > 1 else "")
    log, console = (runs / (stem + ext) for ext in (".xml", ".log"))
    for file in (log, console):
        if file.is_symlink(): parser.error("output cannot be a symlink")
        file.unlink(missing_ok=True)
    argv = args.command[1:]
    with console.open("xb") as output:
        result = subprocess.run(argv, stdout=output, stderr=subprocess.STDOUT)
    row = dict(stack=args.stack, level=args.level, slot=args.slot, command=shlex.join(argv),
               at=datetime.now().astimezone().isoformat(timespec="seconds"), exit=result.returncode,
               log=(log if log.is_file() else console).relative_to(Path.cwd()).as_posix(),
               console=console.relative_to(Path.cwd()).as_posix())
    d["runs"] = [r for r in d.get("runs", []) if (r["stack"], r["level"], r.get("slot", 1))
                 != (args.stack, args.level, args.slot)] + [row]
    path.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{stem}: exit {result.returncode}, {row['log']}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
