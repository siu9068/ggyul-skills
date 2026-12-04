#!/usr/bin/env python3
"""Count mechanical AI-slop markers in prose documents.

Usage: slop_scan.py PATH [PATH...] [--ext md,mdx,txt,rst,adoc] [--json]

Masks code fences, inline code, table dash placeholders and attribution
dashes before counting, so keep-list items are not scored. Stdlib only,
Python 3.9 compatible.
"""
import argparse
import json
import os
import re
import sys
import unicodedata

DEFAULT_EXTS = ("md", "mdx", "txt", "rst", "adoc")

EMOJI_RANGES = (
    (0x1F300, 0x1FAFF),
    (0x2600, 0x26FF),
    (0x2700, 0x27BF),
    (0x2B00, 0x2BFF),
    (0x1F1E6, 0x1F1FF),
)


def is_emoji(ch):
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in EMOJI_RANGES)


FENCE_RE = re.compile(r"^(```|~~~).*?^\1\s*$", re.M | re.S)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
TABLE_DASH_RE = re.compile(r"(?<=\|)\s*[—–-]\s*(?=\|)")
ATTRIBUTION_RE = re.compile(r"^\s*—\s*(?=\S)", re.M)

# Typographic glyphs that are NOT on a standard keyboard but have a
# keyboard-native equivalent a human would actually type (- ' " ... ->).
# Reaching for the "typographically correct" glyph instead is the tell:
# producing — · → … “” requires deliberate special input a normal writer
# skips. Every entry below is masked by mask_keeps() first, so what remains
# after masking is genuinely unexplained (not code, table, attribution, or
# menu path). See references/rewrite-guide.md for the keyboard-native swaps.

# pattern name -> (regex, weight, critical)
PATTERNS = {
    "em_dash": (re.compile(r"—"), 2, False),
    "en_dash": (re.compile(r"–"), 2, False),
    "mid_dot_tight": (re.compile(r"\S·(?=\S|$)", re.M), 2, False),
    "arrow": (re.compile(r"[→⇒⟶⟹➜➔➤↦⇨►▶]"), 1, False),
    "deco_bullet": (re.compile(r"(?m)^\s*[•‣⁃◦▪▸∙]\s"), 2, True),
    "curly_quote": (re.compile(r"[“”‘’]"), 1, False),
    "ellipsis": (re.compile(r"…"), 1, False),
    "bold_label_list": (
        re.compile(r"^\s*[-*+]\s*\*\*[^*\n]+?(?:[:：]\*\*|\*\*\s*[:：])", re.M),
        3, True),
    "not_just_but": (
        re.compile(r"(단순한|단순히)[^.\n]{0,30}(아니라|넘어)"
                   r"|\bnot\s+(just|only|merely)\b", re.I), 3, False),
    "kr_cliche": (
        re.compile(r"물론입니다|좋은 질문|핵심을 찔렀|살펴보겠습니다"
                   r"|알아보겠습니다|도움이 되[셨었]길|주목할 필요가 있"
                   r"|라고 할 수 있습니다"), 3, False),
    "en_signpost": (
        re.compile(r"\blet'?s\s+(dive|explore|break)\b"
                   r"|\bI hope this helps\b|\bLet me know if\b", re.I), 3, False),
    "en_ai_word": (
        re.compile(r"\b(delve|tapestry|testament|pivotal|intricate"
                   r"|showcas\w+|underscor\w+|foster\w*|garner\w*|vibrant"
                   r"|seamless\w*|boasts|realm|embark\w*|harness\w*"
                   r"|meticulous\w*|leverag\w+|elevat\w+|landscape\w*"
                   r"|crucial\w*|robust\w*|comprehensive\w*)", re.I), 1, False),
}

# Invisible / non-standard-width spaces a keyboard does not produce: NBSP,
# soft hyphen, the U+2000-200A typographic spaces, the zero-width family
# (ZWSP/ZWNJ/ZWJ/LRM/RLM), narrow NBSP, medium math space, line/para
# separators, BOM. In hand-typed markdown these are paste residue from
# AI/rendered output, never intentional. U+3000 (ideographic space) is
# excluded, being legitimate in CJK typography.
INVISIBLE_RE = re.compile(
    "[\u00A0\u00AD\u2000-\u200F\u202F\u205F\u2028\u2029\uFEFF]")

