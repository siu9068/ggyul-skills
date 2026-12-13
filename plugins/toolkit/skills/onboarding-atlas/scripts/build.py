#!/usr/bin/env python3
"""Validate an atlas.json, build the single-file onboarding HTML, and render-check it.

Usage:
  python3 build.py ATLAS.json --repo REPO_DIR --out onboarding.html [--shots DIR]

Exit 0: HTML written (warnings may be printed). Exit 1: errors, nothing written.
Python 3.9+, no dependencies. Chrome is optional: without it the render check is skipped and said so.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "atlas.html")
SECTIONS = ["purpose", "system", "process", "flows", "screens", "roles", "data", "states", "api", "pitfalls", "codemap", "runbook", "glossary", "quiz"]
NEEDS_KEY = ["purpose", "system", "process", "flows", "screens", "roles", "data", "states", "codemap", "runbook"]
SECRET = re.compile(r"(AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|\bsk-[A-Za-z0-9_-]{20,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bxox[baprs]-[A-Za-z0-9-]{20,}|\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.)")

errors, warns = [], []
# quiz text that reads like code: backticks, snake_case, a.b, camelCase, ENUM_VALUES, HTTP 4xx/5xx (not 400명), URL paths
CODEISH = re.compile(r"`|\b[A-Za-z]+_\w+|\b[A-Za-z_]\w*\.[A-Za-z_]\w*|\b[a-z]+[A-Z]\w*|\b[A-Z][a-z]+[A-Z]\w*|\b[A-Z]{5,}\b|(?<![\d.])[45]\d\d(?![\d.]|\s*[명건개원권일분초번회년월%만천])|(?<![\w.])/[a-z]\w*/", re.ASCII)  # ASCII: a Korean particle after a name is a word edge


def E(msg): errors.append(msg)
def W(msg): warns.append(msg)


def on(d, name):
    """The section's content, or None when it is skipped or missing."""
    x = d.get(name)
    return x if isinstance(x, dict) and "skip" not in x else None


def check_evidence(where, o, repo):
    """A claim is either backed by a file that exists or marked as a guess. Nothing in between."""
    evs = o.get("evidence") or []
    if not evs and not o.get("inferred"):
        E(f"{where}: needs `evidence` (a repo path) or `inferred: true`")
    if not isinstance(evs, list) or not all(isinstance(e, str) for e in evs):
        E(f"{where}: evidence must be a list of paths")
        return
    root = os.path.realpath(repo)
    for e in evs:
        path, sep, line = str(e).partition(":")
        full = os.path.realpath(os.path.join(root, path))
        if (not path or os.path.isabs(path) or os.path.commonpath([root, full]) != root
                or not os.path.exists(full)):
            E(f"{where}: evidence path not in repo: {path!r}")
        elif sep and (not os.path.isfile(full) or not re.fullmatch(r"\d+(-\d+)?", line)):
            E(f"{where}: invalid line reference {e!r}")
        elif line:
            nums = [int(x) for x in line.split("-") if x.isdigit()]
            with open(full, "rb") as f:
                n = sum(1 for _ in f)
            if not nums or min(nums) < 1 or max(nums) > n or nums != sorted(nums):
                E(f"{where}: {path} has {n} lines, evidence says {line!r} (use path, path:12 or path:12-30)")


def too_long(where, text, limit, wide=False):
    """Length without emphasis marks. wide=True measures display width: a CJK character takes two columns."""
    t = re.sub(r"\*\*|`", "", text) if isinstance(text, str) else ""
    n = sum(2 if wide and ord(ch) > 0x2E7F else 1 for ch in t)
    if n > limit:
        unit = "columns wide (a Korean character counts 2)" if wide else "chars"
        W(f"{where}: {n} {unit}, limit {limit}; move detail into a longer field such as desc, detail or note")


def check_chart(where, g, repo):
    """A flowchart: boxes and arrows. Decisions branch, every arrow joins two boxes, the chart stays small enough to follow."""
    nodes = g.get("nodes") or []
    ids = [n.get("id") for n in nodes]
    if len(nodes) < 3: E(f"{where}: a flowchart needs 3+ nodes")
    if len(set(ids)) != len(ids): E(f"{where}: duplicate node ids")
    if g.get("dir", "LR") not in ("LR", "TD"): E(f"{where}: dir must be LR or TD")
    at = chart_layout(g)
    depth = max((r for r, _ in at.values()), default=0) + 1
    width = max((c for _, c in at.values()), default=0) + 1
    if g.get("dir", "LR") == "LR" and depth > 6: W(f"{where}: {depth} columns left to right; past 6 the chart is wider than the page. Set dir: \"TD\"")
    if g.get("dir") == "TD" and width > TD_LANES:
        E(f"{where}: {width} lanes side by side; past {TD_LANES} the chart scrolls sideways. Split it: one chart per entry, or the exception path into a chart with `parent`")
    if len(nodes) > 20: E(f"{where}: {len(nodes)} boxes; nobody follows that many. Split into a main path and an exception path chart (`parent`) instead of dropping boxes")
    elif len(nodes) > 14: W(f"{where}: {len(nodes)} boxes; split into two charts (main path and exception path) instead of dropping boxes")
    seen = set()
    for e in g.get("edges") or []:
        k = (e.get("from"), e.get("to"))
        if k in seen: E(f"{where} edge {k[0]}>{k[1]}: drawn twice, and the page keeps only one line per pair. Make it one edge whose label names both cases")
        seen.add(k)
    out = {}
    for n in nodes:
        w = f"{where} node {n.get('id')!r}"
        if not n.get("label"): E(f"{w}: label is required")
        if n.get("kind", "step") not in ("start", "step", "decision", "end"): E(f"{w}: kind must be start, step, decision or end")
        if n.get("tone") not in (None, "ok", "no"): E(f"{w}: tone must be ok or no")
        too_long(w + " label", n.get("label"), 26, wide=True)
        if n.get("evidence"): check_evidence(w, n, repo)
    for e in g.get("edges") or []:
        w = f"{where} edge {e.get('from')}>{e.get('to')}"
        for side in ("from", "to"):
            if e.get(side) not in ids: E(f"{w}: unknown node {e.get(side)!r}")
        out.setdefault(e.get("from"), []).append(e)
        too_long(w + " label", e.get("label"), 14, wide=True)
    for n in nodes:
        k = out.get(n.get("id"), [])
        labels = [str(e.get("label") or "").strip() for e in k]
        if n.get("kind") == "end" and k: E(f"{where} node {n.get('id')!r}: an end box has no way out; make it a step, or point the edge elsewhere")
        if n.get("kind") == "decision":
            if len(k) < 2: E(f"{where} node {n.get('id')!r}: a decision needs 2+ outgoing edges")
            elif not all(labels): E(f"{where} node {n.get('id')!r}: label every edge out of a decision (예, 아니오, the role...)")
            elif len(set(labels)) < len(labels): E(f"{where} node {n.get('id')!r}: two edges carry the same answer {labels!r}")
            elif len(k) > 2 and any(l.lower() in YES_NO for l in labels):
                E(f"{where} node {n.get('id')!r}: a yes/no question has two answers, but its edges say {labels!r}. "
                  "An extra outcome is a failure some other step raises: branch it from the box where the code throws it, in the order the code runs. "
                  "If this step really has more outcomes, ask a question they all answer (\"조회 결과?\": 있음, 없음, Valkey 오류)")
    check_evidence(where, g, repo)


