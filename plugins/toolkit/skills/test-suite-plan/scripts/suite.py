#!/usr/bin/env python3
"""Gate for the test-suite skills. Pass --plan <dir>/plan.json for the selected levels.
plan.md, report.md and stamp.json live beside the plan. Log paths are relative to the project root.

  suite.py select 01,02 smoke     print selected levels and artifact directory without changing files
  suite.py check --stage plan      every surveyed item is covered, before any test code exists
  suite.py check --stage code      every planned case points at a test that exists, asserts, and was seen failing
  suite.py check --stage results   every written case has a result that came from a run
  suite.py ingest <files...>       read results from JUnit XML or `cargo test` output into plan.json
  suite.py report                  write report.md and report.html from plan.json or run.json
  suite.py stamp                   remember every file's content after a finished run, in stamp.json
  suite.py changed                 list what changed since the stamp, and drop the red proof of the cases it touches

Options: --plan <path> (default docs/tests/plan.json), --root <dir> (default the current directory).
Exit 0 when clean, 1 with one line per problem. Schema: references/schema.md. Self-test: evals/test_suite.py.
"""
import argparse, hashlib, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path
from html import escape
from string import Template

from measurements import measurement_rows, validate_profile

KINDS = ["endpoint", "screen", "command", "job", "event", "module", "rule", "state", "role", "flow", "external",
         "data", "config"]
GROUPS = {
    "A": ["unit"],
    "B": ["api", "integration", "e2e", "regression", "acceptance"],
    "C": ["security", "accessibility", "compatibility", "performance", "load-stress"],
    "D": ["smoke", "recovery"],
}
LEVELS = [level for group in GROUPS.values() for level in group]
LEGACY = ["unit", "integration", "e2e", "scenario"]
INTENTS = {"happy", "failure", "edge", "permission"}
REAL = {"integration", "e2e", "scenario", "acceptance"}
NEEDS = {
    "endpoint": REAL | {"api"}, "screen": REAL, "command": REAL, "job": REAL, "event": REAL,
    "role": REAL | {"api"}, "data": REAL, "module": {"unit"}, "flow": {"e2e", "acceptance", "scenario"},
    "rule": set(LEGACY) | {"api", "acceptance"}, "state": set(LEGACY) | {"api", "acceptance"},
    "external": set(LEGACY) | {"acceptance"}, "config": set(LEGACY) | {"api", "acceptance"},
}
# Focused checks prove only the named property of an item.
FOCUS = {
    "regression": "endpoint screen command job event module rule state role external data config",
    "security": "endpoint screen command rule role data config",
    "accessibility": "screen rule",
    "compatibility": "endpoint screen command module rule config",
    "performance": "endpoint screen command job module rule config",
    "load-stress": "endpoint command job event rule config",
    "smoke": "endpoint screen command job rule config",
    "recovery": "command job rule state data config",
}
for level, kinds in FOCUS.items():
    for kind in kinds.split():
        NEEDS[kind] = NEEDS[kind] | {level}
NEEDS_UNHAPPY = {"endpoint", "command", "flow", "state"}  # a happy path alone leaves the rejections untested
ENTRY = {"endpoint", "screen", "command"}
REASONS = ("exclude", "no_failure", "standalone", "public")
FINAL_FAIL_CLASSES = {"product_bug", "env"}  # test_bug and flaky must be fixed before the run counts


# shortcut: text patterns, not a parser. They catch the empty shell; the red proof below catches the rest.
NEXT_TEST = re.compile(r"^\s*(?:(?:async\s+)?def \w|(?:it|test|describe)(?:\.\w+)*\(|#\[[\w:]*test|(?:pub\s+)?(?:async\s+)?fn \w|func \w|@(?:Test|ParameterizedTest)\b)", re.M)
ASSERTS = re.compile(r"assert|expect\s*\(|\bshould|\braises\b|\brejects\b|toThrow|\bt\.(?:Error|Fatal|Fail)|\brequire\.|\bverify\(", re.I)
TRIVIAL = re.compile(r"^\s*(?:assert\s+True|assert\s+(\w+)\s*==\s*\1|assert!\(\s*true\s*\)|assert_eq!\(\s*(\w+)\s*,\s*\2\s*\)"
                     r"|expect\(\s*(\w+)\s*\)\.(?:toBe|toEqual|toStrictEqual)\(\s*\3\s*\)|assert(?:True|\.ok)?\(\s*true\s*\))\s*;?\s*(?:#.*|//.*)?$", re.M | re.I)


def live(c): return c.get("status") != "skipped"


def hollow(text, name):
    """True when the test's own body holds no assertion that can fail."""
    m = re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text)
    if "should_panic" in text[max(0, m.start() - 200):m.start()]: return False  # Rust: the attribute is the assertion
    rest = text[m.end():]
    n = NEXT_TEST.search(rest, rest.find("\n") + 1) if "\n" in rest else None
    return not ASSERTS.search(TRIVIAL.sub("", rest[:n.start()] if n else rest))


def reason(x, field):  # an exemption counts only when it says why
    return isinstance(x.get(field), str) and len(x[field].strip()) >= 3


def select(tokens):
    selected = set()
    for token in re.split(r"[,\s]+", " ".join(tokens).strip().lower()):
        if token in ("all", "전체"): selected.update(LEVELS)
        elif token.upper() in GROUPS: selected.update(GROUPS[token.upper()])
        elif token in LEVELS: selected.add(token)
        elif re.fullmatch(r"0?[1-9]|1[0-3]", token): selected.add(LEVELS[int(token) - 1])
        else: raise ValueError(f"unknown test selection {token!r}: use 01..13, A..D, all or {LEVELS}")
    levels = [l for l in LEVELS if l in selected]
    return levels, "docs/tests" if levels == LEVELS else "docs/tests/" + "-".join(levels)


