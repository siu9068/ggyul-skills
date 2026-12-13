#!/usr/bin/env python3
"""Full audit of an atlas, unit by unit, until no unit holds a wrong or important claim.

Every claim in the atlas belongs to one unit: a chart, a state machine, an API row, a table, a
glossary term, a section's key sentence. Each unit is hashed. A unit counts as audited only while
its content is the content an independent reader checked and passed; any later edit makes it stale.
`build.py --final` refuses to write the page while any unit is stale.

  python3 audit.py slice  ATLAS DIR --repo REPO [--all] [--max-units 25] [--max-kb 40]
      Write the units still to audit (all, or those not passed at their current content) to
      DIR/slice-NN.json, with DIR/manifest.json and the auditor brief DIR/BRIEF.md.
  python3 audit.py blocking DIR [--per 12]
      Collect high-risk or disputed blocking findings from DIR/res-*.json into
      DIR/verify-NN.json batches, with the verifier brief DIR/VERIFY.md.
  python3 audit.py tally  ATLAS DIR --repo REPO --by WHO
      Read results and verdicts, record the units that passed at their current content in ATLAS
      coverage.audit.ledger, append
      the round to coverage.audit.rounds, and write DIR/fix-NN.json (confirmed findings with their
      units) for the fixers, with the fixer brief DIR/FIX.md.
  python3 audit.py apply  ATLAS PATCH.json [...]
      Replace units by uid with the payloads fixers wrote ({"uid": payload, ...}).
  python3 audit.py status ATLAS --repo REPO
      Count units passed, stale and never audited.
"""
import argparse, glob, hashlib, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "references")
ORDER = ["meta", "takeaways", "purpose", "system", "process", "flows", "screens", "roles", "data", "states",
         "api", "pitfalls", "codemap", "runbook", "glossary", "quiz", "unknowns", "extra"]
SEVERE = ("high", "medium")


def strip(o):
    """The content a reader checks: computed layout (keys starting with _) is not a claim."""
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items() if not k.startswith("_")}
    if isinstance(o, list): return [strip(v) for v in o]
    return o


