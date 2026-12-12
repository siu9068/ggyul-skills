#!/usr/bin/env python3
"""Resolve merge conflicts in which both sides only ADDED lines.

Run after `git -c merge.conflictStyle=diff3 merge ...` stops on conflicts. For each file given,
every conflict hunk must have an empty base section (`||||||| ...` to `=======`): that means
neither side changed an existing line, both just inserted new lines at the same spot. Such a
hunk is replaced by ours followed by theirs. If any hunk in any file has a non-empty base, no
file is written and the exit code is 1, so the caller can `git merge --abort` and ask a human.

Usage:  resolve_add_only.py <file>...      exit 0 = all resolved, 1 = a hunk changed existing lines
        resolve_add_only.py --self-test
"""
import sys


def resolve(text):
    """Return the resolved text, or None if a hunk is not add-only."""
    out, lines, i = [], text.splitlines(keepends=True), 0
    found = False
    while i < len(lines):
        if not lines[i].startswith("<<<<<<< "):
            out.append(lines[i]); i += 1; continue
        found = True
        i += 1
        while i < len(lines) and not lines[i].startswith("||||||| "):
            if lines[i].startswith(("<<<<<<< ", "=======", ">>>>>>> ")):
                return None
            out.append(lines[i])
            i += 1
        # The separator must immediately follow the base marker, even a blank line is data.
        if i + 1 >= len(lines) or lines[i + 1].rstrip("\r\n") != "=======":
            return None
        i += 2
        while i < len(lines) and not lines[i].startswith(">>>>>>> "):
            if lines[i].startswith(("<<<<<<< ", "||||||| ", "=======")):
                return None
            out.append(lines[i])
            i += 1
        if i == len(lines):
            return None
        i += 1
    return "".join(out) if found else None


def self_test():
    add_only = ("a\n<<<<<<< HEAD\nx\n||||||| base\n=======\ny\n>>>>>>> feature/B\nz\n")
    assert resolve(add_only) == "a\nx\ny\nz\n"
    changed = ("<<<<<<< HEAD\nx2\n||||||| base\nx\n=======\nx3\n>>>>>>> feature/B\n")
    assert resolve(changed) is None
    no_base = ("<<<<<<< HEAD\nx\n=======\ny\n>>>>>>> feature/B\n")
    assert resolve(no_base) is None
    assert resolve("plain\n") is None  # modify/delete conflicts have no diff3 hunk
    assert resolve(add_only.replace("base\n", "base\n  \n")) is None
    assert resolve(add_only.replace("=======\n", "=======\n=======\n")) is None
    assert resolve(add_only + changed) is None
    print("self-test ok")


def main(argv):
    if argv == ["--self-test"]:
        self_test(); return 0
    if not argv:
        print(__doc__); return 2
    resolved = {}
    for path in argv:
        with open(path, encoding="utf-8", newline="") as source:
            r = resolve(source.read())
        if r is None:
            print(f"NOT ADD-ONLY: {path}")
            return 1
        resolved[path] = r
    for path, r in resolved.items():
        with open(path, "w", encoding="utf-8", newline="") as target:
            target.write(r)
        print(f"resolved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