def scope_errors(d, standalone=False):
    current = d.get("version") == 2
    levels = d.get("levels", [] if current else LEGACY)
    allowed = LEVELS if current else LEGACY
    if (not isinstance(levels, list) or not levels or any(l not in allowed for l in levels)
            or len(set(levels)) != len(levels)):
        return [f"levels must be a nonempty list of distinct values from {allowed}"]
    errors = []
    deferred = d.get("deferred", {})
    if not isinstance(deferred, dict): return ["deferred must map selected levels to reasons"]
    profiles = d.get("capacity", {})
    if not isinstance(profiles, dict): return ["capacity must map load-stress cases to profiles"]
    for key, profile in profiles.items():
        if not any(c.get("id") == key and c.get("level") == "load-stress" for c in d.get("cases", [])):
            errors.append(f"{key}: capacity needs a load-stress case")
        try: validate_profile(profile)
        except ValueError as e: errors.append(f"{key}: {e}")
    active = {c.get("level") for c in d.get("cases", []) if live(c)}
    if standalone:
        active.update(r.get("level") for r in d.get("runs", []))
    for level in deferred:
        if level not in levels or level in active or not reason(deferred, level):
            errors.append(f"deferred.{level} needs a selected level with no live case and a reason")
    if current:
        if levels != select(levels)[0]: errors.append("levels must follow the menu order")
        for level in levels:
            if level not in active and level not in deferred:
                errors.append(f"{level}: no live case or deferred reason")
    for field in ("cases", "runs"):
        for row in d.get(field, []):
            if field == "runs" and row.get("level") in deferred:
                errors.append(f"runs: cannot run deferred level {row['level']}")
            if row.get("level") not in levels:
                errors.append(f"{field} {row.get('id', row.get('stack'))}: level {row.get('level')!r} outside selected levels {levels}")
    if "levels" in d:
        for stack in d.get("project", {}).get("stacks", []):
            for field in ("commands", "tools"):
                extra = set(stack.get(field) or {}) - set(levels)
                for level in set(stack.get(field) or {}) & deferred.keys():
                    errors.append(f"{field}.{level}: deferred level")
                if field == "tools": extra.discard("coverage")
                for level in sorted(extra):
                    errors.append(f"{stack.get('id')}: {field}.{level} outside selected levels {levels}")
        logs = [os.path.normpath(r["log"]) for r in d.get("runs", []) if r.get("log")]
        if len(set(logs)) != len(logs): errors.append("runs must use distinct log files")
    return errors