ENTRY_KINDS = ("http", "job", "queue", "event", "cli", "internal")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE")


def ends(g, tone=None):
    return [str(n.get("label") or "") for n in g.get("nodes") or [] if n.get("kind") == "end" and (tone is None or n.get("tone") == tone)]


def check_trace(w, f, items, gate, repo):
    """A chart is traced from where execution starts, through every layer, to every way it can end.
    A chart drawn from the service method silently drops what runs before it: auth guards, body validation,
    a not-found check. `entry`, `via` and `exits` make the author write that trace down, and the build holds
    the picture to it."""
    ent = f.get("entry")
    if not isinstance(ent, dict) or ent.get("kind") not in ENTRY_KINDS or not ent.get("at"):
        E(f"{w}: `entry` is required: {{kind: {'|'.join(ENTRY_KINDS)}, at, evidence}}, where execution begins (the route handler, consumer, job or bootstrap call), not the service it reaches")
    else:
        check_evidence(f"{w} entry", ent, repo)
        if ent["kind"] == "http":
            method = str(ent["at"]).split()[0].upper()
            if method not in METHODS: E(f"{w} entry.at: start with the HTTP method, such as \"PATCH /cases/:id\"")
            if "via" not in f:
                E(f"{w}: an http chart needs `via`: the charts its request passes before the first box, \"gate\" for roles.gate and mechanism ids such as \"validation\". Write [] only when none run, such as a public route with no body")
            evs = ent.get("evidence") or []
            if evs and not any(route_shown(repo, str(e), method) for e in evs):
                E(f"{w} entry evidence {evs!r}: no {method} route within 3 lines of any of them. Cite the route decorator or registration, so the trace starts there and not at the service")
    ids = {i.get("id") for i in items}
    for v in f.get("via") or []:
        if v == f.get("id") or (v != "gate" and v not in ids) or (v == "gate" and not gate):
            E(f"{w} via {v!r}: not a process id or \"gate\" (with roles.gate present)")
    exits = f.get("exits")
    if not isinstance(exits, list) or not exits:
        E(f"{w}: `exits` is required: every result the traced path can end in, layers before the first box included, each {{result, where, evidence}}")
        return
    drawn = ends(f) + [lab for v in f.get("via") or [] for g in ([gate] if v == "gate" else [i for i in items if i.get("id") == v]) if g for lab in ends(g, "no")]
    for i, x in enumerate(exits):
        r = str(x.get("result") or "").strip()
        if not r or not x.get("where"): E(f"{w} exits[{i}]: result and where are required"); continue
        check_evidence(f"{w} exits[{i}] {r!r}", x, repo)
        if not any(r in lab for lab in drawn):
            E(f"{w}: exit {r!r} ({x.get('where')}) is not drawn. Add an end box whose label contains {r!r}, or list the chart it belongs to in `via`")
    listed = [str(x.get("result") or "") for x in exits]
    for lab in ends(f):
        if not any(r and r in lab for r in listed):
            W(f"{w}: end box {lab!r} matches no `exits` result; the trace and the picture disagree")


MANY = 6  # past this many picks the page lists them in a side column, by `group`


def check_groups(sec, picks):
    """Past MANY, the side column lists picks under their `group`; an ungrouped pick sits apart from its topic."""
    bare = [f.get("id") or f.get("title") for f in picks if not f.get("group")]
    if len(picks) > MANY and bare:
        W(f"{sec}: {len(picks)} picks in the side column, {len(bare)} without `group`, e.g. {bare[:4]}. Give each a `group` naming its business area, so related ones sit together")


def check_sample(w, tb):
    """A sample row is read as the stored value: a number in a text column, or text in a number column, is a
    claim about the data that the schema contradicts. Full audits found this mistake more than any other."""
    types = {c.get("name"): str(c.get("type") or "").lower() for c in tb.get("columns", [])}
    for k, v in (tb.get("sample") or {}).items():
        t = types.get(k)
        if t is None: E(f"{w}.sample: {k!r} is not a column of this table"); continue
        if v is None or v == "null": continue
        if re.match(r"(text|varchar|character|char|uuid|citext|json)", t) and not isinstance(v, (str, dict, list)):
            E(f"{w}.sample.{k}: column type is {t}, so the stored value is a string; write {json.dumps(str(v), ensure_ascii=False)}")
        elif re.match(r"(int|bigint|smallint|integer|numeric|decimal|float|double|real|serial)", t) and isinstance(v, str) and not re.fullmatch(r"-?\d+(\.\d+)?", v):
            E(f"{w}.sample.{k}: column type is {t}, but {v!r} is not a number")
        elif t.startswith("bool") and not isinstance(v, bool) and v not in ("true", "false"):
            E(f"{w}.sample.{k}: column type is {t}, but {v!r} is not true or false")


def check_links(items, gate, mechs):
    """Related charts are shown together: a split chart names its `parent`, a flow names the mechanism charts it
    runs inside (`uses`) or before (`via`), and a box points at the chart that details it (`see`). Every link
    must land on a chart, and a mechanism nothing links to can only be found by scrolling the list."""
    ids = {f.get("id") for f in items}
    ok = lambda x: x in ids or (x == "gate" and gate)
    par = {f.get("id"): f.get("parent") for f in items}
    for f in items:
        w = f"process {f.get('id')!r}"
        p = f.get("parent")
        if p is not None:
            if p == f.get("id") or p not in ids: E(f"{w} parent {p!r}: not another process id")
            seen, q = set(), p
            while q in par and q not in seen: seen.add(q); q = par[q]
            if q in seen: E(f"{w} parent {p!r}: parents form a loop")
            if f.get("group"): W(f"{w}: `group` is ignored on a chart with a parent; it sits under its parent")
        for u in f.get("uses") or []:
            if u == f.get("id") or not ok(u): E(f"{w} uses {u!r}: not a process id or \"gate\"")
        for n in f.get("nodes") or []:
            if n.get("see") is not None and (n["see"] == f.get("id") or not ok(n["see"])):
                E(f"{w} node {n.get('id')!r} see {n['see']!r}: not another process id or \"gate\"")
    for n in (gate or {}).get("nodes") or []:  # the gate is drawn in the process family too, so its boxes may point on
        if n.get("see") is not None and n["see"] not in ids:
            E(f"roles.gate node {n.get('id')!r} see {n['see']!r}: not a process id")
    linked = {n.get("see") for n in (gate or {}).get("nodes") or []}
    for f in items:
        linked |= set(f.get("via") or []) | set(f.get("uses") or []) | {n.get("see") for n in f.get("nodes") or []}
        if f.get("parent"): linked.add(f["id"])
    for m in mechs:
        if m in ids and m not in linked:
            W(f"process {m!r}: no flow links to this mechanism through via, uses or a box's see. Link it from the flows it runs in, so the reader meets it there")