def digest(o):
    return hashlib.sha1(json.dumps(strip(o), ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def is_rows(v):
    return isinstance(v, list) and v and all(isinstance(x, dict) for x in v)


def name_of(sec, field, x, i):
    if sec == "api": return f"{x.get('server') or ''} {x.get('method')} {x.get('path')} {x.get('group') or ''}".strip()
    if field == "relations": return f"{x.get('from')}>{x.get('to')}"
    for k in ("id", "term", "name", "path", "label", "title", "q"):
        if isinstance(x.get(k), str) and x[k]: return x[k][:60]
    return str(i)


def units(d):
    """[{uid, path, kind, payload}]: kind "obj" is the object at path, "head" the plain fields of the dict at path."""
    out, seen = [], {}
    def add(uid, path, kind, payload):
        n = seen.get(uid, 0); seen[uid] = n + 1
        out.append({"uid": uid if not n else f"{uid}#{n}", "path": path, "kind": kind, "payload": payload})
    def rows(sec, field, lst, path):
        for i, x in enumerate(lst):
            if sec == "data" and field == "clusters":
                add(f"data/cluster/{x.get('id') or i}", path + [i], "head", head(x))
                for j, t in enumerate(x.get("tables") or []):
                    add(f"data/table/{t.get('name') or j}", path + [i, "tables", j], "obj", t)
            else:
                add(f"{sec}/{field + '/' if field else ''}{name_of(sec, field, x, i)}", path + [i], "obj", x)
    def head(o):
        return {k: v for k, v in o.items() if not is_rows(v) and not isinstance(v, dict) and not k.startswith("_")}
    for sec in ORDER + [k for k in d if k not in ORDER and k != "coverage"]:
        v = d.get(sec)
        if v is None or sec == "coverage": continue
        if is_rows(v): rows(sec, "", v, [sec]); continue
        if not isinstance(v, dict): add(sec, [sec], "obj", v); continue
        if v.get("skip") or sec == "meta": add(sec, [sec], "obj", v); continue
        h = head(v)
        if h: add(f"{sec}/head", [sec], "head", h)
        for k, x in v.items():
            if is_rows(x): rows(sec, "" if k == "items" else k, x, [sec, k])
            elif isinstance(x, dict): add(f"{sec}/{k}", [sec, k], "obj", x)
    survey = {k: v for k, v in d.get("coverage", {}).items() if k != "audit"}
    if survey: add("coverage", ["coverage"], "survey", survey)
    for u in out: u["hash"] = digest(u["payload"])
    return out


def ledger(d):
    return ((d.get("coverage") or {}).get("audit") or {}).get("ledger") or {}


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
    except (FileNotFoundError, subprocess.CalledProcessError):
        entries, changed = {}, []
        for root, dirs, names in os.walk(repo):
            dirs[:] = [n for n in dirs if n not in (".git", "node_modules", ".venv", "__pycache__")]
            changed.extend(os.path.relpath(os.path.join(root, n), repo) for n in names)
    # An earlier output may already be tracked. Inspect HTML even when clean.
    for name in set(changed) | {p for p in entries if p.endswith(".html")}:
        path = os.path.join(repo, name)
        entries.pop(name, None)
        base = os.path.basename(name)
        if base == ".env" or (base.startswith(".env.") and not base.endswith((".example", ".template", ".sample", ".dist"))):
            continue
        if os.path.islink(path):
            entries[name] = "link " + os.readlink(path)
        elif os.path.isfile(path):
            h = hashlib.sha256()
            with open(path, "rb") as f:
                first = f.read(65536)
                if name.endswith(".html") and b'<script id="atlas-data" type="application/json">{' in first: continue
                h.update(first)
                for chunk in iter(lambda: f.read(1048576), b""): h.update(chunk)
            entries[name] = h.hexdigest()
    return hashlib.sha256(json.dumps([d.get("meta", {}).get("commit"), entries], sort_keys=True).encode()).hexdigest()


def source_matches(d, repo):
    saved = (d.get("coverage", {}).get("audit") or {}).get("source")
    return bool(saved) and saved == source_id(d, repo)


def stale(d):
    """Units whose current content was never passed by an auditor."""
    led = ledger(d)
    return [u for u in units(d) if led.get(u["uid"]) != u["hash"]]


def load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)


def dump(o, p):
    with open(p, "w", encoding="utf-8") as f: json.dump(o, f, ensure_ascii=False, indent=1)


def brief(dirp, name, **fill):
    with open(os.path.join(REF, name), encoding="utf-8") as f: text = f.read()
    for k, v in fill.items(): text = text.replace("{" + k + "}", v)
    with open(os.path.join(dirp, name.replace("audit-", "").replace(".md", "").upper() + ".md"), "w", encoding="utf-8") as f: f.write(text)


def cmd_slice(a):
    d = load(a.atlas)
    if os.path.exists(a.dir) and (not os.path.isdir(a.dir) or os.listdir(a.dir)):
        raise SystemExit(f"{a.dir} is not empty. Use a fresh directory for this round.")
    source = source_id(d, a.repo)
    prior = (d.get("coverage", {}).get("audit") or {}).get("source")
    todo = units(d) if a.all or source != prior else stale(d)
    os.makedirs(a.dir, exist_ok=True)
    slices, cur, size, sec = [], [], 0, None
    for u in todo:
        s = len(json.dumps(u["payload"], ensure_ascii=False).encode())
        top = u["uid"].split("/")[0]
        # a slice keeps to one section once it is half full, so an auditor reads related units together
        if cur and (len(cur) >= a.max_units or size + s > a.max_kb * 1024 or (top != sec and len(cur) >= a.max_units // 2)):
            slices.append(cur); cur, size = [], 0
        cur.append(u); size += s; sec = top
    if cur: slices.append(cur)
    man = {"atlas": os.path.abspath(a.atlas), "source": source, "units": {}, "slices": {}}
    for i, sl in enumerate(slices):
        name = f"slice-{i + 1:02d}"
        dump({"slice": name, "units": [{"uid": u["uid"], "hash": u["hash"], "payload": u["payload"]} for u in sl]},
             os.path.join(a.dir, name + ".json"))
        man["slices"][name] = [u["uid"] for u in sl]
        for u in sl: man["units"][u["uid"]] = u["hash"]
    dump(man, os.path.join(a.dir, "manifest.json"))
    for name in ("audit-brief.md", "audit-verify.md", "audit-fix.md"):
        brief(a.dir, name, DIR=os.path.abspath(a.dir), REPO=os.path.abspath(a.repo or "."))
    total = len(units(d))
    print(f"{len(todo)} of {total} units to audit in {len(slices)} slices in {a.dir}. Give each slice-NN.json with BRIEF.md to its own auditor, all in parallel.")


def results(dirp, man):
    out, checked = [], set()
    for p in sorted(glob.glob(os.path.join(dirp, "res-slice-*.json"))):
        r = load(p); name = os.path.basename(p)[4:-5]
        if (not isinstance(r, dict) or r.get("slice") != name or name not in man["slices"]
                or not isinstance(r.get("checked"), str) or not r["checked"].strip()
                or not all(isinstance(r.get(k), list) for k in ("findings", "checked_uids", "not_checked_uids"))):
            raise SystemExit(f"{p}: invalid audit result. Follow BRIEF.md.")
        ids = r["checked_uids"] + r["not_checked_uids"]
        if not all(isinstance(x, str) for x in ids) or sorted(ids) != sorted(man["slices"][name]):
            raise SystemExit(f"{p}: list every uid in this slice exactly once, checked or not checked")
        checked.update(r["checked_uids"])
        for i, f in enumerate(r["findings"]):
            if (not isinstance(f, dict) or f.get("uid") not in r["checked_uids"]
                    or f.get("grade") not in ("WRONG", "PARTIAL", "MISSING", "BAD_EVIDENCE")
                    or f.get("severity") not in ("high", "medium", "low")):
                raise SystemExit(f"{p}: finding {i} needs a checked uid in this slice, grade and severity")
            out.append(dict(f, key=f"{name}#{i}", slice=name))
    return out, checked


def blocks(f):
    return f.get("grade") == "WRONG" or f.get("severity") in SEVERE


def needs_review(f):
    return blocks(f) and (f.get("severity") == "high" or f.get("needs_review") is True)


def cmd_blocking(a):
    fs, _ = results(a.dir, load(os.path.join(a.dir, "manifest.json")))
    bl = [f for f in fs if needs_review(f)]
    for old in glob.glob(os.path.join(a.dir, "verify-*.json")): os.remove(old)
    n = 0
    for i in range(0, len(bl), a.per):
        n += 1; dump(bl[i:i + a.per], os.path.join(a.dir, f"verify-{n:02d}.json"))
    brief(a.dir, "audit-verify.md", DIR=os.path.abspath(a.dir))
    print(f"{len(bl)} findings requiring independent verification in {n} batches. Give each verify-NN.json with VERIFY.md to its own verifier, in parallel.")


def cmd_tally(a):
    d = load(a.atlas); man = load(os.path.join(a.dir, "manifest.json"))
    if man.get("source") != source_id(d, a.repo):
        raise SystemExit("Source changed during audit. Start a fresh round with slice.")
    fs, checked = results(a.dir, man)
    keys = {f["key"] for f in fs if blocks(f)}
    verdict = {}
    for p in glob.glob(os.path.join(a.dir, "ver-*.json")):
        for v in load(p):
            if (not isinstance(v, dict) or v.get("key") not in keys or v["key"] in verdict
                    or v.get("verdict") not in ("CONFIRMED", "REJECTED")
                    or v.get("severity") not in (None, "high", "medium", "low")
                    or not isinstance(v.get("note"), str) or not v["note"].strip()
                    or not isinstance(v.get("evidence"), list) or not v["evidence"]
                    or not all(isinstance(e, str) and e.strip() for e in v["evidence"])):
                raise SystemExit(f"{p}: invalid or duplicate verdict. Include a note and evidence per VERIFY.md.")
            verdict[v["key"]] = v
    pending = [f["key"] for f in fs if needs_review(f) and f["key"] not in verdict]
    if pending:
        raise SystemExit(f"Missing independent verification for {pending[:5]}. Run blocking and follow VERIFY.md.")
    open_by, conf = {}, []
    for f in fs:
        if not blocks(f): continue
        v = verdict.get(f["key"]) or {}
        if v.get("verdict") == "REJECTED": continue
        f = dict(f, verdict=v.get("verdict", "DIRECT_FIX"), note=v.get("note"),
                 **{k: v[k] for k in ("severity", "fix") if v.get(k)})  # the verifier's reading wins
        if not blocks(f): continue
        conf.append(f); open_by.setdefault(f.get("uid"), []).append(f)
    now = {u["uid"]: u for u in units(d)}
    cov = d.setdefault("coverage", {}); au = cov.setdefault("audit", {})
    led = dict(ledger(d)) if au.get("source") == man["source"] else {}
    au["source"] = man["source"]
    passed = 0
    for uid, h in man["units"].items():
        led.pop(uid, None)
        if uid in checked and uid not in open_by and uid in now and now[uid]["hash"] == h:
            led[uid] = h; passed += 1
    grades, sev = {}, {}
    for f in fs:
        grades[f.get("grade")] = grades.get(f.get("grade"), 0) + 1
        sev[f.get("severity")] = sev.get(f.get("severity"), 0) + 1
    rnd = {"round": len(au.get("rounds") or []) + 1, "by": a.by, "units": len(checked), "slices": len(man["slices"]),
           "findings": grades, "severity": sev,
           "blocking": sum(1 for f in fs if blocks(f)), "rejected": sum(1 for f in fs if blocks(f) and verdict.get(f["key"], {}).get("verdict") == "REJECTED"),
           "to_fix": len(conf), "passed": passed}
    au.setdefault("rounds", []).append(rnd); au["ledger"] = led; au.setdefault("by", a.by)
    dump(d, a.atlas)
    for old in glob.glob(os.path.join(a.dir, "fix-*.json")): os.remove(old)
    groups = {}
    for f in conf: groups.setdefault(f["slice"], []).append(f)
    for i, (sl, fl) in enumerate(sorted(groups.items())):
        uids = sorted({f.get("uid") for f in fl if f.get("uid") in now})
        dump({"findings": fl, "units": {u: now[u]["payload"] for u in uids},
              "low": [f for f in fs if f["slice"] == sl and not blocks(f)]}, os.path.join(a.dir, f"fix-{i + 1:02d}.json"))
    brief(a.dir, "audit-fix.md", DIR=os.path.abspath(a.dir))
    # causes that recur are a method that slipped: the sweep looks for them in the units that passed too
    by_cause = {}
    for f in conf: by_cause.setdefault(f.get("cause") or "other", []).append(f)
    rec = sorted(((c, fl) for c, fl in by_cause.items() if c != "other" and len(fl) >= 3), key=lambda x: -len(x[1]))
    text = "\n\n".join(f"### {c} ({len(fl)})\n" + "\n".join(
        f"- {f.get('uid')}: page says {f.get('claim', '')[:200]!r}; code: {f.get('code', '')[:300]!r} ({', '.join((f.get('evidence') or [])[:2])})"
        for f in fl[:4]) for c, fl in rec)
    brief(a.dir, "audit-sweep.md", DIR=os.path.abspath(a.dir), ATLAS=os.path.abspath(a.atlas), SCRIPTS=HERE,
          REPO=os.path.abspath(a.repo or "."), CAUSES=text or "(none recurred this round)")
    print(json.dumps(rnd, ensure_ascii=False))
    if rec: print(f"recurring causes: {', '.join(f'{c} {len(fl)}' for c, fl in rec)}. Use {a.dir}/SWEEP.md to check other mentions of the affected rules while fixing them.")
    if len(checked) < len(man["units"]): print(f"{len(man['units']) - len(checked)} units unchecked or missing results.")
    left = len(stale(d))
    print(f"{len(conf)} findings to fix in {len(groups)} fix-NN.json; {left} units still to audit after this round.")


def setpath(d, path, val, kind):
    o = d
    for k in path[:-1]: o = o[k]
    if kind == "head":
        tgt = o[path[-1]]
        for k in [k for k in tgt if not is_rows(tgt[k]) and not isinstance(tgt[k], dict) and not k.startswith("_")]:
            if k not in val: del tgt[k]
        tgt.update(val)
    elif kind == "survey":
        o["coverage"] = dict(val, audit=o["coverage"].get("audit", {}))
    else: o[path[-1]] = val


def list_at(d, spec):
    """"+unknowns", "+pitfalls", "+data/relations": the list a new unit is appended to."""
    o = d
    for k in spec.split("/"):
        o = o[k]
    return o["items"] if isinstance(o, dict) else o


def cmd_apply(a):
    d = load(a.atlas); by = {u["uid"]: u for u in units(d)}; n = 0; bad = []
    for p in a.patches:
        for uid, val in load(p).items():
            if uid.startswith("+"):  # a unit the atlas lacked: appended, and audited next round like any change
                try:
                    list_at(d, uid[1:].split("#")[0]).append(val); n += 1
                except (KeyError, TypeError):
                    bad.append(uid)
                continue
            u = by.get(uid)
            if not u: bad.append(uid); continue
            setpath(d, u["path"], val, u["kind"]); n += 1
    dump(d, a.atlas)
    print(f"applied {n} units" + (f"; unknown uids skipped: {bad[:8]}" if bad else ""))
    return 1 if bad else 0


def cmd_status(a):
    d = load(a.atlas); us = units(d); led = ledger(d)
    if not source_matches(d, a.repo): led = {}
    ok = sum(1 for u in us if led.get(u["uid"]) == u["hash"]); never = sum(1 for u in us if u["uid"] not in led)
    print(f"{len(us)} units: {ok} passed at current content, {len(us) - ok - never} changed since they passed, {never} never passed")
    for r in ((d.get("coverage") or {}).get("audit") or {}).get("rounds") or []: print(json.dumps(r, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("slice"); s.add_argument("atlas"); s.add_argument("dir"); s.add_argument("--all", action="store_true")
    s.add_argument("--repo", required=True); s.add_argument("--max-units", type=int, default=25); s.add_argument("--max-kb", type=int, default=40)
    s = sp.add_parser("blocking"); s.add_argument("dir"); s.add_argument("--per", type=int, default=12)
    s = sp.add_parser("tally"); s.add_argument("atlas"); s.add_argument("dir"); s.add_argument("--by", required=True); s.add_argument("--repo", required=True)
    s = sp.add_parser("apply"); s.add_argument("atlas"); s.add_argument("patches", nargs="+")
    s = sp.add_parser("status"); s.add_argument("atlas"); s.add_argument("--repo", required=True)
    a = ap.parse_args()
    return {"slice": cmd_slice, "blocking": cmd_blocking, "tally": cmd_tally, "apply": cmd_apply, "status": cmd_status}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