def check(d, stage, root, docs=None):
    errs = scope_errors(d)
    if errs: return errs
    levels = set(d.get("levels", LEGACY)) - d.get("deferred", {}).keys()
    flows = bool(levels & NEEDS["flow"])
    E = errs.append
    stack_rows = d.get("project", {}).get("stacks", [])
    stacks = {s.get("id") for s in stack_rows}
    if not stack_rows: E("project.stacks is empty: name each stack with its language, test tools and commands")
    for s in stack_rows:
        for f in ("id", "language", "path"):
            if not s.get(f): E(f"project.stacks: a stack has no {f}")
    inv, cases, scen = d.get("inventory", []), d.get("cases", []), d.get("scenarios", [])
    if not any(map(live, cases)): E("no live case for the selected levels")
    if not inv: E("inventory is empty: a project that does nothing has nothing to test, so survey again")
    for name, rows in (("inventory", inv), ("cases", cases), ("scenarios", scen)):
        for i, n in Counter(r.get("id") for r in rows).items():
            if not i: E(f"{name}: an entry has no id")
            elif n > 1: E(f"{name}: id {i} appears {n} times")
    ids = {x.get("id"): x for x in inv}

    survey = d.get("survey", {})
    counted = Counter(x.get("kind") for x in inv)
    for k in KINDS:
        if not levels & NEEDS[k]:
            if counted[k]: E(f"{k}: outside selected levels, omit from this inventory")
            if k not in survey: continue
        s = survey.get(k)
        if not isinstance(s, dict) or not isinstance(s.get("count"), int) or not reason(s, "how"):
            E(f"survey.{k}: needs {{count, how}}; count 0 is fine but say how you looked")
        elif s["count"] != counted[k]:
            E(f"survey.{k}: counted {s['count']} in the code but inventory lists {counted[k]}; every one found gets an entry")
    for x in inv:
        i = x.get("id")
        if x.get("kind") not in KINDS: E(f"{i}: unknown kind {x.get('kind')!r}")
        src = str(x.get("source") or "").split(":")[0]
        if not src or os.path.isabs(src) or ".." in src.split("/") or not os.path.isfile(os.path.join(root, src)):
            E(f"{i}: source {x.get('source')!r} is not a file inside the project")
        for f in REASONS:
            if x.get(f) and not reason(x, f): E(f"{i}: {f} must be the reason, in words")
    joined = [x for x in inv if x.get("kind") in ENTRY and not x.get("exclude") and not x.get("standalone")]
    if flows and len(joined) >= 2 and not counted["flow"]:
        E("inventory has entry points but no flow: trace the journeys a user makes across them (references/scenarios.md)")

    by_item = {}
    for c in cases:
        i = c.get("id")
        if c.get("intent") not in INTENTS: E(f"{i}: intent must be one of {sorted(INTENTS)}")
        if c.get("stack") not in stacks: E(f"{i}: stack {c.get('stack')!r} is not in project.stacks")
        if not c.get("title"): E(f"{i}: title is required")
        if not c.get("covers"): E(f"{i}: covers is empty; a case that covers nothing has no reason to exist")
        for t in c.get("covers", []):
            if t not in ids: E(f"{i}: covers unknown inventory id {t}")
            elif c["level"] not in NEEDS.get(ids[t].get("kind"), set()):
                E(f"{i}: {c['level']} cannot cover {t} ({ids[t].get('kind')})")
            elif live(c): by_item.setdefault(t, []).append(c)
        if c.get("status") == "skipped" and not reason(c, "skip_reason"): E(f"{i}: skipped without skip_reason")
        if c.get("scenario") and c["scenario"] not in {s.get("id") for s in scen}: E(f"{i}: unknown scenario {c['scenario']}")

    for x in inv:
        i, k = x.get("id"), x.get("kind")
        if x.get("exclude"): continue
        got = by_item.get(i, [])
        if not got:
            E(f"{i} ({k} {x.get('name')!r}): no live case at level {sorted(levels & NEEDS.get(k, set()))}; add one or set exclude with the reason")
            continue
        named = re.compile(r"(?<![\w-])" + re.escape(str(i)) + r"(?![\w-])")
        if all(c.get("characterization") for c in got) and not any(named.search(str(q)) for q in d.get("open_questions", [])):
            E(f"{i}: only cases that record current behaviour cover it; find what states the intended behaviour, or name {i} in open_questions")
        intents = {c.get("intent") for c in got}
        if x.get("risk") == "high" and k in ENTRY and counted["role"] and "permission" not in intents and not x.get("public"):
            E(f"{i}: high risk entry point with no permission case; add one, or set public with the reason")
        # Smoke and other focused checks do not require unrelated functional branches.
        if all(c["level"] in FOCUS for c in got) and k != "role": continue
        if k == "rule" and not intents - {"happy"} and not x.get("no_failure"):
            E(f"{i}: a rule needs a case on the refusing side (failure, edge or permission), or no_failure with the reason")
        elif k == "external" and "failure" not in intents and not x.get("no_failure"):
            E(f"{i}: an external system needs a case where it fails (intent failure), or no_failure with the reason")
        if k == "role":
            if "permission" not in intents: E(f"{i}: a role needs a permission case that shows what it is refused")
        elif k in NEEDS_UNHAPPY:
            if "happy" not in intents: E(f"{i}: no happy case")
            if not intents - {"happy"} and not x.get("no_failure"):
                E(f"{i}: only happy cases; add a failure, edge or permission case, or set no_failure with the reason")
    in_scen = {t for s in scen for t in s.get("covers", [])}
    in_flow = in_scen | {t for c in cases if live(c) and c.get("level") in NEEDS["flow"] for t in c.get("covers", [])}
    for x in inv:
        if x.get("exclude"): continue
        if x.get("kind") == "flow" and x.get("id") not in in_scen:
            E(f"{x.get('id')}: flow is in no scenario")
        if x in joined and counted["flow"] and x.get("id") not in in_flow:
            E(f"{x.get('id')} ({x.get('name')!r}): in no scenario; a flow is missing, or set standalone with the reason")
    for s in scen:
        i = s.get("id")
        steps = s.get("steps", [])
        if len(steps) < 2 or not all(isinstance(t, str) and t.strip() for t in steps): E(f"{i}: a scenario has at least 2 steps, each in words")
        for t in s.get("covers", []):
            if t not in ids: E(f"{i}: covers unknown inventory id {t}")
        intents = {c.get("intent") for c in cases if c.get("scenario") == i and live(c) and c.get("level") in NEEDS["flow"]}
        if not intents: E(f"{i}: no live flow case runs this scenario")
        elif "happy" not in intents: E(f"{i}: no case runs this scenario to the end (intent happy)")
        elif not intents - {"happy"} and not s.get("no_failure"):
            E(f"{i}: no case where the scenario goes wrong partway; add one or set no_failure with the reason")
        if s.get("no_failure") and not reason(s, "no_failure"): E(f"{i}: no_failure must be the reason, in words")

    if stage in ("code", "results"):
        seen, reds = {}, {}
        for c in filter(live, cases):
            i, p = c.get("id"), os.path.join(root, c.get("path") or "")
            name = leaf(c.get("test_name") or "")
            if c.get("status") != "written": E(f"{i}: status is {c.get('status')!r}; write it or skip it with a reason")
            elif not c.get("path") or not os.path.isfile(p): E(f"{i}: path {c.get('path')!r} does not exist")
            elif not name or not re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", open(p, encoding="utf-8", errors="replace").read()):
                E(f"{i}: test_name {c.get('test_name')!r} is not in {c['path']}")
            elif seen.setdefault(name, i) != i:
                E(f"{i}: test_name {name!r} is also the test of {seen[name]}; one test is one case, and names are unique in the project")
            elif hollow(open(p, encoding="utf-8", errors="replace").read(), name):
                E(f"{i}: {name!r} asserts nothing that can fail; put the assertion in the test body, or in a helper named assert_ or expect")
            else:  # red proof: the test was seen failing while the behaviour was broken
                red = c.get("red") or {}
                log = os.path.join(root, red.get("log") or "")
                if not reason(red, "break") or not os.path.isfile(log):
                    E(f"{i}: no red proof; break the behaviour in the title, run the test, and record red {{log, break}}")
                    continue
                if log not in reds:
                    try: reds[log] = read_results(log)
                    except ValueError as e: reds[log] = []; E(f"red: {e}")
                state = measure(c, reds[log])[0]
                if state != "fail":
                    E(f"{i}: {name!r} did not fail in {red['log']} with the product broken ({red['break']}); it does not test this behaviour")
                elif not any(r[2] == "pass" for r in reds[log]):
                    E(f"{i}: every test in {red['log']} failed, so the break stopped the program, not one behaviour; break less and run tests that should stay green too")
        for s in stack_rows:  # the run stage executes these as written
            for lvl in sorted({c.get("level") for c in cases if live(c) and c.get("stack") == s.get("id")}):
                if not (s.get("commands") or {}).get(lvl): E(f"project.stacks {s.get('id')}: no command recorded for level {lvl}")
    if stage == "results":
        if d.get("version") == 2:
            try: list(measurement_rows(d, root, docs or Path(root) / "docs/tests"))
            except (ValueError, OSError) as e: E(str(e))
        for name in (("plan.md", "report.md", "report.html") if d.get("version") == 2 else ("plan.md", "report.md")):
            path = os.path.join(docs if docs is not None else os.path.join(root, "docs/tests"), name)
            if not os.path.isfile(path): E(f"{path} is missing")
        runs, found = d.get("runs", []), {}
        if not runs: E("runs is empty: record each command you ran with its exit code and result file")
        for r in runs:
            log = os.path.join(root, r.get("log") or "")
            if not r.get("command") or not isinstance(r.get("exit"), int) or r.get("stack") not in stacks:
                E(f"runs: {r.get('command')!r} needs stack, level, command and a numeric exit")
            elif not os.path.isfile(log): E(f"runs: {r.get('command')!r} needs a result file that exists (got {r.get('log')!r})")
            else:
                try: found.setdefault(run_key(d, r), []).extend(read_results(log))
                except ValueError as e:  # a level that could not start leaves console output, not results
                    if not r["exit"]: E(f"runs: {e}")
        could_not_start = {(r.get("stack"), r.get("level")) for r in runs if r.get("exit")}
        for c in filter(live, cases):
            i, r, f = c.get("id"), c.get("result"), c.get("failure") or {}
            if c.get("turned") and not (reason(c.get("fix") or {}, "what") and reason(c.get("fix") or {}, "source")):
                E(f"{i}: it failed ({c['turned'][:80]}) and now passes; record fix {{what, source}}: what was changed, and what states the new expectation")
            state, _, problem = measure(c, found.get(run_key(d, c), []))
            if r == "fail" and f.get("class") == "env":  # the level never started, so no result file can name this case
                if "levels" in d and state:
                    E(f"{i}: a runner result exists; env is only for tests that could not start")
                elif (c.get("stack"), c.get("level")) not in could_not_start:
                    E(f"{i}: class env needs a run of {c.get('stack')} {c.get('level')} that exited non-zero")
                elif not f.get("note"): E(f"{i}: failure.note is required: what is missing to run it")
                continue
            if problem: E(f"{i}: {problem}")
            elif state != r: E(f"{i}: plan.json says {r!r} but the result files say {state!r}; run ingest, results are never typed in")
            elif r == "skip": E(f"{i}: the runner skipped it; set status skipped with skip_reason, or make it run")
            elif r == "fail":
                if f.get("class") not in FINAL_FAIL_CLASSES:
                    E(f"{i}: failing with class {f.get('class')!r}; fix a test_bug or flaky test, only product_bug and env may remain")
                elif not f.get("note"): E(f"{i}: failure.note is required: what was expected and what happened")
    return errs