def route_shown(repo, e, method):
    """Does the cited line, give or take 3, carry the HTTP method? Works for decorators (@Patch, @PatchMapping),
    router calls (router.patch) and route tables (methods=["PATCH"])."""
    path, _, line = e.partition(":")
    root = os.path.realpath(repo)
    if os.path.commonpath([root, os.path.realpath(os.path.join(root, path))]) != root:
        return False
    nums = [int(n) for n in line.split("-") if n.isdigit()]
    try:
        with open(os.path.join(repo, path), encoding="utf-8", errors="ignore") as fh:
            lines = fh.read().split("\n")
    except OSError:
        return True  # check_evidence reports the missing file
    if not nums: return True  # a whole file is allowed; check_evidence decides whether it exists
    lo, hi = max(0, nums[0] - 4), min(len(lines), nums[-1] + 3)
    return re.search(rf"\b{method}\b", "\n".join(lines[lo:hi]), re.I) is not None


def check_identifiers(d, repo):
    """A `code` name the repo never contains is invented, or a framework name used to say it is absent.
    Cheap to check, so the build lists them; the author confirms each."""
    toks = {}
    def walk(x, where):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in ("evidence", "path", "cmd", "payload", "sample", "html", "open"): walk(v, f"{where}.{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x): walk(v, f"{where}[{i}]")
        elif isinstance(x, str):
            for t in re.findall(r"`([^`]+)`", x):
                for part in re.split(r"[\s(),=:{}\[\]<>'\"]+", t):
                    part = part.strip(".;")
                    if len(part) >= 5 and re.fullmatch(r"[A-Za-z_][\w.]*", part) and ("_" in part or re.search(r"[a-z][A-Z]", part)):
                        toks.setdefault(part, where)
    walk(d, "atlas")
    if not toks: return
    try:
        files = subprocess.run(["git", "ls-files"], cwd=repo, capture_output=True, text=True, timeout=30).stdout.split("\n")
    except (OSError, subprocess.SubprocessError):
        files = []
    if not files or files == [""]:
        files = [os.path.relpath(os.path.join(r, n), repo) for r, ds, ns in os.walk(repo) for n in ns if "node_modules" not in r and "/." not in r]
    left = set(toks)
    for rel in files:
        full = os.path.join(repo, rel)
        if not rel or not os.path.isfile(full) or os.path.getsize(full) > 2_000_000: continue
        try:
            with open(full, encoding="utf-8", errors="ignore") as fh: text = fh.read()
        except OSError: continue
        if "__ATLAS_DATA__" in text or 'id="atlas-data"' in text: continue  # an earlier build of this page proves nothing
        left = {t for t in left if t not in text and t.split(".")[-1] not in text}
        if not left: return
    for t in sorted(left):
        W(f"`{t}` (first at {toks[t]}) appears nowhere in the repo. Correct the name, or if it names something absent, say so in the sentence")


def flow_rank(ids, edges):
    """Each box's step along the flow: the longest path from a start, an edge back to a box still being walked (a loop) ignored."""
    into = {e.get("to") for e in edges}
    state, topo, back = {}, [], set()
    def dfs(a):
        state[a] = 1
        for i, e in enumerate(edges):
            if e.get("from") != a or e.get("to") not in ids: continue
            if state.get(e["to"]) == 1: back.add(i)
            elif not state.get(e["to"]): dfs(e["to"])
        state[a] = 2; topo.insert(0, a)
    for i in [i for i in ids if i not in into] + ids:
        if not state.get(i): dfs(i)
    rank = dict.fromkeys(ids, 0)
    for a in topo:
        for i, e in enumerate(edges):
            if e.get("from") == a and i not in back and e.get("to") in rank: rank[e["to"]] = max(rank[e["to"]], rank[a] + 1)
    return rank


def state_rank(ids, initial, edges):
    """A state's distance from the initial state; states it never reaches go one past the last."""
    rank, q = {initial: 0}, [initial]
    while q:
        a = q.pop(0)
        for e in edges:
            if e.get("from") == a and e.get("to") in ids and e["to"] not in rank:
                rank[e["to"]] = rank[a] + 1; q.append(e["to"])
    last = max(rank.values(), default=0)
    return {i: rank.get(i, last + 1) for i in ids}


def lanes(ids, edges, rank):
    """Which lane each box sits in across the flow (the column in a top-down chart, the row in a left-to-right one).
    The page used to leave this to CSS auto-placement, which packs each step's boxes from the left in list order, so a
    branch drifted under another branch's boxes. Here a box takes its parent's lane: its first edge in from an earlier step.
    Boxes that continue the flow claim lanes before end boxes, and a parent's first edge out before its later ones, so the
    path listed first runs straight and each branch keeps its own lane. A taken lane sends the box to the nearest free one,
    the right side first. The same layout is drawn on the page and checked here."""
    pos = {i: n for n, i in enumerate(ids)}
    par, goes_on = {}, set()
    for k, e in enumerate(edges):
        a, b = e.get("from"), e.get("to")
        if a in rank and b in rank and rank[a] < rank[b]:
            goes_on.add(a)
            par.setdefault(b, k)
    lane, used = {}, {}
    for i in sorted(ids, key=lambda i: (rank[i], i not in goes_on, par.get(i, -1), pos[i])):
        taken = used.setdefault(rank[i], set())
        want = lane[edges[par[i]]["from"]] if i in par else 0
        d = 0
        while True:
            if want + d not in taken: c = want + d; break
            if d and want - d not in taken: c = want - d; break
            d += 1
        lane[i] = c; taken.add(c)
    low = min(lane.values(), default=0)
    return {i: lane[i] - low for i in ids}


def chart_view(g):
    """The boxes and lines the page draws. An end box several steps lead to (a shared "500 DB 오류") is drawn once per
    step, beside it: one box at the bottom with lines from every step crosses the whole chart and hides which step
    fails how. The data keeps one box; only the picture repeats it, with the same label and drawer."""
    nodes = [n for n in g.get("nodes") or []]
    ids = [n.get("id") for n in nodes]
    edges = [dict(e) for e in g.get("edges") or [] if e.get("from") in ids and e.get("to") in ids]
    ends = {n.get("id") for n in nodes if n.get("kind") == "end"}
    rank = flow_rank(ids, edges)
    short = {e["to"] for e in edges if rank[e["from"]] + 1 >= rank[e["to"]]}
    seen, extra = {}, {}
    for e in edges:
        t = e["to"]
        # a line from the step right above stays short; only a line that would run down past other steps gets a copy.
        # The original keeps at least one line in, or it would float to the top.
        if t not in ends or rank[e["from"]] + 1 >= rank[t]: continue
        if t not in short: short.add(t); continue
        seen[t] = seen.get(t, 0) + 1
        e["to"] = f"{t}~{seen[t] + 1}"
        extra.setdefault(t, []).append(e["to"])
    out = []
    for n in nodes:
        out.append(n)
        out += [dict(n, id=c, _of=n.get("id")) for c in extra.get(n.get("id"), [])]
    return out, edges


def chart_layout(g):
    """{box id: [step, lane]} for a flowchart, as the page draws it (chart_view's boxes)."""
    nodes, edges = chart_view(g)
    ids = [n.get("id") for n in nodes]
    rank = flow_rank(ids, edges)
    lane = lanes(ids, edges, rank)
    return {i: [rank[i], lane[i]] for i in ids}


def machine_layout(mc):
    """{state id: [column, row]} for a state machine, as the page draws it."""
    ids = [s.get("id") for s in mc.get("states") or []]
    edges = [t for t in mc.get("transitions") or [] if t.get("from") in ids and t.get("to") in ids and t.get("from") != t.get("to")]
    rank = state_rank(ids, mc.get("initial"), edges)
    lane = lanes(ids, edges, rank)
    return {i: [rank[i], lane[i]] for i in ids}


def unplaced(o):
    """The atlas without what place() wrote (keys starting with "_"), so a page's embedded data builds the same page again."""
    if isinstance(o, dict): return {k: unplaced(v) for k, v in o.items() if not str(k).startswith("_")}
    if isinstance(o, list): return [unplaced(v) for v in o]
    return o


def place(d):
    """Write what the page draws into the data it reads, so the page draws exactly what the build checked:
    `_view` (chart_view's boxes as [id, original id, step, lane], and lines) for a flowchart, `_at` for a state."""
    gate = (on(d, "roles") or {}).get("gate")
    for g in ((on(d, "process") or {}).get("items") or []) + ([gate] if gate else []):
        at = chart_layout(g)
        nodes, edges = chart_view(g)
        # [drawn id, the box it repeats, step, lane]: the drawer content stays in `nodes`, once
        g["_view"] = {"nodes": [[n.get("id"), n.get("_of", n.get("id"))] + at[n.get("id")] for n in nodes], "edges": edges}
    for mc in (on(d, "states") or {}).get("items") or []:
        at = machine_layout(mc)
        for s in mc.get("states") or []: s["_at"] = at[s.get("id")]


YES_NO = {"예", "아니오", "아니요", "yes", "no"}
TD_LANES = 6  # 6 lanes of 118px with 64px gaps fill the content column; past that the chart scrolls sideways


def check_points(where, o):
    pts = o.get("points")
    if pts is None: return
    if not isinstance(pts, list) or not 1 <= len(pts) <= 4: E(f"{where}.points: 1 to 4 short bullets")
    for i, p in enumerate(pts if isinstance(pts, list) else []):
        too_long(f"{where}.points[{i}]", p, 70, wide=True)


SHORT = {"label", "title", "name", "trigger", "stage", "want", "q", "term", "actor", "blocks", "choices", "allow"}
PROSE = {"desc", "detail", "body", "what", "impact", "problem", "goal", "does", "result", "note", "why", "meaning", "how", "role", "lead", "example", "key", "oneLiner"}


def check_parens(d):
    """Parenthetical asides make the page dense: none in labels, titles and points, few in prose."""
    short, prose = [], []
    def walk(x, where, k=None):
        if isinstance(x, dict):
            for kk, v in x.items():
                if kk not in ("evidence", "path", "cmd", "payload", "aka", "html", "type", "sample"):
                    walk(v, f"{where}.{kk}", "allow" if k == "allow" else kk)  # a role's condition counts as a label
        elif isinstance(x, list):
            for i, v in enumerate(x): walk(v, f"{where}[{i}]", k)
        elif isinstance(x, str) and re.search(r"[(（]", re.sub(r"`[^`]*`", "", x)):
            if k in SHORT or k == "points": short.append(where)
            elif k in PROSE: prose.append(where)
    walk(d, "atlas")
    if short: W(f"{len(short)} labels, titles or points use parentheses, e.g. {', '.join(short[:5])}. Drop the aside or say it as a plain phrase; the detail goes in desc")
    if len(prose) > 6: W(f"{len(prose)} descriptions carry parenthetical asides, e.g. {', '.join(prose[:5])}. Rewrite each as its own short sentence, or cut it")


def check_coverage(d, repo):
    """Compare independent survey identities with displayed rows and explicit omissions."""
    cov = d.get("coverage")
    if not isinstance(cov, dict) or not isinstance(cov.get("found"), dict):
        E("coverage.found is required: list the identities found in the survey")
        return
    found = cov["found"]
    if not isinstance(cov.get("how"), str) or not cov["how"].strip():
        (E if FINAL else W)("coverage.how: say how you searched the repository")

    def rows(section, key="items"):
        return (on(d, section) or {}).get(key, [])

    def scoped(row, name):
        return f"{row['server']} {name}" if row.get("server") else name

    # A mechanism requires its own chart or panel. Other charts are ordinary business flows.
    mechs = found.get("mechanisms") or []
    mechanisms = [p["id"] for p in rows("process") if p.get("id") in mechs]
    for panel in d.get("extra", []):
        if panel.get("id") in mechs:
            mechanisms.append(panel["id"])
            check_evidence(f"extra {panel['id']!r}", panel, repo)
    actual = {
        "tables": [t.get("name") for c in rows("data", "clusters") for t in c.get("tables", [])],
        "screens": [scoped(s, s.get("path") or s.get("id")) for s in rows("screens") if not s.get("group")],
        "endpoints": [scoped(a, f"{a['method']} {a['path']}") if a.get("method") and a.get("path") else None
                      for a in rows("api")],
        "roles": [r.get("id") for r in rows("roles", "roles")],
        "stateMachines": [m.get("entity") or m.get("id") for m in rows("states")],
        "mechanisms": mechanisms,
    }
    for kind in found.keys() - actual.keys(): E(f"coverage.found: unknown kind {kind!r}")
    omitted = {kind: [] for kind in actual}
    for o in cov.get("omitted", []):
        k = o.get("kind")
        if k not in actual or not all(isinstance(o.get(f), str) and o[f].strip() for f in ("what", "why")):
            E("coverage.omitted items need a known kind, the exact identity in what, and why")
            continue
        if o.get("count", 1) != 1 and isinstance(found.get(k), list):
            E(f"coverage.omitted: name each omitted {k} item separately")
        omitted[k].append(o)

    for kind, displayed in actual.items():
        expected = found.get(kind)
        where = f"coverage.found.{kind}"
        if not FINAL and kind != "mechanisms":
            if kind not in found: continue
            if type(expected) is int and expected >= 0:  # legacy drafts
                if len(displayed) + sum(o.get("count", 1) for o in omitted[kind]) < expected:
                    E(f"{where}: survey found {expected}, only {len(displayed)} shown")
                W(f"{where}: replace the count with the surveyed identities before --final")
                continue
        if not isinstance(expected, list):
            E(f"{where}: list the surveyed identities, [] if none")
            continue
        accounted = displayed + [o["what"] for o in omitted[kind]]
        if not all(isinstance(v, str) and v.strip() for v in expected + accounted):
            E(f"{where}: each identity must be a nonempty string")
            continue
        for source, values in (("survey", expected), ("shown or omitted", accounted)):
            seen = set()
            for v in values:
                if v in seen: E(f"{where}: duplicate {source} identity {v!r}")
                seen.add(v)
        missing, extra = set(expected) - set(accounted), set(accounted) - set(expected)
        if missing: E(f"{where}: {len(missing)} missing from the atlas: {sorted(missing)[:8]}")
        if extra: E(f"{where}: {len(extra)} absent from the survey: {sorted(extra)[:8]}")


def validate(d, repo):
    m = d.get("meta") or {}
    for k in ("project", "oneLiner"):
        if not m.get(k):
            E(f"meta.{k} is required")
    too_long("meta.oneLiner", m.get("oneLiner"), 90)

    for name in SECTIONS:
        x = d.get(name)
        if not isinstance(x, dict):
            E(f"`{name}` is missing: fill it, or write {{\"skip\": \"why this project has none\"}}")
        elif "skip" in x and len(str(x["skip"])) < 10:
            E(f"{name}.skip: give a real reason (10+ chars)")
    for name in NEEDS_KEY:
        x = on(d, name)
        if x is not None:
            if not x.get("key"):
                E(f"{name}.key is required: the one sentence a reader must keep from this section")
            too_long(f"{name}.key", x.get("key"), 140)
            check_points(name, x)
            if not x.get("points"): W(f"{name}: add `points`, 2 to 3 short bullets a reader takes in before the picture")
            too_long(f"{name}.lead", x.get("lead"), 160)

    t = d.get("takeaways")
    if not isinstance(t, list) or not 3 <= len(t) <= 7:
        E("takeaways: list 3 to 7 things a newcomer must not miss")
    if not isinstance(d.get("unknowns"), list):
        E("unknowns: required list (may be empty) of what the code could not answer")

    node_ids, role_ids, tables, shown = set(), set(), {}, {}

    x = on(d, "roles")
    if x:
        role_ids = {r["id"] for r in x.get("roles", [])}
        shown["roles"] = len(role_ids)
        for i, a in enumerate(x.get("actions", [])):
            w = f"roles.actions[{i}] {a.get('label')!r}"
            check_evidence(w, a, repo)
            extra = set((a.get("allow") or {})) - role_ids
            if extra: E(f"{w}: unknown role ids {sorted(extra)}")
            if role_ids - set(a.get("allow") or {}): W(f"{w}: no value for roles {sorted(role_ids - set(a.get('allow') or {}))} (shown as unknown)")

    x = on(d, "roles")
    if x:
        if x.get("gate"): check_chart("roles.gate", x["gate"], repo); check_points("roles.gate", x["gate"])
        else: W("roles: add `gate`, the flowchart one request passes through (logged in? may see this? may write?), so the rules read as a picture before the matrix")

    x = on(d, "process")
    if x:
        items = x.get("items") or []
        if not items: E("process.items: at least one business flowchart")
        gate = (on(d, "roles") or {}).get("gate")
        for f in items:
            w = f"process {f.get('id') or f.get('title')!r}"
            if not f.get("title"): E(f"{w}: title is required")
            check_chart(w, f, repo); check_points(w, f)
            check_trace(w, f, items, gate, repo)
        check_links(items, gate, ((d.get("coverage") or {}).get("found") or {}).get("mechanisms") or [])
        ids = {f.get("id") for f in items}
        check_groups("process", [f for f in items if f.get("parent") not in ids])
        if items and not any(n.get("kind") == "decision" for f in items for n in f.get("nodes") or []):
            W("process: no decision box anywhere; business rules usually branch (who saves it, approved or not)")

    x = on(d, "system")
    if x:
        lanes = x.get("lanes") or []
        for n in x.get("nodes", []):
            w = f"system.nodes {n.get('id')!r}"
            if n.get("id") in node_ids: E(f"{w}: duplicate id")
            node_ids.add(n.get("id"))
            if n.get("lane") not in lanes: E(f"{w}: lane {n.get('lane')!r} not in system.lanes")
            if not n.get("desc"): E(f"{w}: desc is required")
            check_evidence(w, n, repo)
            too_long(w + ".label", n.get("label"), 26, wide=True)
        for e in x.get("edges", []):
            for side in ("from", "to"):
                if e.get(side) not in node_ids: E(f"system.edges {e.get('from')}>{e.get('to')}: unknown node {e.get(side)!r}")
            too_long(f"system.edges {e.get('from')}>{e.get('to')} label", e.get("label"), 14, wide=True)
        if len(node_ids) > 12: W(f"system: {len(node_ids)} nodes on one map. Group small ones into one node and explain the parts in its desc, so the map stays readable")
        if len(lanes) > 6: W(f"system: {len(lanes)} lanes; 3 to 5 reads best")
        grid = x.get("grid")
        if grid is not None:
            cells = [c for r in grid if isinstance(r, list) for c in r if c]
            if not isinstance(grid, list) or not all(isinstance(r, list) for r in grid): E("system.grid: a list of rows, each a list of lane names or null")
            for ln in lanes:
                if cells.count(ln) != 1: E(f"system.grid: lane {ln!r} must appear exactly once (it appears {cells.count(ln)} times)")
            for c in cells:
                if c not in lanes: E(f"system.grid: {c!r} is not in system.lanes")
        else:
            col = {ln: i for i, ln in enumerate(lanes)}
            lane_of = {n.get("id"): col.get(n.get("lane"), 0) for n in x.get("nodes", [])}
            far = sum(1 for e in x.get("edges", []) if abs(lane_of.get(e.get("from"), 0) - lane_of.get(e.get("to"), 0)) > 1)
            if far >= 3: W(f"system: {far} edges skip over a lane in one left-to-right row; each is routed around the lane between and they bunch up. Set system.grid to put the lanes on two rows so connected lanes sit side by side or one above the other")
        for ln in lanes:
            k = sum(1 for n in x.get("nodes", []) if n.get("lane") == ln)
            if k > 4: W(f"system: lane {ln!r} has {k} nodes; past 4 the lines between lanes get hard to follow. Fold some into one node or move them to a neighbouring lane")
        if not any(n.get("key") for n in x.get("nodes", [])): W("system: mark the 1 to 3 nodes that matter most with `key: true`")

    x = on(d, "flows")
    if x:
        if not node_ids: E("flows needs system.nodes: every step moves between two system nodes")
        items = x.get("items") or []
        if not items: E("flows.items: at least one flow")
        if len(items) > 6: W(f"flows: {len(items)} flows stacked on one screen. Keep the 3 to 6 that each show a different mechanism; a plain read or CRUD call belongs in api")
        for f in items:
            w = f"flows {f.get('id') or f.get('title')!r}"
            if not f.get("example"): E(f"{w}: `example` is required: one named person doing one concrete thing")
            steps = f.get("steps") or []
            if len(steps) < 3: W(f"{w}: only {len(steps)} steps")
            if len(steps) > 10: W(f"{w}: {len(steps)} steps; split it into two flows instead of dropping steps")
            if not any(s.get("payload") for s in steps): W(f"{w}: show at least one `payload` with example values")
            reached = set()
            for i, s in enumerate(steps):
                if i and s.get("from") not in reached | role_ids:  # a person may step in on their own: a hand-off
                    W(f"{w} step {i + 1}: starts at {s.get('from')!r}, which no earlier step reached. Add the hop that gets there, or the node floats unconnected on the flow map")
                reached |= {s.get("from"), s.get("to")}
                for side in ("from", "to"):
                    if s.get(side) not in node_ids | role_ids: E(f"{w} step {i + 1}: unknown participant {s.get(side)!r} (a system node id or a roles id)")
                if re.match(r"(GET|POST|PUT|PATCH|DELETE)\b", s.get("label") or ""): W(f"{w} step {i + 1}: label {s.get('label')!r} is an HTTP call. Name what happens in plain words and put the method and path in `detail`")
                if not s.get("detail"): E(f"{w} step {i + 1}: detail is required")
                too_long(f"{w} step {i + 1} label", s.get("label"), 34, wide=True)
                check_evidence(f"{w} step {i + 1}", s, repo)

    x = on(d, "screens")
    if x:
        ids = {s.get("id") for s in x.get("items", [])}
        shown["screens"] = len([s for s in x.get("items", []) if not s.get("group")])
        for s in x.get("items", []):
            w = f"screens {s.get('id')!r}"
            if s.get("parent") and s["parent"] not in ids: E(f"{w}: unknown parent {s['parent']!r}")
            bad = set(s.get("roles") or []) - role_ids
            if bad: E(f"{w}: unknown role ids {sorted(bad)}")
            if s.get("group"): continue  # a grouping node needs only a label
            if s.get("public") and s.get("roles"): E(f"{w}: specify public access or restricted roles, not both")
            if not s.get("desc"): E(f"{w}: desc is required")
            if not s.get("blocks"): W(f"{w}: add `blocks` (the parts of the screen, top to bottom) so the preview shows a layout")
            check_evidence(w, s, repo)

    x = on(d, "data")
    if x:
        for c in x.get("clusters", []):
            if len(c.get("tables", [])) > 7: W(f"data cluster {c.get('label')!r}: {len(c['tables'])} tables; split the cluster by sub-topic (do not drop tables)")
            if not c.get("desc"): E(f"data cluster {c.get('label')!r}: desc is required")
            for tb in c.get("tables", []):
                w = f"data table {tb.get('name')!r}"
                if tb.get("name") in tables: E(f"{w}: duplicate")
                tables[tb.get("name")] = {col.get("name") for col in tb.get("columns", [])}
                if not tb.get("label") or not tb.get("desc"): E(f"{w}: label (plain-language name) and desc are required")
                if not tb.get("columns"): E(f"{w}: columns are required")
                if not tb.get("sample"): W(f"{w}: add `sample`, one realistic row")
                check_sample(w, tb)
                check_evidence(w, tb, repo)
                for col in tb.get("columns", []):
                    if not col.get("desc"): E(f"{w}.{col.get('name')}: desc is required. If the name is cryptic, guess from how the code uses it and set inferred: true")
                    if col.get("evidence"): check_evidence(f"{w}.{col.get('name')}", col, repo)
        shown["tables"] = len(tables)
        for c in x.get("clusters", []):
            for tb in c.get("tables", []):
                for col in tb.get("columns", []):
                    fk = col.get("fk")
                    if fk:
                        rt, _, rc = fk.partition(".")
                        if rt not in tables: W(f"data {tb['name']}.{col['name']}: fk target table {rt!r} is not in the atlas")
                        elif rc and rc not in tables[rt]: E(f"data {tb['name']}.{col['name']}: fk target column {fk!r} does not exist")
        for r in x.get("relations", []):
            for side in ("from", "to"):
                if r.get(side) not in tables: E(f"data.relations {r.get('from')}>{r.get('to')}: unknown table {r.get(side)!r}")
            if not r.get("kind"): E(f"data.relations {r.get('from')}>{r.get('to')}: kind (1:N, N:1, 1:1, N:M) is required")
            if r.get("evidence"): check_evidence(f"data.relations {r.get('from')}>{r.get('to')}", r, repo)

    x = on(d, "states")
    if x:
        shown["stateMachines"] = len(x.get("items", []))
        check_groups("states", x.get("items", []))
        for mc in x.get("items", []):
            w = f"states {mc.get('entity') or mc.get('id')!r}"
            ids = {s.get("id") for s in mc.get("states", [])}
            if mc.get("initial") not in ids: E(f"{w}: initial {mc.get('initial')!r} is not a state")
            if len(ids) > 9: W(f"{w}: {len(ids)} states; split into two machines (for example main path and exception path)")
            reach = {mc.get("initial")}
            for _ in ids:
                reach |= {t.get("to") for t in mc.get("transitions", []) if t.get("from") in reach}
            if ids - reach: W(f"{w}: states never reached from initial: {sorted(ids - reach)}")
            for s in mc.get("states", []):
                if not s.get("desc"): E(f"{w} state {s.get('id')}: desc is required")
            for t in mc.get("transitions", []):
                tw = f"{w} {t.get('from')}>{t.get('to')}"
                for side in ("from", "to"):
                    if t.get(side) not in ids: E(f"{tw}: unknown state {t.get(side)!r}")
                if not t.get("trigger"): E(f"{tw}: trigger is required")
                too_long(tw + " trigger", t.get("trigger"), 14, wide=True)
                check_evidence(tw, t, repo)

    x = on(d, "api")
    if x:
        shown["endpoints"] = len(x.get("items", []))
        for a in x.get("items", []):
            w = f"api {a.get('method')} {a.get('path')}"
            if not a.get("desc"): E(f"{w}: desc is required")
            bad = set(a.get("roles") or []) - role_ids
            if bad: E(f"{w}: unknown role ids {sorted(bad)}")
            check_evidence(w, a, repo)

    x = on(d, "codemap")
    if x:
        for f in x.get("tree", []):
            if not f.get("path") or not os.path.exists(os.path.join(repo, f["path"])): E(f"codemap.tree: path not in repo: {f.get('path')!r}")
        for tk in x.get("tasks", []):
            for p in tk.get("open", []):
                if not p or not os.path.exists(os.path.join(repo, p)): E(f"codemap.tasks {tk.get('want')!r}: path not in repo: {p!r}")

    x = on(d, "pitfalls")
    if x:
        if not x.get("items"): E("pitfalls.items: list what would surprise or bite a newcomer, or skip the section with the reason you found none")
        if len(x.get("items", [])) > 6 and not any(pt.get("key") for pt in x["items"]): W("pitfalls: mark the 2 or 3 a newcomer must know first with `key: true` and list them first; a long flat list reads as a wall")
        for i, pt in enumerate(x.get("items", [])):
            w = f"pitfalls[{i}] {pt.get('title')!r}"
            if not pt.get("title") or not pt.get("what"): E(f"{w}: title and what are required")
            if pt.get("checked") not in ("reproduced", "read"): E(f"{w}: checked must be reproduced or read")
            too_long(w + ".what", pt.get("what"), 220)
            too_long(w + ".impact", pt.get("impact"), 160)
            if pt.get("inferred") and not pt.get("evidence"): E(f"{w}: even a suspected pitfall needs evidence")
            check_evidence(w, pt, repo)

    x = on(d, "runbook")
    if x:
        for c in x.get("local", []):
            if c.get("status") not in (None, "ran", "failed", "unverified"): E(f"runbook.local {c.get('cmd')!r}: status must be ran, failed or unverified")
            if c.get("status") in ("ran", "failed") and not (c.get("note") or "").strip():
                E(f"runbook.local {c.get('cmd')!r}: record the outcome of this command in note or mark it unverified")
        for st in x.get("deploy", []):
            check_evidence(f"runbook.deploy {st.get('stage')!r}", st, repo)
        for e in x.get("env", []):
            if isinstance(e.get("required"), str): too_long(f"runbook.env {e.get('name')!r} required", e["required"], 20, wide=True)
        if x.get("local") and not any(c.get("status") in ("ran", "failed") for c in x["local"]):
            W("runbook.local: no command was actually tried. Run the cheap, side-effect-free ones (help, tests) and record status, or the page hands a newcomer unverified instructions")

    x = on(d, "quiz")
    if x is not None:
        qs = x.get("items", [])
        if not qs: E("quiz: give a real question or skip the section")
        if len(qs) > 20: E(f"quiz: {len(qs)} questions; keep it to 20 or fewer")
        names = {w.strip() for g in (d.get("glossary") or {}).get("items", []) for w in str(g.get("term", "")).split(",")}
        for i, q in enumerate(qs):
            hits = sorted({m.group(0) for t in [q.get("q", "")] + list(q.get("choices") or []) for m in CODEISH.finditer(str(t))} - names)
            if hits: W(f"quiz[{i}]: reads like code ({', '.join(hits[:4])}); ask about the domain in words a planner would use")
        known = set(SECTIONS) | {e.get("id") for e in d.get("extra", [])}
        for i, q in enumerate(qs):
            ch = q.get("choices") or []
            if type(q.get("answer")) is not int or not 0 <= q["answer"] < len(ch): E(f"quiz[{i}]: answer must be an index into choices")
            if len(ch) < 3: W(f"quiz[{i}]: give 3 or 4 choices")
            if not q.get("why"): E(f"quiz[{i}]: why is required")
            if q.get("section") and q["section"] not in known: E(f"quiz[{i}]: unknown section {q['section']!r}")

    for i, tk in enumerate(t if isinstance(t, list) else []):
        if tk.get("evidence"): check_evidence(f"takeaways[{i}]", tk, repo)
        if tk.get("section") and tk["section"] not in set(SECTIONS) | {e.get("id") for e in d.get("extra", [])}:
            E(f"takeaways[{i}]: unknown section {tk['section']!r}")

    check_coverage(d, repo)

    raw = json.dumps(d, ensure_ascii=False)
    hit = SECRET.search(raw)
    if hit: E(f"looks like a secret value: {hit.group(0)[:12]}... Write variable names only, never values")

    g = c = 0
    stack = [d]
    while stack:
        o = stack.pop()
        if isinstance(o, list): stack.extend(o)
        elif isinstance(o, dict):
            if o.get("inferred") is True: g += 1
            elif o.get("evidence"): c += 1
            stack.extend(o.values())
    if g + c and g / (g + c) > 0.5: W(f"{g} of {g + c} marked items are guesses. Read more code before guessing this much")
    check_parens(d)
    check_identifiers(d, repo)
    check_audit(d, repo)
    return shown, g, c


FINAL = False  # set by --final: the page may only be written once every unit has passed the audit


def check_audit(d, repo):
    """The full audit (references/audit.md) passes units, not pages: each unit's content is hashed when an
    independent reader passes it, and an edit afterwards makes it stale. A unit nobody passed at its current
    content may hold a wrong claim, so a final build refuses while one is left."""
    import audit
    us = audit.units(d)
    led = audit.ledger(d)
    if led and not audit.source_matches(d, repo):
        (E if FINAL else W)("audit source changed or missing. Run audit.py slice again against the current repo")
        led = {}
    left = [u["uid"] for u in us if led.get(u["uid"]) != u["hash"]]
    if not left: return
    changed = [x for x in left if x in led]
    msg = (f"{len(left)} of {len(us)} units have not passed the full audit at their current content "
           f"({len(changed)} changed since they passed), e.g. {left[:4]}. Run scripts/audit.py slice and the rounds in references/audit.md")
    (E if FINAL else W)(msg)


def sample_claims(d, n, seed):
    """Confirmed claims drawn at random, every section represented, for an optional spot check.
    The build checks that cited lines exist, not that they say what the claim says; a sample read against the code does."""
    import random
    found = []
    def walk(o, path):
        if isinstance(o, dict):
            if o.get("evidence") and not o.get("inferred"):
                text = {k: v for k, v in o.items() if isinstance(v, str) and k not in ("id", "kind", "tone", "see")}
                if text: found.append({"at": path, "text": text, "evidence": o["evidence"]})
            for k, v in o.items():
                if not k.startswith("_"): walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o): walk(v, f"{path}[{i}]")
    walk(d, "atlas")
    by = {}
    for c in found: by.setdefault(c["at"].split(".")[1].split("[")[0], []).append(c)
    rnd = random.Random(seed)
    out = []
    for sec in sorted(by):
        out += rnd.sample(by[sec], min(len(by[sec]), max(1, round(n * len(by[sec]) / len(found)))))
    return out


