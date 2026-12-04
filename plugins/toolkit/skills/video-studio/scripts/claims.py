#!/usr/bin/env python3
"""Check a video's on-screen claims against the project that the video is about.

  python3 claims.py <videos/slug dir> [--project <repo root>] [--hf <dir> ...]
  python3 claims.py --self-test

Reads <dir>/claims.json:
  {"claims": [{"id": "c01", "text": {"ko": "게임 13종", "en": "13 games"},
               "source": "apps/ios/App/Games.swift", "evidence": "static let all = [",
               "note": "13 entries in the list"}],
   "allow": ["9:41"]}
A claim passes when its evidence string is in its source: a file path relative to --project (default:
the git root above <dir>), or "git:<rev>" checked against that commit's subject, body and diffstat, or "url:<https url>" (topic mode)
checked offline against <dir>/research.json: a fact with that url whose quote (the sentence copied
verbatim from the page) contains the evidence. The fact's text is a paraphrase and is not accepted.
Then every visible text node in the HyperFrames projects (hf*/index.html, hf*/compositions/*.html,
hf*/variables/*.json, media paths and the top-level "style" object skipped) that contains a digit must contain, or be contained in, some claim's text or an
"allow" entry. Numbers are where promo copy goes wrong most often, so they need a source.
Exit 1 when anything fails; one JSON report on stdout.
"""
import glob
import html.parser
import json
import os
import re
import subprocess
import sys

DIGIT = re.compile(r"\d")
MEDIA = re.compile(r"^(\.{0,2}/)?[\w./-]+\.(mp4|webm|mov|wav|mp3|m4a|png|jpe?g|webp|svg|gif|json|ttf|otf|woff2?)$", re.I)


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