def run_key(d, row):
    # Legacy plans may have a single runner output for several levels.
    return (row.get("stack"), row.get("level")) if "levels" in d else None


def leaf(name):  # "tests/test_x.py::TestA::test_b" or "mod::tests::name" or "Suite > case" -> the last part
    return re.split(r"::| > ", name)[-1].strip()


def read_results(path):
    """[(test name, where it lives, pass|fail|skip, message)] from a JUnit XML file or `cargo test` text output."""
    raw = open(path, "rb").read()
    out = []
    if raw.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<"):
        try: tree = ET.fromstring(raw)
        except ET.ParseError as e: raise ValueError(f"{path} is not readable XML: {e}")
        tag = lambda el: el.tag.rsplit("}", 1)[-1]  # some runners put a namespace on every element
        for tc in (el for el in tree.iter() if tag(el) == "testcase"):
            kids = {tag(k): k for k in tc}
            where = " ".join(filter(None, [tc.get("file"), tc.get("classname")]))
            bad = kids["failure"] if "failure" in kids else kids.get("error")
            if bad is not None: out.append((tc.get("name", ""), where, "fail", (bad.get("message") or bad.text or "").strip()[:300]))
            elif "skipped" in kids: out.append((tc.get("name", ""), where, "skip", ""))
            else: out.append((tc.get("name", ""), where, "pass", ""))
    else:
        text = raw.decode("utf-8", errors="replace")
        why = {m.group(1): re.sub(r"^thread '[^']*' \(\d+\) panicked at ", "panicked at ", m.group(2).strip())[:300]
               for m in re.finditer(r"^---- (.+?) stdout ----\n(.*?)(?=\n----|\n\nfailures:|\Z)", text, re.M | re.S)}
        for m in re.finditer(r"^test (.+?) \.\.\. (ok|FAILED|ignored)(?:,[^\n]*)?$", text, re.M):
            name = m.group(1)
            out.append((name, name.rsplit("::", 1)[0] if "::" in name else "", {"ok": "pass", "FAILED": "fail", "ignored": "skip"}[m.group(2)], why.get(name, "")))
    if not out: raise ValueError(f"{path} holds no test results; it must be JUnit XML or `cargo test` output")
    return out


def same(name, key):  # the runner's name for a test against the plan's: exact, never a substring
    return (name == key or name.endswith("::" + key) or name.endswith(" " + key) or name.endswith(" > " + key)
            or name.startswith(key + "[") or name.startswith(key + " ["))


def measure(c, found):
    """(state, message, problem) for one case from the runner's results. Exactly one test may answer for a case."""
    key = leaf(c.get("test_name") or "")
    hits = [r for r in found if key and same(r[0], key)]
    stem = os.path.splitext(os.path.basename(c.get("path") or ""))[0]
    hits = [r for r in hits if stem and stem in r[1]] or hits  # narrow by file when the runner reports it
    if not hits: return None, "", f"no result for {c.get('test_name')!r} in the result files; the test was not collected, or the name is wrong"
    if len({r[1] for r in hits}) > 1:
        return None, "", f"{key!r} is the name of tests in {len({r[1] for r in hits})} places; give each test its own name"
    states = {r[2] for r in hits}
    state = "fail" if "fail" in states else "pass" if "pass" in states else "skip"
    return state, next((r[3] for r in hits if r[2] == "fail"), ""), ""


def ingest(d, files, root="."):
    logs = {os.path.abspath(os.path.join(root, r["log"])): run_key(d, r) for r in d.get("runs", []) if r.get("log")}
    groups = {}
    for path in files:
        path = os.path.abspath(os.path.join(root, path)) if "levels" in d else path
        if "levels" in d and path not in logs:
            raise ValueError(f"{path} is not in the current runs")
        groups.setdefault(logs.get(path), []).extend(read_results(path))
    matched, problems, claimed = 0, [], set()
    for c in filter(live, d.get("cases", [])):
        if not c.get("test_name"): continue
        key = run_key(d, c)
        found = groups.get(key, [])
        state, msg, problem = measure(c, found)
        if problem:
            if "levels" in d and (c.get("failure") or {}).get("class") != "env":
                c.pop("result", None)
                c.pop("failure", None)
            if "places" in problem: problems.append(f"{c.get('id')}: {problem}")
            continue
        matched += 1
        old = c.get("failure") or {}
        if state == "pass" and c.get("result") == "fail" and old.get("class") != "env":  # red to green needs an account
            c["turned"] = old.get("message") or "failed"
        claimed.update((key, r) for r in found if same(r[0], leaf(c["test_name"])))
        c["result"] = state
        if state == "fail":  # class and note from an earlier triage stay; a pass clears them
            f = c.setdefault("failure", {})
            if msg or "message" not in f: f["message"] = msg
        else:
            c.pop("failure", None)
    rest = [r for key, rows in groups.items() for r in rows if (key, r) not in claimed]  # tests the runner ran that no case answers for
    d["unmapped"] = {"count": len(rest), "failing": sorted({(r[1] + " " + r[0]).strip() for r in rest if r[2] == "fail"})}
    return sum(map(len, groups.values())), matched, problems


