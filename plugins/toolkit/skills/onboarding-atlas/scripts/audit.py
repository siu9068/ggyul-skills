#!/usr/bin/env python3
"""Full audit of an atlas, unit by unit, until no unit holds a wrong or important claim.

Every claim in the atlas belongs to one unit: a chart, a state machine, an API row, a table, a
glossary term, a section's key sentence. Each unit is hashed. A unit counts as audited only while
its content is the content an independent reader checked and passed; any later edit makes it stale.
`build.py --final` refuses to write the page while any unit is stale.

  python3 audit.py slice  ATLAS DIR [--all] [--max-units 25] [--max-kb 40]
      Write the units still to audit (all, or those not passed at their current content) to
      DIR/slice-NN.json, with DIR/manifest.json and the auditor brief DIR/BRIEF.md.
  python3 audit.py blocking DIR [--per 12]
      Collect the findings that block (any WRONG, any high or medium) from DIR/res-*.json into
      DIR/verify-NN.json batches, with the verifier brief DIR/VERIFY.md.
  python3 audit.py tally  ATLAS DIR --by WHO
      Read results and verdicts, record the units that passed at their current content in ATLAS
      coverage.audit.ledger, append
      the round to coverage.audit.rounds, and write DIR/fix-NN.json (confirmed findings with their
      units) for the fixers, with the fixer brief DIR/FIX.md.
  python3 audit.py apply  ATLAS PATCH.json [...]
      Replace units by uid with the payloads fixers wrote ({"uid": payload, ...}).
  python3 audit.py status ATLAS
      Count units passed, stale and never audited.
"""
import argparse, glob, hashlib, json, os, sys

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
    if sec == "api": return f"{x.get('method')} {x.get('path')} {x.get('group') or ''}".strip()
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
    for u in out: u["hash"] = digest(u["payload"])
    return out