class Text(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.out.append(norm(data))


def screen_text(hf_dirs):
    found = []
    for d in hf_dirs:
        for f in [os.path.join(d, "index.html")] + sorted(glob.glob(os.path.join(d, "compositions", "*.html"))):
            if os.path.exists(f):
                p = Text()
                p.feed(open(f, encoding="utf-8").read())
                found += [(f, t) for t in p.out]
        for f in sorted(glob.glob(os.path.join(d, "variables", "*.json"))):
            def walk(v):
                if isinstance(v, str):
                    if not MEDIA.match(v.strip()):  # a media path in a variable is not on-screen text
                        found.append((f, norm(v)))
                elif isinstance(v, dict):
                    [walk(x) for x in v.values()]
                elif isinstance(v, list):
                    [walk(x) for x in v]
            data = json.load(open(f, encoding="utf-8"))
            data.pop("style", None)  # per-language colours and scales, never shown as text (localize.md)
            walk(data)
    return found


def check_source(claim, project, facts=()):
    src, ev = claim.get("source", ""), norm(claim.get("evidence", ""))
    if not src or not ev:
        return "missing source or evidence"
    if src.startswith("url:"):
        hits = [f for f in facts if f.get("url") == src[4:]]
        if not hits:
            return "url not in research.json"
        quotes = [norm(f.get("quote", "")) for f in hits]
        if not any(quotes):
            return ("research fact has no quote: add the sentence copied verbatim from the page as its quote "
                    "(video-studio-concept research.md), then run check_research.py")
        return None if any(ev in q for q in quotes) else "evidence not in research fact quote"
    if src.startswith("git:"):
        r = subprocess.run(["git", "-C", project, "show", "--stat", "--format=%s%n%b", src[4:]],
                           capture_output=True, text=True)
        if r.returncode:
            return f"unknown revision {src[4:]}"
        return None if ev in norm(r.stdout) else "evidence not in commit"
    path = os.path.join(project, src)
    if not os.path.isfile(path):
        return f"source not found: {src}"
    body = open(path, encoding="utf-8", errors="replace").read()
    if ev in norm(body):
        claim["line"] = next((i + 1 for i, l in enumerate(body.splitlines()) if ev.split(" ")[0] in l), None)
        return None
    return "evidence not in source"


def self_test():
    import tempfile
    url = "https://example.org/rings"
    fact = {"id": "f03", "url": url, "text": "Cassini put the rings at 10 to 100 million years old",
            "quote": "the rings formed between 10 million\nand 100 million years ago"}
    topic = lambda ev, u=url: {"source": "url:" + u, "evidence": ev}
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "Values.swift"), "w", encoding="utf-8") as fh:
            fh.write("let minPlayers = 2\npublic static let   maxPlayers = 20\n")
        cases = [
            ("topic claim, evidence in the quote", topic("10 million and 100 million years"), [fact], None),
            ("topic claim, evidence only in the paraphrase", topic("10 to 100 million years old"), [fact],
             "evidence not in research fact quote"),
            ("topic claim, fact without quote", topic("10 to 100 million"), [{k: v for k, v in fact.items() if k != "quote"}],
             "research fact has no quote"),
            ("topic claim, unknown url", topic("10 million", url + "/x"), [fact], "url not in research.json"),
            ("project claim, evidence in the file", {"source": "Values.swift", "evidence": "public static let maxPlayers = 20"},
             [fact], None),
            ("project claim, evidence not in the file", {"source": "Values.swift", "evidence": "maxPlayers = 30"},
             [], "evidence not in source"),
            ("project claim, file missing", {"source": "Nope.swift", "evidence": "x"}, [], "source not found"),
            ("claim without evidence", {"source": "Values.swift"}, [], "missing source or evidence"),
        ]
        failures = 0
        for name, claim, facts, want in cases:
            got = check_source(claim, d, facts)
            ok = got is None if want is None else bool(got) and want in got
            failures += not ok
            print(f"self-test {'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": {got!r}"))
    print("self-test:", "PASS" if not failures else f"{failures} FAILED")
    return 1 if failures else 0


def main():
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    args = [a for a in sys.argv[1:]]
    if not args or args[0].startswith("--"):
        raise SystemExit(__doc__)
    vdir = os.path.abspath(args[0])
    opt = lambda k: [args[i + 1] for i, a in enumerate(args) if a == k and i + 1 < len(args)]
    project = (opt("--project") or [subprocess.run(["git", "-C", vdir, "rev-parse", "--show-toplevel"],
                                                    capture_output=True, text=True).stdout.strip() or vdir])[0]
    hf_dirs = [os.path.join(vdir, h) for h in opt("--hf")] or sorted(glob.glob(os.path.join(vdir, "hf*")))
    cfile = os.path.join(vdir, "claims.json")
    if not os.path.exists(cfile):
        raise SystemExit(f"✗ {cfile} not found")
    data = json.load(open(cfile, encoding="utf-8"))
    claims = data.get("claims", [])
    rfile = os.path.join(vdir, "research.json")
    facts = json.load(open(rfile, encoding="utf-8")).get("facts", []) if os.path.exists(rfile) else []

    bad_claims = []
    for c in claims:
        err = check_source(c, project, facts)
        if err:
            bad_claims.append({"id": c.get("id"), "source": c.get("source"), "error": err})

    phrases = [norm(t) for c in claims for t in (c.get("text") or {}).values()] + [norm(a) for a in data.get("allow", [])]
    used = set()
    unclaimed = []
    for f, t in screen_text(hf_dirs):
        hit = [p for p in phrases if p and (p in t or t in p)]
        used.update(hit)
        if DIGIT.search(t) and not hit:
            unclaimed.append({"file": os.path.relpath(f, vdir), "text": t})
    unused = [c["id"] for c in claims if not any(norm(t) in used for t in (c.get("text") or {}).values())]

    ok = not bad_claims and not unclaimed
    print(json.dumps({"ok": ok, "claims": len(claims), "bad_claims": bad_claims, "unclaimed_numbers": unclaimed,
                      "unused_claims": unused, "project": project}, ensure_ascii=False, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