L = {
    "en": dict(by_level="Results by level", level="Level", total="Total", cov="Coverage of the inventory", kind="Kind",
               found="Found", covered="Has tests", green="All passing", excluded="Excluded", chars="Cases that record current behaviour, with no stated expectation", unmapped="Failing tests no case maps to", test="Test", fails="Failing cases", case="Case", cls="Class",
               note="Note", msg="Runner message", fixed="Tests that failed and were made to pass", was="Failed with", what="What changed", src="Source of the expectation", excl="Excluded items", reason="Reason", skipped="Skipped cases", runs="Runs",
               command="Command", exit="Exit", log="Log", none="None.", title="Test report", line="Line coverage",
               stack="Stack", tool="Tool", item="Item", file="File"),
    "ko": dict(by_level="종류별 결과", level="종류", total="합계", cov="인벤토리 커버리지", kind="종류", found="발견",
               covered="테스트 있음", green="전부 통과", excluded="제외", chars="기대값 근거 없이 현재 동작을 기록한 케이스", unmapped="어느 케이스에도 연결되지 않은 실패 테스트", test="테스트", fails="실패한 케이스", case="케이스", cls="분류", note="내용", msg="러너 메시지", fixed="실패했다가 통과하게 된 테스트", was="실패 메시지", what="바꾼 것", src="기대값의 근거",
               excl="제외한 항목", reason="사유", skipped="건너뛴 케이스", runs="실행 기록", command="명령",
               exit="종료 코드", log="로그", none="없음.", title="테스트 결과 보고서", line="라인 커버리지",
               stack="스택", tool="도구", item="항목", file="파일"),
}
BEGIN, END = "<!-- suite:begin -->", "<!-- suite:end -->"


def table(head, rows, none):
    if not rows: return none + "\n"
    esc = lambda v: str(v if v is not None else "").replace("|", "\\|").replace("\n", " ")
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] +
                     ["| " + " | ".join(map(esc, r)) + " |" for r in rows]) + "\n"


def stage_verdict(row):
    if "verdict" in row: return row["verdict"]
    # Archived stages predate the structured verdict.
    state = row["state"]
    if state in ("안정", "stable"): return "pass"
    if state.startswith(("불완전", "incomplete")) and not row["value"]["errors"]: return "incomplete"
    return "fail"


def measurement_tables(d, t):
    ko = d.get("lang") == "ko"
    missing = "미측정" if ko else "Not measured"
    unavailable = "산출 불가" if ko else "Unavailable"
    labels = ({"pass": "통과", "fail": "실패", "incomplete": "중단"} if ko
              else {"pass": "Pass", "fail": "Fail", "incomplete": "Incomplete"})
    kinds = {"performance": "성능" if ko else "Performance", "load-stress": "부하 및 스트레스" if ko else "Load and stress"}
    if not d.get("measurements"): return
    levels = {c["id"]: kinds.get(c.get("level"), c.get("level")) for c in d.get("cases", [])}
    results = {c["id"]: c.get("result") for c in d.get("cases", []) if live(c)}
    # Saved reports can include several runs of one case. Match totals to their own stages.
    grouped = {}
    for m in d["measurements"]:
        if "heldMs" not in m or m["case"] in d.get("capacity", {}): continue
        source = m["case"], m["environment"], m["log"]
        count, failed, outcome = grouped.get(source, (0, 0, "pass"))
        verdict = stage_verdict(m)
        if verdict == "fail" or outcome == "pass": outcome = verdict
        grouped[source] = count + m["value"]["count"], failed + m["value"]["errors"], outcome

    volume, timings, stages, bounds, other, evidence = [], [], [], [], [], []
    for m in d.get("measurements", []):
        key, metric, stats = m["case"], m["metric"], m.get("value", "")
        source = [key, m.get("criterion"), m["environment"], m["log"]]
        if source not in evidence: evidence.append(source)
        if key in d.get("capacity", {}) and "comparison" in m:
            bounds.append(m["comparison"])
            continue
        counts = [missing if n is None else (f"{n}건" if ko else str(n))
                  for n in (m.get("maxBatch"), m.get("peakInFlight"))]
        label = f"{key} {metric}"
        if not isinstance(stats, dict):
            if "maxBatch" not in m and "peakInFlight" not in m: counts = ["", ""]
            other.append([levels[key], label, *counts, stats])
            continue
        n, errors, ms = stats["count"], stats["errors"], stats.get("durationMs")
        source_key = key, m["environment"], m["log"]
        verdict = results[key]
        if "heldMs" in m:
            verdict = stage_verdict(m)
        elif key in d.get("capacity", {}) and verdict != "fail":
            verdict = m["verdict"]
        elif source_key in grouped:
            count, failed, outcome = grouped[source_key]
            if (n, errors) == (count, failed) and verdict != "fail":
                verdict = outcome
        volume.append([levels[key], label, labels[verdict], n, *counts, f"{ms/1000:.2f}" if ms else missing,
                       f"{n*1000/ms:.2f}" if ms else unavailable, errors, f"{100*errors/n:.2f}%"])
        timings.append([label] + [f"{stats[k]:.2f}" for k in ("minMs", "meanMs", "medianMs", "p95Ms", "maxMs")])
        if "heldMs" in m:
            detail = labels[verdict]
            if verdict != "pass":
                if errors: detail += f", 오류 {errors}건" if ko else f", {errors} errors"
                detail += f" ({m['state']})"
            stages.append([label, detail, f"{m['heldMs']:g}", f"{ms:g}", f"{stats['p95Ms']:.2f}", f"{100*errors/n:.2f}%"])
    title = "성능 및 부하 측정 요약" if ko else "Performance and load summary"
    if volume:
        heads = (["유형", "측정 조건", "판정", "요청 수", "최대 동시 발송", "최대 동시 처리", "시간 (초)", "RPS", "오류 수", "오류율"] if ko
                 else ["Type", "Operation", "Result", "Requests", "Largest batch", "Peak in-flight", "Time (s)", "RPS", "Errors", "Error rate"])
        yield title, (heads, volume)
        heads = (["측정 조건", "최소", "평균", "중앙값", "p95", "최대"] if ko else ["Operation", "Min", "Mean", "Median", "p95", "Max"])
        yield "응답 시간 (ms)" if ko else "Response time (ms)", (heads, timings)
    if bounds:
        heads = (["케이스", "환경", "최고 안정 단계", "첫 기준 초과", "안정 최고 RPS", "복구 시간", "측정 범위"] if ko
                 else ["Case", "Environment", "Highest stable step", "First breach", "Peak stable RPS", "Recovery", "Bounds"])
        yield "동시 요청 한계" if ko else "Capacity bounds", (heads, bounds)
    if stages:
        heads = (["단계", "판정", "유지 (ms)", "전체 (ms)", "p95 (ms)", "오류율"] if ko
                 else ["Step", "Status", "Held (ms)", "Total (ms)", "p95 (ms)", "Error rate"])
        yield "단계별 판정" if ko else "Stage results", (heads, stages)
    if other:
        heads = (["유형", "측정 대상", "최대 동시 요청 수 (발송)", "실측 최대 동시 처리 수", "측정값"] if ko
                 else ["Type", "Operation", "Largest batch", "Peak in-flight", "Observed"])
        has_counts = any(r[2] for r in other)
        if not has_counts:
            heads = heads[:2] + heads[4:]
            other = [r[:2] + r[4:] for r in other]
        extra_title = "추가 지표" if ko else "Other measurements"
        yield title if not volume and has_counts else extra_title, (heads, other)
    if evidence:
        yield "측정 기준 및 근거" if ko else "Measurement evidence", (
            [t["case"], "기준" if ko else "Criterion", "환경" if ko else "Environment", t["log"]], evidence)


