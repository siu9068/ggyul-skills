#!/usr/bin/env python3
"""Coverage gate for artifact-build-ingest / artifact-build-verify.

usage: coverage.py <manifest.json> <spec.md>
       coverage.py verify <spec.md> <verify report.md>
exit 0 = OK, 1 = gaps (printed one per line), 2 = bad input.
verify mode also prints "PASS=a FAIL=b UNVERIFIABLE=c" on the last line.
"""
import json
import re
import sys

EXTRACT_KINDS = {"decision", "product", "flow", "screen", "design-system", "task-list"}
DROP_KINDS = {"superseded", "other"}
VERDICTS = {"PASS", "FAIL", "UNVERIFIABLE"}
R_DEF = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?(?:\[폐기\]\s*)?R(\d+)\b")
SRC = re.compile(r"\(출처:\s*([^)]*)\)")
WAVE = re.compile(r"^\s*[-*]\s*(\d+)차[^:]*:\s*(.+)$")
TID = re.compile(r"\bT\d+[A-Za-z0-9_]*")


def sections(text):
    """Yield (top-level ## title, current heading title, line)."""
    top = cur = ""
    for line in text.splitlines():
        m = re.match(r"^(#+)\s*(.*)$", line)
        if m:
            cur = m.group(2).strip()
            if len(m.group(1)) <= 2:
                top = cur
        yield top, cur, line


def table_rows(text, want):
    """Yield (header, cells) for table rows whose top-level or current section title is `want`."""
    header = None
    for top, cur, line in sections(text):
        if not line.strip().startswith("|") or want not in (top, cur):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
        elif not set("".join(cells)) <= set("-: "):
            yield header, cells


def col(header, cells, name):
    return cells[header.index(name)] if name in header and header.index(name) < len(cells) else ""


def parse_spec(text):
    defined, retired, cited, excluded, waves = set(), set(), set(), set(), {}
    for top, cur, line in sections(text):
        m = R_DEF.match(line)
        if m and top.startswith("요구사항"):
            (retired if "[폐기]" in line else defined).add(int(m.group(1)))
        for s in SRC.findall(line):
            cited.update(x.strip() for x in s.split(",") if x.strip())
        if cur == "제외 페이지":
            e = re.match(r"^\s*[-*]\s*`?([^`:\s]+)`?\s*:", line)
            if e:
                excluded.add(e.group(1))
        w = WAVE.match(line)
        if w and top.startswith("작업"):
            for t in TID.findall(w.group(2)):
                waves[t] = int(w.group(1)) if t not in waves else None
    tasks = []
    for header, cells in table_rows(text, "작업"):
        if re.fullmatch(r"T\d+[A-Za-z0-9_]*", cells[0]) and "충족 요구사항" in header:
            refs = {int(r) for r in re.findall(r"R(\d+)", col(header, cells, "충족 요구사항"))}
            tasks.append((cells[0], refs, set(TID.findall(col(header, cells, "선행")))))
    return defined, retired, cited, excluded, tasks, waves