def find_chrome():
    cands = [os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             shutil.which("google-chrome"), shutil.which("google-chrome-stable"), shutil.which("chromium"), shutil.which("chromium-browser")]
    return next((c for c in cands if c and os.path.exists(c)), None)


def chrome(args, timeout=60):
    with tempfile.TemporaryDirectory() as prof:
        return subprocess.run([find_chrome(), "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                               f"--user-data-dir={prof}", "--virtual-time-budget=4000"] + args,
                              capture_output=True, text=True, timeout=timeout)


def shot_plan(sections, tabs, selected):
    """Keep the full build's numbering when recapturing a few sections."""
    if not selected or "top" in selected:
        yield "00-top.png", "only=top"
    for i, sid in enumerate(sections, 1):
        if selected and sid not in selected: continue
        count = max(1, tabs.get(sid, 1))
        for t in range(count):
            suffix = f"-tab{t + 1}" if count > 1 else ""
            yield f"{i:02d}-{sid}{suffix}.png", f"only={sid}&tab={t}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("atlas")
    ap.add_argument("--repo", required=True, help="repo root; evidence paths are checked against it")
    ap.add_argument("--out", required=True, help="output .html")
    ap.add_argument("--shots", help="directory for one PNG per section (needs Chrome)")
    ap.add_argument("--sections", nargs="+", help="with --shots, only capture these section ids, e.g. top process states")
    ap.add_argument("--sample", type=int, metavar="N", help="also write about N confirmed claims, drawn at random, to ATLAS.sample.json (beside the atlas, outside the repo) for the spot check")
    ap.add_argument("--seed", type=int, default=0, help="seed for --sample; change it for a second round")
    ap.add_argument("--final", action="store_true", help="refuse to write the page unless every unit has passed the full audit at its current content")
    a = ap.parse_args()
    if a.sections and not a.shots: ap.error("--sections requires --shots")
    global FINAL
    FINAL = a.final

    try:
        with open(a.atlas, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as ex:
        print(f"ERROR cannot read {a.atlas}: {ex}"); return 1
    d = unplaced(d)
    try:
        shown, g, c = validate(d, a.repo)
    except (AttributeError, TypeError, KeyError) as ex:
        E(f"wrong shape somewhere (expected the structure in references/schema.md): {ex!r}")
        shown, g, c = {}, 0, 0
    for w in warns: print("WARN ", w)
    for e in errors: print("ERROR", e)
    if errors:
        print(f"\n{len(errors)} errors, {len(warns)} warnings. Nothing written. Fix the atlas and run again."); return 1

    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    place(d)
    m = d["meta"]
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
    html = (html.replace("__ATLAS_LANG__", m.get("lang", "ko"))
                .replace("__ATLAS_TITLE__", esc(f"{m['project']} | onboarding"))
                .replace("__ATLAS_DATA__", json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")))
    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"\nwrote {out} ({os.path.getsize(out) // 1024} KB)")
    if a.sample:
        picked = sample_claims(d, a.sample, a.seed)
        spot = os.path.splitext(os.path.abspath(a.atlas))[0] + ".sample.json"
        with open(spot, "w", encoding="utf-8") as f:
            json.dump(picked, f, ensure_ascii=False, indent=1)
        print(f"sample: {len(picked)} confirmed claims in {spot} (seed {a.seed}); spot checks do not count towards the full audit")
    print("shown: " + ", ".join(f"{k}={v}" for k, v in shown.items()) + f" | evidenced non-inferred items={c} inferred={g} | warnings={len(warns)}")

    if not find_chrome():
        print("RENDER CHECK SKIPPED: Chrome not found (set CHROME=/path). Open the file and click through it by hand."); return 0
    r = chrome(["--dump-dom", "file://" + out])
    state = re.search(r'data-atlas="([^"]*)"', r.stdout)
    if not state or state.group(1) != "ok":
        print("ERROR render failed in Chrome:", state.group(1) if state else (r.stderr.strip()[-300:] or "no data-atlas marker")); return 1
    sections = re.search(r'data-sections="([^"]*)"', r.stdout).group(1).split(",")
    print(f"render ok: {len(sections)} sections: {' '.join(sections)}")
    if a.shots:
        shots = os.path.abspath(a.shots)
        os.makedirs(shots, exist_ok=True)
        tabs = {"process": len((on(d, "process") or {}).get("items", [])), "states": len((on(d, "states") or {}).get("items", [])),
                "data": len((on(d, "data") or {}).get("clusters", []))}
        missing = set(a.sections or []) - set(sections) - {"top"}
        if missing: ap.error(f"unknown or skipped sections: {sorted(missing)}")
        plan = list(shot_plan(sections, tabs, a.sections))
        for name, query in plan:
            url = f"file://{out}?{query}"
            h = re.search(r'data-h="(\d+)"', chrome(["--window-size=1280,900", "--dump-dom", url]).stdout)
            height = min(7000, max(500, int(h.group(1)) + 20)) if h else 1700
            with tempfile.TemporaryDirectory(dir=shots) as stage:
                dest = os.path.join(stage, name)
                r = chrome([f"--screenshot={dest}", f"--window-size=1280,{height}", url])
                if r.returncode or not os.path.isfile(dest):
                    print("ERROR screenshot failed:", name); return 1
                os.replace(dest, os.path.join(shots, name))
        print(f"screenshots: {len(plan)} PNGs in {shots}/ (other files kept)")
        print("first build: look at each one. After a fix: look at the sections you changed.")
        print("not captured: drawers, the folded flow map player, quiz after question 1, dark theme, phone width (diagrams scroll sideways there).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