def report_tables(d):
    t = L.get(d.get("lang"), L["en"])
    cases, inv = d.get("cases", []), d.get("inventory", [])
    levels = d.get("levels", LEGACY)
    lv = [c for c in cases if live(c)]
    status = ["통과", "실패", "환경 오류"] if d.get("lang") == "ko" else ["Pass", "Fail", "Environment"]
    yield from measurement_tables(d, t)
    yield t["by_level"], (
        [t["level"], t["total"], *status],
        [[name] + [sum(1 for c in rows if ok(c)) for ok in (
            lambda c: True, lambda c: c.get("result") == "pass",
            lambda c: c.get("result") == "fail" and (c.get("failure") or {}).get("class") != "env",
            lambda c: (c.get("failure") or {}).get("class") == "env")]
         for name, rows in [(l, [c for c in lv if c.get("level") == l]) for l in levels] + [(t["total"], lv)]])
    startup = [r for r in d.get("runs", []) if r.get("startup_failure")]
    if startup:
        heading = "시작하지 못한 명령" if d.get("lang") == "ko" else "Commands that could not start"
        yield heading, ([t["stack"], t["level"], t["log"]], [[r.get("stack"), r.get("level"), r.get("log")] for r in startup])
    if d.get("deferred"):
        heading = "보류한 테스트" if d.get("lang") == "ko" else "Deferred tests"
        yield heading, ([t["level"], t["reason"]],
                [[l, d["deferred"][l]] for l in levels if l in d["deferred"]])
    details = "테스트별 결과" if d.get("lang") == "ko" else "Test results"
    result = "결과" if d.get("lang") == "ko" else "Result"
    yield details, ([t["level"], t["case"], result, t["file"]],
                    [[c.get("level"), f"{c['id']} {c.get('title', '')}".strip(),
                      "env" if (c.get("failure") or {}).get("class") == "env" else c.get("result") or "pending",
                      c.get("path")] for c in lv])
    hit = {x for c in lv for x in c.get("covers", [])}
    red = {x for c in lv if c.get("result") != "pass" for x in c.get("covers", [])}
    if inv:
        yield t["cov"], (
            [t["kind"], t["found"], t["covered"], t["green"], t["excluded"]],
            [[k, len(rows), sum(x.get("id") in hit and not x.get("exclude") for x in rows),
              sum(x.get("id") in hit - red and not x.get("exclude") for x in rows), sum(bool(x.get("exclude")) for x in rows)]
             for k, rows in ((k, [x for x in inv if x.get("kind") == k]) for k in KINDS) if rows])
    if d.get("coverage"):
        yield t['line'], ([t["stack"], "%", t["tool"]], [[k, v.get("line"), v.get("tool")] for k, v in d["coverage"].items()])
    yield t['fails'], (
        [t["case"], t["level"], t["item"], t["cls"], t["note"], t["msg"], t["file"]],
        [[f"{c['id']} {c.get('title', '')}", c.get("level"), ", ".join(c.get("covers", [])), (c.get("failure") or {}).get("class"),
          (c.get("failure") or {}).get("note"), ((c.get("failure") or {}).get("message") or "")[:160], c.get("path")]
         for c in lv if c.get("result") == "fail"])
    yield t['excl'], ([t["item"], t["kind"], t["reason"]],
                                       [[f"{x['id']} {x.get('name', '')}", x.get("kind"), x["exclude"]] for x in inv if x.get("exclude")])
    yield t['skipped'], ([t["case"], t["reason"]],
                                          [[f"{c['id']} {c.get('title', '')}", c.get("skip_reason")] for c in cases if not live(c)])
    yield t['chars'], ([t["case"], t["item"]], [[f"{c['id']} {c.get('title', '')}", ", ".join(c.get("covers", []))]
                                                               for c in lv if c.get("characterization")])
    yield t['fixed'], ([t["case"], t["was"], t["what"], t["src"]],
                                        [[f"{c['id']} {c.get('title', '')}", c["turned"][:160], (c.get("fix") or {}).get("what"), (c.get("fix") or {}).get("source")]
                                         for c in lv if c.get("turned")])
    yield t['unmapped'], ([t["test"]], [[n] for n in (d.get("unmapped") or {}).get("failing", [])])
    stacks = d.get("project", {}).get("stacks", [])
    if stacks:
        labels = ["언어", "프레임워크"] if d.get("lang") == "ko" else ["Language", "Framework"]
        yield t["stack"], ([t["file"], *labels], [[s.get("path"), s.get("language"), s.get("framework")] for s in stacks])
    yield t['runs'], ([t["command"], t["exit"], t["log"]],
                                       [[r.get("command"), r.get("exit"), r.get("log")] for r in d.get("runs", [])])