def check(manifest, spec_text):
    gaps = []
    defined, retired, cited, excluded, tasks, waves = parse_spec(spec_text)
    ids = {p["id"]: p.get("kind") for p in manifest.get("pages", [])}
    for pid, kind in ids.items():
        if kind in EXTRACT_KINDS and pid not in cited and pid not in excluded:
            gaps.append(f"page-uncovered {pid}")
        if kind in DROP_KINDS and pid not in excluded:
            gaps.append(f"dropped-page-not-excluded {pid}")
    for pid in sorted(cited - set(ids)):
        gaps.append(f"source-unknown {pid}")
    for pid in sorted(excluded - set(ids)):
        gaps.append(f"excluded-unknown {pid}")
    used = set().union(*[r for _, r, _ in tasks]) if tasks else set()
    for r in sorted(defined - used):
        gaps.append(f"requirement-without-task R{r}")
    task_ids = set()
    for t, _, _ in tasks:
        if t in task_ids:
            gaps.append(f"duplicate-task {t}")
        task_ids.add(t)
    for t, wave in waves.items():
        if t not in task_ids:
            gaps.append(f"wave-unknown-task {t}")
        if wave is None:
            gaps.append(f"duplicate-wave-task {t}")
    for t, refs, pre in tasks:
        for r in sorted(refs - defined - retired):
            gaps.append(f"task-unknown-requirement {t} R{r}")
        if t not in waves:
            gaps.append(f"task-not-in-wave {t}")
        for p in sorted(pre):
            if p not in task_ids:
                gaps.append(f"task-unknown-predecessor {t} {p}")
            elif waves.get(t) is not None and waves.get(p) is not None and waves[p] >= waves[t]:
                gaps.append(f"wave-order {t} not after {p}")
    if not defined:
        gaps.append("no-requirements")
    if not tasks:
        gaps.append("no-task-table")
    if not waves:
        gaps.append("no-waves")
    return gaps


def platforms(name):
    if name == "풀스택":
        return ("backend", "frontend")
    return ("frontend" if name == "web" else name,)


def report_targets(text, section):
    return {(int(r), platform)
            for header, cells in table_rows(text, section)
            for r in re.findall(r"R(\d+)", col(header, cells, "충족 요구사항"))
            for platform in platforms(col(header, cells, "분류"))}


def check_report(spec_text, report_text):
    defined = parse_spec(spec_text)[0]
    expected = {(r, p) for r, p in report_targets(spec_text, "작업") if r in defined}
    gaps, verdicts, counts = [], {}, {v: 0 for v in VERDICTS}
    for header, cells in table_rows(report_text, "판정"):
        m = re.fullmatch(r"R(\d+)", cells[0])
        v = col(header, cells, "판정")
        if not m or v not in VERDICTS:
            gaps.append(f"bad-verdict-row {' | '.join(cells)}")
            continue
        r = int(m.group(1))
        platform = col(header, cells, "플랫폼")
        if platform == "web":
            platform = "frontend"
        if r not in defined:
            gaps.append(f"verdict-unknown-requirement R{r}")
        elif (r, platform) not in expected:
            gaps.append(f"unexpected-platform R{r} {platform}")
        elif (r, platform) in verdicts:
            gaps.append(f"duplicate-verdict R{r} {platform}")
        else:
            verdicts[r, platform] = v
            counts[v] += 1
    gap_targets = report_targets(report_text, "갭 태스크")
    for r, platform in sorted(gap_targets):
        if r not in defined:
            gaps.append(f"gap-unknown-requirement R{r}")
    for r in sorted(defined - {r for r, _ in verdicts}):
        gaps.append(f"requirement-without-verdict R{r}")
    for r, platform in sorted(expected - verdicts.keys()):
        gaps.append(f"missing-platform R{r} {platform}")
    for key, verdict in verdicts.items():
        if verdict == "FAIL" and key not in gap_targets:
            gaps.append(f"fail-without-gap-task R{key[0]} {key[1]}")
    return gaps, counts


def main():
    try:
        if len(sys.argv) == 4 and sys.argv[1] == "verify":
            spec = open(sys.argv[2], encoding="utf-8").read()
            report = open(sys.argv[3], encoding="utf-8").read()
            gaps, c = check_report(spec, report)
            tail = f"PASS={c['PASS']} FAIL={c['FAIL']} UNVERIFIABLE={c['UNVERIFIABLE']}"
        elif len(sys.argv) == 3:
            manifest = json.load(open(sys.argv[1], encoding="utf-8"))
            spec = open(sys.argv[2], encoding="utf-8").read()
            gaps = check(manifest, spec)
            tail = "OK" if not gaps else f"FAIL {len(gaps)}"
        else:
            print(__doc__.strip())
            return 2
    except (OSError, json.JSONDecodeError) as e:
        print(f"bad input: {e}")
        return 2
    for g in gaps:
        print(g)
    print(tail)
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
