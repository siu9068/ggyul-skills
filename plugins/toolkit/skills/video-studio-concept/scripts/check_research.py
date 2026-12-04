#!/usr/bin/env python3
"""Check the shape of videos/<slug>/research.json and concepts.md.

Usage:
  python3 check_research.py videos/<slug>      # concepts.md is checked when it exists
  python3 check_research.py --self-test

Prints "check_research: OK ..." and exits 0, or one "FAIL ..." line per problem and exits 1.
Shape only: it cannot tell whether a fact is true or a concept is good, and it never fetches a page,
so it cannot confirm that a quote is really on its url.
"""
import datetime
import json
import os
import re
import sys
import tempfile
from urllib.parse import urlparse

CRED = {"high", "medium", "low"}
KINDS = {"landscape", "news", "data", "audience", "expert"}
REQUIRED = ["insight", "hook pattern", "hook", "structure", "signature device",
            "grounded in", "cover-the-topic-name test", "taste"]
DIALS = ["visual_variance", "motion_intensity", "information_density"]
QUOTE_MAX = 300


def numbers(s):
    # shortcut: compares digit runs only, with thousands commas removed ("1,000" equals "1000"). A number the
    # page spells out ("twenty"), writes in another unit or scale ("1억" for "100 million") or with a decimal
    # comma ("1,5") does not match, and such a fact needs a `derived` note. Upgrade when those notes pile up.
    return set(re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", str(s))))


def label(v):
    # "custom: a quote opens" keeps its name, so two custom labels are distinct when their text differs
    head, _, rest = v.partition(":")
    head = head.strip().lower()
    return f"custom: {' '.join(rest.lower().split())}" if head == "custom" else head


def check_research(data, today):
    errs = []
    if not isinstance(data.get("topic"), str) or not data["topic"].strip():
        errs.append("research.json: topic missing")
    facts = data.get("facts") or []
    if len(facts) < 5:
        errs.append(f"research.json: {len(facts)} facts, need at least 5")
    ids, hosts = set(), set()
    for i, f in enumerate(facts):
        fid = f.get("id", f"#{i}")
        if not re.fullmatch(r"f\d{2,}", str(fid)):
            errs.append(f"{fid}: id must look like f01")
        if fid in ids:
            errs.append(f"{fid}: duplicate id")
        ids.add(fid)
        if not str(f.get("text", "")).strip():
            errs.append(f"{fid}: text empty")
        quote = str(f.get("quote", "")).strip()
        if not quote:
            errs.append(f"{fid}: quote missing; open the url again and copy the sentence that carries the fact, verbatim")
        elif len(quote) > QUOTE_MAX:
            errs.append(f"{fid}: quote is {len(quote)} characters, keep the one sentence or phrase (max {QUOTE_MAX})")
        elif not str(f.get("derived", "")).strip():
            lost = sorted(numbers(f.get("text", "")) - numbers(quote))
            if lost:
                errs.append(f"{fid}: text has {', '.join(lost)} but the quote does not; fix the text or the quote, "
                            "or add a derived note that explains the conversion")
        u = urlparse(str(f.get("url", "")))
        if u.scheme != "https" or not u.netloc:
            errs.append(f"{fid}: url must be https, got {f.get('url')!r}")
        else:
            hosts.add(u.netloc.lower().removeprefix("www."))
        try:
            d = datetime.date.fromisoformat(str(f.get("date", "")))
            if d > today:
                errs.append(f"{fid}: date {d} is in the future")
        except ValueError:
            errs.append(f"{fid}: date must be YYYY-MM-DD, got {f.get('date')!r}")
        if f.get("credibility") not in CRED:
            errs.append(f"{fid}: credibility must be high, medium or low")
        if "kind" in f and f["kind"] not in KINDS:
            errs.append(f"{fid}: kind must be one of {sorted(KINDS)}")
    if facts and len(hosts) < 2:
        errs.append("research.json: all facts come from one site")
    angles = data.get("angles") or []
    if len(angles) < 3:
        errs.append(f"research.json: {len(angles)} angles, need at least 3")
    aids = set()
    for a in angles:
        aid = a.get("id")
        aids.add(aid)
        if not str(a.get("pitch", "")).strip():
            errs.append(f"{aid}: pitch empty")
        g = a.get("grounded_in") or []
        if not g:
            errs.append(f"{aid}: grounded_in empty")
        for x in g:
            if x not in ids:
                errs.append(f"{aid}: grounded_in names unknown fact {x}")
    return errs, ids, aids


def parse_concepts(text):
    concepts, cur = [], None
    for line in text.splitlines():
        m = re.match(r"^##\s+(C\d+)\s*[:.]\s*(.*)$", line)
        if m:
            cur = {"id": m.group(1), "title": m.group(2).strip()}
            concepts.append(cur)
            continue
        if line.startswith("## "):
            cur = None  # a section such as "## Recommendation" ends the concept
            continue
        if cur is None:
            continue
        m = re.match(r"^\s*(?:[-*]\s+)?([A-Za-z][A-Za-z -]*?)\s*:\s*(.+)$", line)
        if m:
            cur[m.group(1).strip().lower()] = m.group(2).strip()
    return concepts


def check_concepts(text, fact_ids, angle_ids):
    errs = []
    cs = parse_concepts(text)
    if len(cs) != 3:
        return [f"concepts.md: {len(cs)} concepts (## C1: ...), need exactly 3"]
    grounds = {}
    for c in cs:
        cid = c["id"]
        for k in REQUIRED:
            if not c.get(k):
                errs.append(f"{cid}: missing '{k.capitalize()}:' line")
        g = re.findall(r"\bf\d{2,}\b", c.get("grounded in", ""))
        if not g:
            errs.append(f"{cid}: Grounded in names no fact ids")
        for x in g:
            if x not in fact_ids:
                errs.append(f"{cid}: grounded in unknown fact {x}")
        grounds[cid] = set(g)
        beats = set(re.findall(r"\bb\d{2,}\b", c.get("signature device", "")))
        if c.get("signature device") and not 1 <= len(beats) <= 2:
            errs.append(f"{cid}: Signature device must name 1 or 2 beats (b03), names {len(beats)}")
        cover = c.get("cover-the-topic-name test", "")
        if cover and not cover.lower().startswith("pass"):
            errs.append(f"{cid}: cover-the-topic-name test does not pass; replace the concept")
        if c.get("angle") and c["angle"].split()[0].rstrip(",.") not in angle_ids:
            errs.append(f"{cid}: Angle {c['angle'].split()[0]} is not in research.json angles")
        taste = c.get("taste", "")
        for d in DIALS:
            m = re.search(d + r"\D{0,3}(\d+)", taste)
            if taste and not (m and 1 <= int(m.group(1)) <= 10):
                errs.append(f"{cid}: Taste needs {d} 1-10")
    for key in ("hook pattern", "structure"):
        vals = [label(c.get(key, "")) for c in cs]
        if len(set(vals)) < 3:
            errs.append(f"concepts.md: two concepts share a {key} ({', '.join(vals)})")
    for c in cs:
        others = set().union(*(grounds[o["id"]] for o in cs if o is not c))
        if grounds[c["id"]] and not grounds[c["id"]] - others:
            errs.append(f"{c['id']}: grounded only in facts the other concepts use")
    return errs


def run(folder, today=None):
    today = today or datetime.date.today()
    rp = os.path.join(folder, "research.json")
    try:
        with open(rp, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as e:
        return [f"research.json: {e}"], ""
    errs, fids, aids = check_research(data, today)
    cp = os.path.join(folder, "concepts.md")
    note = f"{len(data.get('facts') or [])} facts, {len(data.get('angles') or [])} angles"
    if os.path.exists(cp):
        with open(cp, encoding="utf-8") as fh:
            errs += check_concepts(fh.read(), fids, aids)
        note += ", 3 concepts"
    else:
        note += ", no concepts.md yet"
    return errs, note


GOOD_RESEARCH = {
    "topic": "how bees agree on a new nest",
    "facts": [
        {"id": "f01", "text": "Scouts report a site with a waggle dance",
         "quote": "scouts advertise the site by performing waggle dances", "url": "https://a.example.org/x",
         "date": "2024-03-01", "credibility": "high", "kind": "data"},
        {"id": "f02", "text": "Stop signals end rival dances",
         "quote": "the stop signal causes the dancer to cease dancing", "url": "https://b.example.org/y",
         "date": "2023-05-02", "credibility": "high"},
        {"id": "f03", "text": "A quorum of about 20 bees at a site starts the move",
         "quote": "once 20 or more bees are present at the site, the swarm prepares for takeoff",
         "url": "https://a.example.org/z", "date": "2022-01-10", "credibility": "medium"},
        {"id": "f04", "text": "Many viewers think the queen decides",
         "quote": "I always assumed the queen picks the new hive?", "url": "https://c.example.org/q",
         "date": "2025-06-30", "credibility": "low", "kind": "audience"},
        {"id": "f05", "text": "A 2010 book lays out the process",
         "quote": "Honeybee Democracy, Princeton University Press, 2010", "url": "https://d.example.org/b",
         "date": "2010-09-01", "credibility": "high", "kind": "expert"},
    ],
    "angles": [{"id": "a1", "pitch": "No one is in charge", "grounded_in": ["f04", "f02"]},
               {"id": "a2", "pitch": "A vote you can count", "grounded_in": ["f03"]},
               {"id": "a3", "pitch": "The dance is an argument", "grounded_in": ["f01", "f05"]}],
}

GOOD_CONCEPTS = """# Concepts: bees

## C1: Nobody is in charge
- Angle: a1
- Insight: the swarm decides with no leader
- Hook pattern: myth-flip
- Hook: The queen does not choose the new home.
- Structure: myth-busting
- Signature device: a crown that never lands (b02)
- Grounded in: f04, f02
- Cover-the-topic-name test: pass: needs a hive with a queen everyone assumes rules
- Taste: visual_variance 4, motion_intensity 5, information_density 3

## C2: Count the vote
- Angle: a2
- Insight: the decision is a threshold
- Hook pattern: surprising-number
- Hook: Twenty bees decide for ten thousand.
- Structure: data-narrative
- Signature device: a tally that fills (b03, b05)
- Grounded in: f03
- Cover-the-topic-name test: pass: the quorum number is specific to swarms
- Taste: visual_variance 3, motion_intensity 4, information_density 6

## C3: The argument
- Insight: dances compete and fade
- Hook pattern: in-medias-res
- Hook: Two dances, one hive, and only one will stop.
- Structure: debate
- Signature device: dance paths drawn as ink (b04)
- Grounded in: f01, f05
- Cover-the-topic-name test: pass: the dance is the medium only bees have
- Taste: visual_variance 6, motion_intensity 7, information_density 3

## Recommendation
C2: the number is primary-sourced.
"""


def self_test():
    today = datetime.date(2026, 11, 9)
    failures = 0

    def case(name, research, concepts, want):
        nonlocal failures
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "research.json"), "w", encoding="utf-8") as fh:
                json.dump(research, fh)
            if concepts is not None:
                with open(os.path.join(d, "concepts.md"), "w", encoding="utf-8") as fh:
                    fh.write(concepts)
            errs, _ = run(d, today)
        ok = (not errs) if want is None else any(want in e for e in errs)
        failures += not ok
        print(f"self-test {'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": {errs}"))

    def mut(fn):
        r = json.loads(json.dumps(GOOD_RESEARCH))
        fn(r)
        return r

    case("good research and concepts", GOOD_RESEARCH, GOOD_CONCEPTS, None)
    case("research alone", GOOD_RESEARCH, None, None)
    case("http url", mut(lambda r: r["facts"][0].update(url="http://a.example.org/x")), None, "must be https")
    case("bad date", mut(lambda r: r["facts"][1].update(date="May 2023")), None, "YYYY-MM-DD")
    case("future date", mut(lambda r: r["facts"][1].update(date="2027-01-01")), None, "future")
    case("missing url", mut(lambda r: r["facts"][2].pop("url")), None, "must be https")
    case("fact without quote", mut(lambda r: r["facts"][0].pop("quote")), None, "f01: quote missing")
    case("number missing from quote", mut(lambda r: r["facts"][2].update(text="A quorum of about 15 bees starts the move")),
         None, "f03: text has 15 but the quote does not")
    case("number inside a longer number", mut(lambda r: r["facts"][2].update(quote="once 200 bees are present")),
         None, "f03: text has 20")
    case("derived fact", mut(lambda r: r["facts"][2].update(
        quote="once twenty or more bees are present at the site", derived="the page spells the number out: twenty is 20")),
         None, None)
    case("thousands comma", mut(lambda r: r["facts"][2].update(
        text="A swarm of 10000 bees moves at once", quote="a swarm of roughly 10,000 bees")), None, None)
    case("quote too long", mut(lambda r: r["facts"][0].update(quote="waggle " * 60)), None, "max 300")
    case("angle on unknown fact", mut(lambda r: r["angles"][0].update(grounded_in=["f99"])), None, "unknown fact")
    case("concept on unknown fact", GOOD_RESEARCH, GOOD_CONCEPTS.replace("f04, f02", "f04, f09"), "unknown fact f09")
    case("two concepts", GOOD_RESEARCH, GOOD_CONCEPTS.split("## C3")[0], "need exactly 3")
    case("same structure", GOOD_RESEARCH, GOOD_CONCEPTS.replace("Structure: debate", "Structure: myth-busting"),
         "share a structure")
    case("two different custom labels", GOOD_RESEARCH, GOOD_CONCEPTS
         .replace("Hook pattern: myth-flip", "Hook pattern: custom: a beekeeper's quote")
         .replace("Hook pattern: in-medias-res", "Hook pattern: custom: the swarm leaves on camera"), None)
    case("same custom label twice", GOOD_RESEARCH, GOOD_CONCEPTS
         .replace("Hook pattern: myth-flip", "Hook pattern: custom: a quote")
         .replace("Hook pattern: in-medias-res", "Hook pattern: Custom:  A quote"), "share a hook pattern")
    case("device in three beats", GOOD_RESEARCH, GOOD_CONCEPTS.replace("(b03, b05)", "(b03, b05, b06)"),
         "1 or 2 beats")
    case("cover test fails", GOOD_RESEARCH,
         GOOD_CONCEPTS.replace("pass: the dance", "fail: the dance"), "does not pass")
    case("no unique grounding", GOOD_RESEARCH, GOOD_CONCEPTS.replace("Grounded in: f03", "Grounded in: f02"),
         "grounded only in facts")
    case("taste out of range", GOOD_RESEARCH, GOOD_CONCEPTS.replace("motion_intensity 7", "motion_intensity 12"),
         "motion_intensity 1-10")
    print("self-test:", "PASS" if not failures else f"{failures} FAILED")
    return 1 if failures else 0


def main():
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    if len(sys.argv) != 2:
        print(__doc__.strip())
        sys.exit(2)
    errs, note = run(sys.argv[1])
    for e in errs:
        print("FAIL", e)
    if errs:
        sys.exit(1)
    print(f"check_research: OK ({note})")


if __name__ == "__main__":
    main()