# Decorative glyph pattern names that count toward "typographic tell" types.
# AI-SLOP rule of thumb: one is suspicion (mild), two distinct types is
# confirmation (heavy). deco_bullet / emoji_decorative are hard criticals
# on their own, so they are not in this set.
TYPO_GROUP = ("em_dash", "en_dash", "mid_dot_tight", "arrow",
              "ellipsis", "curly_quote", "invisible", "emoji")

ORPHAN_PARTICLE_RE = re.compile(r", (을|를|은|는|이|가)( |$)", re.M)


QUOTE_ATTRIB_RE = re.compile(r"(?m)^(>.*?)—(?=\s*[^—\n]{1,40}$)")


def mask_keeps(text):
    text = FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    text = INLINE_CODE_RE.sub(" ", text)
    text = TABLE_DASH_RE.sub(" ", text)
    text = ATTRIBUTION_RE.sub(" ", text)
    text = QUOTE_ATTRIB_RE.sub(r"\1 ", text)
    return text


def emoji_hits(text):
    """Return (total_emoji, decorative_critical) counts."""
    total = 0
    critical = 0
    for line in text.splitlines():
        emo = sum(1 for ch in line if is_emoji(ch))
        if not emo:
            continue
        total += emo
        stripped = line.lstrip()
        if stripped.startswith("#") or re.match(r"^[-*+]\s", stripped) \
                or (stripped and is_emoji(stripped[0])):
            critical += emo
    return total, critical


def bold_density(text, chars_per_k):
    bolds = len(re.findall(r"\*\*[^*\n]+\*\*", text))
    # more than ~3 bold spans per 1000 chars reads as mechanical emphasis
    return bolds if bolds / max(chars_per_k, 0.5) > 3 else 0


def scan_file(path):
    try:
        raw = open(path, encoding="utf-8").read()
    except (UnicodeDecodeError, OSError) as e:
        return {"file": path, "error": str(e)}
    text = mask_keeps(raw)
    chars_per_k = len(text) / 1000.0

    hits = {}
    criticals = []
    score = 0.0
    for name, (rx, weight, critical) in PATTERNS.items():
        n = len(rx.findall(text))
        if n:
            hits[name] = n
            score += weight * n
            if critical:
                criticals.append(name)

    emo_total, emo_critical = emoji_hits(text)
    if emo_total:
        hits["emoji"] = emo_total
        score += 2 * emo_total
    if emo_critical:
        hits["emoji_decorative"] = emo_critical
        criticals.append("emoji_decorative")
        score += 3 * emo_critical

    inv = len(INVISIBLE_RE.findall(text))
    if inv:
        hits["invisible"] = inv
        score += 2 * inv

    bd = bold_density(text, chars_per_k)
    if bd:
        hits["bold_density"] = bd
        score += bd

    orphans = ORPHAN_PARTICLE_RE.findall(text)

    # Distinct typographic-glyph tell types present. One is suspicion, two is
    # confirmation — a lone em dash (or arrow, or NBSP) no longer slips through
    # as "clean"; two different glyph types is treated as settled AI residue.
    typo_types = sum(1 for name in TYPO_GROUP if name in hits)

    signals = len(hits)
    if criticals or typo_types >= 2 or signals >= 4:
        verdict = "heavy"
    elif typo_types >= 1 or signals >= 2:
        verdict = "mild"
    else:
        verdict = "clean"

    return {
        "file": path,
        "chars": len(raw),
        "score": round(score / max(chars_per_k, 0.5), 2),
        "signals": signals,
        "typo_types": typo_types,
        "hits": hits,
        "critical": criticals,
        "orphan_particles": len(orphans),
        "verdict": verdict,
    }


def collect(paths, exts):
    out = []
    skip_dirs = {".git", "node_modules", "dist", "build", ".next", "vendor"}
    for p in paths:
        if os.path.isfile(p):
            out.append(p)
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in skip_dirs]
                for f in sorted(files):
                    if f.rsplit(".", 1)[-1].lower() in exts and "." in f:
                        out.append(os.path.join(root, f))
        else:
            print("not found: %s" % p, file=sys.stderr)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--ext", default=",".join(DEFAULT_EXTS))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    exts = {e.strip().lower().lstrip(".") for e in args.ext.split(",")}
    results = [scan_file(f) for f in collect(args.paths, exts)]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return

    for r in results:
        if "error" in r:
            print("%-8s %s (%s)" % ("ERROR", r["file"], r["error"]))
            continue
        top = ", ".join(sorted(r["hits"], key=r["hits"].get, reverse=True)[:3])
        print("%-6s score=%-7s %s  [%s]" % (r["verdict"], r["score"], r["file"], top))


if __name__ == "__main__":
    main()