def fold_table(title, t):
    return title in (t["chars"], t["runs"], "측정 기준 및 근거", "Measurement evidence", "테스트별 결과", "Test results")


def report(d):
    t = L.get(d.get("lang"), L["en"])
    blocks = []
    for title, (head, rows) in report_tables(d):
        if not rows or title in ("테스트별 결과", "Test results"): continue
        body = table(head, rows, t["none"])
        if fold_table(title, t):
            blocks.append(f"<details>\n<summary>{title} ({len(rows)})</summary>\n\n{body}\n</details>\n")
        else:
            blocks.append(f"## {title}\n\n{body}")
    return BEGIN + "\n" + "\n".join(blocks) + END, t["title"]


def run_date(runs, lang):
    times = []
    for run in runs:
        try: times.append(datetime.fromisoformat(str(run.get("at")).replace("Z", "+00:00")))
        except ValueError: continue
    if not times: return ""
    day = max(times, key=datetime.timestamp).date()
    return f"{day.year}년 {day.month}월 {day.day}일" if lang == "ko" else day.isoformat()


def render_html(d):
    lang = "ko" if d.get("lang") == "ko" else "en"
    templates = Path(__file__).resolve().parent.parent / "templates"
    sections = []
    def row(tag, values):
        cells = []
        for i, value in enumerate(values):
            label = f' data-label="{escape(heads[i])}"' if tag == "td" and style in (" volume", " latency") else ""
            cells.append(f"<{tag}{label}>{escape(str(value if value is not None else ''))}</{tag}>")
        return "<tr>" + "".join(cells) + "</tr>"
    for title, (heads, rows) in report_tables(d):
        if not rows: continue
        if title == L[lang]["by_level"]: totals = rows[-1][1:]
        style = ""
        if "RPS" in heads: style = " volume"
        elif "p95" in heads: style = " latency"
        elif title == L[lang]["by_level"]: style = " levels"
        elif title == L[lang]["runs"]: style = " runs"
        body = "".join(row("td", values) for values in rows)
        table_html = (f'<div class="table-wrap{style}"><table><thead>{row("th", heads)}</thead>'
                      f'<tbody>{body}</tbody></table></div>')
        if fold_table(title, L[lang]):
            sections.append(f"<section><details><summary>{title} ({len(rows)})</summary>{table_html}</details></section>")
        else:
            sections.append(f"<section><h2>{title}</h2>{table_html}</section>")
    totals.append(sum(not live(c) for c in d.get("cases", [])))
    labels = ["대상", "통과", "실패", "환경 오류", "건너뜀"] if lang == "ko" else ["Active", "Passed", "Failed", "Environment", "Skipped"]
    metrics = "".join(f'<div class="metric {k}"><span>{label}</span><strong>{n}</strong></div>'
                      for k, label, n in zip(("total", "pass", "fail", "env", "skip"), labels, totals))
    return Template((templates / "report.html").read_text(encoding="utf-8")).substitute(
        lang=lang, title=L[lang]["title"], css=(templates / "report.css").read_text(encoding="utf-8"),
        project=escape(d.get("project", {}).get("name") or ""), date=run_date(d.get("runs", []), lang),
        metrics=metrics, sections="\n".join(sections))


def standalone_cases(d, root):
    """A direct run has no inventory. Count runner rows, including skips, without inventing coverage."""
    cases = []
    for run in d.get("runs", []):
        log = os.path.join(root, run["log"])
        if run.get("startup_failure") and run.get("exit") and os.path.isfile(log):
            try: read_results(log)
            except ValueError: continue
            raise ValueError(f"{log}: runner results cannot be classified as a startup failure")
        for name, where, state, message in read_results(log):
            cases.append(dict(id=name, level=run["level"], path=where, status="skipped" if state == "skip" else "written",
                              result=state, skip_reason="runner", failure={"message": message} if state == "fail" else {}))
    return cases


def listing(root):
    """{path: content hash} of every file git does not ignore, suite artifacts left out. None outside a git repository."""
    r = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True)
    if r.returncode: return None
    files = [f for f in r.stdout.decode().split("\0") if f and not f.startswith(("docs/tests/", "docs/test/")) and os.path.isfile(os.path.join(root, f))]
    return {f: hashlib.sha1(open(os.path.join(root, f), "rb").read()).hexdigest() for f in files}


DOCS = (".md", ".txt", ".rst", ".adoc")


def doc_line(root, x):
    """The text of the line a document item points at, or None. Code items are compared by file: a body can change under an unchanged first line."""
    f, _, n = str(x.get("source") or "").partition(":")
    if not f.endswith(DOCS) or not n.split(":")[0].isdigit(): return None
    try: return open(os.path.join(root, f), encoding="utf-8", errors="replace").read().split("\n")[int(n.split(":")[0]) - 1].strip() or None
    except (OSError, IndexError): return None