def ledger(d):
    return ((d.get("coverage") or {}).get("audit") or {}).get("ledger") or {}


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
    todo = units(d) if a.all else stale(d)
    os.makedirs(a.dir, exist_ok=True)
    for old in glob.glob(os.path.join(a.dir, "*.json")): os.remove(old)  # one round per directory state
    slices, cur, size, sec = [], [], 0, None
    for u in todo:
        s = len(json.dumps(u["payload"], ensure_ascii=False).encode())
        top = u["uid"].split("/")[0]
        # a slice keeps to one section once it is half full, so an auditor reads related units together
        if cur and (len(cur) >= a.max_units or size + s > a.max_kb * 1024 or (top != sec and len(cur) >= a.max_units // 2)):
            slices.append(cur); cur, size = [], 0
        cur.append(u); size += s; sec = top
    if cur: slices.append(cur)
    man = {"atlas": os.path.abspath(a.atlas), "units": {}, "slices": {}}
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


def findings(dirp):
    out = []
    for p in sorted(glob.glob(os.path.join(dirp, "res-slice-*.json"))):
        r = load(p); name = os.path.basename(p)[4:-5]
        for i, f in enumerate(r.get("findings") or []):
            out.append(dict(f, key=f"{name}#{i}", slice=name))
    return out


def blocks(f):
    return f.get("grade") == "WRONG" or f.get("severity") in SEVERE


def cmd_blocking(a):
    bl = [f for f in findings(a.dir) if blocks(f)]
    for old in glob.glob(os.path.join(a.dir, "verify-*.json")): os.remove(old)
    n = 0
    for i in range(0, len(bl), a.per):
        n += 1; dump(bl[i:i + a.per], os.path.join(a.dir, f"verify-{n:02d}.json"))
    brief(a.dir, "audit-verify.md", DIR=os.path.abspath(a.dir))
    print(f"{len(bl)} blocking findings in {n} batches. Give each verify-NN.json with VERIFY.md to its own verifier, in parallel.")


def cmd_tally(a):
    d = load(a.atlas); man = load(os.path.join(a.dir, "manifest.json"))
    fs = findings(a.dir)
    verdict = {}
    for p in glob.glob(os.path.join(a.dir, "ver-*.json")):
        for v in load(p): verdict[v["key"]] = v
    answered = {os.path.basename(p)[4:-5] for p in glob.glob(os.path.join(a.dir, "res-slice-*.json"))}
    unchecked = set()
    for p in glob.glob(os.path.join(a.dir, "res-slice-*.json")):
        unchecked |= set(load(p).get("not_checked_uids") or [])
    open_by, conf = {}, []
    for f in fs:
        if not blocks(f): continue
        v = verdict.get(f["key"]) or {}
        if v.get("verdict") == "REJECTED": continue
        f = dict(f, verdict=v.get("verdict", "UNVERIFIED"), note=v.get("note"),
                 **{k: v[k] for k in ("severity", "fix") if v.get(k)})  # the verifier's reading wins
        if not blocks(f): continue
        conf.append(f); open_by.setdefault(f.get("uid"), []).append(f)
    now = {u["uid"]: u for u in units(d)}
    led = dict(ledger(d)); passed = 0; missing = []
    for sl, uids in man["slices"].items():
        if sl not in answered: missing.append(sl); continue
        for uid in uids:
            h = man["units"][uid]
            if uid in open_by: led.pop(uid, None); continue  # a confirmed blocking finding withdraws an earlier pass
            if uid in unchecked: continue
            if uid in now and now[uid]["hash"] == h:  # passed at the content the auditor read
                led[uid] = h; passed += 1
    stray = [f for f in conf if f.get("uid") not in man["units"]]
    cov = d.setdefault("coverage", {}); au = cov.setdefault("audit", {})
    grades, sev = {}, {}
    for f in fs:
        grades[f.get("grade")] = grades.get(f.get("grade"), 0) + 1
        sev[f.get("severity")] = sev.get(f.get("severity"), 0) + 1
    rnd = {"round": len(au.get("rounds") or []) + 1, "by": a.by, "units": len(man["units"]), "slices": len(man["slices"]),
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
    if rec: print(f"recurring causes: {', '.join(f'{c} {len(fl)}' for c, fl in rec)}. Run the sweep in {a.dir}/SWEEP.md over the whole atlas before the next round.")
    if missing: print(f"no result for {len(missing)} slices: {missing[:6]}. Their units stay unaudited.")
    if stray: print(f"{len(stray)} blocking findings name no unit of this round, e.g. {stray[0].get('uid')!r}: fix them by hand.")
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
    ok = sum(1 for u in us if led.get(u["uid"]) == u["hash"]); never = sum(1 for u in us if u["uid"] not in led)
    print(f"{len(us)} units: {ok} passed at current content, {len(us) - ok - never} changed since they passed, {never} never passed")
    for r in ((d.get("coverage") or {}).get("audit") or {}).get("rounds") or []: print(json.dumps(r, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("slice"); s.add_argument("atlas"); s.add_argument("dir"); s.add_argument("--all", action="store_true")
    s.add_argument("--repo"); s.add_argument("--max-units", type=int, default=25); s.add_argument("--max-kb", type=int, default=40)
    s = sp.add_parser("blocking"); s.add_argument("dir"); s.add_argument("--per", type=int, default=12)
    s = sp.add_parser("tally"); s.add_argument("atlas"); s.add_argument("dir"); s.add_argument("--by", required=True); s.add_argument("--repo")
    s = sp.add_parser("apply"); s.add_argument("atlas"); s.add_argument("patches", nargs="+")
    s = sp.add_parser("status"); s.add_argument("atlas")
    a = ap.parse_args()
    return {"slice": cmd_slice, "blocking": cmd_blocking, "tally": cmd_tally, "apply": cmd_apply, "status": cmd_status}[a.cmd](a) or 0


if __name__ == "__main__":
    sys.exit(main())