def changed(d, stamp, now, root):
    """Lines for the files that differ from the stamp. Cases whose item or test file changed lose `red`, so the gate asks again."""
    old, kept = stamp["files"], stamp.get("lines", {})
    lines, src = [], lambda x: str(x.get("source") or "").split(":")[0]
    for f in sorted(set(old) | set(now)):
        if old.get(f) == now.get(f): continue
        items = [x.get("id") for x in d.get("inventory", []) if src(x) == f]
        if f in now and f.endswith(DOCS):  # an item whose promised line is still in the document did not change
            text = {l.strip() for l in open(os.path.join(root, f), encoding="utf-8", errors="replace").read().split("\n")}
            items = [i for i in items if kept.get(i) not in text]
        cases = [c for c in d.get("cases", []) if c.get("path") == f or set(c.get("covers", [])) & set(items)]
        if f in old:
            for c in cases: c.pop("red", None)
        lines.append(("added" if f not in old else "deleted" if f not in now else "changed") + " " + f +
                     ("  items " + ", ".join(items) if items else "") + ("  cases " + ", ".join(c.get("id") for c in cases) if cases else "") +
                     ("" if items or cases else "  no item or case here: read what is new"))
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["select", "check", "ingest", "report", "stamp", "changed"])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--stage", choices=["plan", "code", "results"], default="plan")
    ap.add_argument("--plan", default="docs/tests/plan.json")
    ap.add_argument("--root", default=".")
    a = ap.parse_intermixed_args(argv)
    if a.cmd == "select":
        try: levels, directory = select(a.files)
        except ValueError as e: ap.error(str(e))
        print(json.dumps({"levels": levels, "dir": directory}))
        return 0
    path = a.plan if os.path.isabs(a.plan) else os.path.join(a.root, a.plan)
    folder = Path(path).resolve().parent
    base = Path(a.root).resolve() / "docs/tests"
    if a.cmd != "check" and base != folder and base not in folder.parents:
        print("FAIL outputs must stay under docs/tests/"); return 1
    d = json.load(open(path, encoding="utf-8"))
    if d.get("version") == 2:
        logs = [r.get(k) for r in d.get("runs", []) for k in ("log", "console")]
        logs += [(c.get("red") or {}).get("log") for c in d.get("cases", [])]
        logs += [m.get("log") for m in d.get("measurements", [])]
        if any(folder / "runs" not in (Path(a.root) / f).resolve().parents for f in logs if f):
            print("FAIL logs must stay under the selected runs/ directory"); return 1
    standalone = a.cmd == "report" and os.path.basename(path) == "run.json"
    if standalone:
        try: d["cases"] = standalone_cases(d, a.root)
        except (KeyError, ValueError, OSError) as e:
            print(f"FAIL {e}"); return 1
    errors = scope_errors(d, standalone)
    if errors:
        for e in errors: print("FAIL " + e)
        return 1
    if d.get("version") == 2:
        expected = Path(a.root).resolve() / select(d["levels"])[1]
        if folder != expected and expected != folder.parent:
            print(f"FAIL selection requires {expected} or a named target inside it"); return 1
    if a.cmd in ("stamp", "changed"):
        stamp, now = os.path.join(os.path.dirname(path), "stamp.json"), listing(a.root)
        if now is None:
            print("FAIL not a git repository, so changes cannot be told apart: do the whole survey"); return 1
        if a.cmd == "stamp":
            kept = {x.get("id"): doc_line(a.root, x) for x in d.get("inventory", [])}
            json.dump({"files": now, "lines": {i: t for i, t in kept.items() if t}}, open(stamp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
            print(f"stamp: {len(now)} files"); return 0
        if not os.path.isfile(stamp):
            print("FAIL no stamp: the last run did not finish, or this is the first: do the whole survey"); return 1
        lines = changed(d, json.load(open(stamp, encoding="utf-8")), now, a.root)
        if lines: json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        for l in lines: print(l)
        print(f"changed: {len(lines)} of {len(now)} files differ from the stamp")
        return 0
    if a.cmd == "check":
        errs = check(d, a.stage, a.root, os.path.dirname(path))
        for e in errs: print("FAIL " + e)
        kinds = Counter(x.get("kind") for x in d.get("inventory", []))
        levels = Counter(c.get("level") for c in d.get("cases", []) if live(c))
        print(f"{a.stage}: {len(errs)} problem(s) in {path}")
        print("levels", d.get("levels", LEGACY))
        print("items " + str(sum(kinds.values())) + " (" + ", ".join(f"{k} {kinds[k]}" for k in KINDS if kinds[k]) + ")")
        print("cases " + str(sum(levels.values())) + " (" + ", ".join(f"{l} {levels[l]}" for l in d.get("levels", LEGACY) if levels[l]) + ")")
        return 1 if errs else 0
    if a.cmd == "ingest":
        if not a.files:
            a.files = [os.path.abspath(os.path.join(a.root, r["log"])) for r in d.get("runs", [])
                       if r.get("log") and not r.get("startup_failure")]
        if not a.files: ap.error("ingest needs at least one result file")
        try: n, m, problems = ingest(d, a.files, a.root)
        except (ValueError, OSError) as e:
            print(f"FAIL {e}"); return 1
        json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        for e in problems: print("FAIL " + e)
        left = [c.get("id") for c in d.get("cases", []) if live(c) and c.get("result") not in ("pass", "fail", "skip")]
        print(f"ingest: {n} results read, {m} cases matched, {len(left)} live cases without a result" + (": " + ", ".join(left[:20]) if left else ""))
        print(f"tests no case maps to: {d['unmapped']['count']}, failing {len(d['unmapped']['failing'])}")
        return 1 if problems else 0
    if d.get("version") == 2:
        try: d["measurements"] = list(measurement_rows(d, a.root, folder))
        except (ValueError, OSError) as e:
            print(f"FAIL {e}"); return 1
    block, title = report(d)
    out = os.path.join(os.path.dirname(path), "report.md")
    old = open(out, encoding="utf-8").read() if os.path.exists(out) else f"# {title}\n\n{BEGIN}\n{END}\n"
    if old.count(BEGIN) != 1 or old.count(END) != 1 or old.index(BEGIN) > old.index(END):
        print(f"FAIL {out} needs exactly one {BEGIN} line followed by one {END} line; fix the markers and run again")
        return 1
    new = old[:old.index(BEGIN)] + block + old[old.index(END) + len(END):]
    page = render_html(d)
    if Path(out).is_symlink() or (folder / "report.html").is_symlink():
        print("FAIL report files must not be symlinks"); return 1
    open(out, "w", encoding="utf-8").write(new)
    (folder / "report.html").write_text(page, encoding="utf-8")
    print(f"report: wrote {out} and report.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
