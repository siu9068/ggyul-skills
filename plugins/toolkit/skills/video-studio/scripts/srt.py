#!/usr/bin/env python3
"""Write an SRT subtitle file from narration timing and where each beat plays in the composite.

usage: srt.py <hf/index.html> <narration/<lang>/timing.json> <out.srt>

Each narration beat is an <audio id="vo-<beat id>" data-start="..."> in index.html. Its text comes from
timing.json. A beat longer than one cue (two lines) is split at punctuation, then spaces, and its
duration is shared by character count. Run with --selfcheck to test the splitter.
"""
import json
import re
import sys

CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")


def line_len(text):
    return 16 if len(CJK.findall(text)) > len(text) / 3 else 42


def split_text(text, limit):
    """Pieces of at most 2*limit chars, broken at sentence punctuation, then commas, then spaces."""
    text = " ".join(text.split())
    if len(text) <= 2 * limit:
        return [text]
    for pattern in (r"(?<=[.!?。？！])\s+", r"(?<=[,，、])\s+", r"\s+"):
        parts = [p for p in re.split(pattern, text) if p]
        if len(parts) > 1:
            out, cur = [], ""
            for p in parts:
                if cur and len(cur) + 1 + len(p) > 2 * limit:
                    out.append(cur)
                    cur = p
                else:
                    cur = f"{cur} {p}".strip()
            out.append(cur)
            if len(out) > 1:
                return [q for o in out for q in split_text(o, limit)]
    return [text[i:i + 2 * limit] for i in range(0, len(text), 2 * limit)]


def wrap(text, limit):
    if len(text) <= limit:
        return text
    words = text.split(" ")
    if len(words) == 1:
        return text[:limit] + "\n" + text[limit:]
    best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return " ".join(words[:best]) + "\n" + " ".join(words[best:])


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def cues(starts, timing):
    out = []
    for beat in timing["beats"]:
        if beat["id"] not in starts:
            continue
        limit = line_len(beat["text"])
        pieces = split_text(beat["text"], limit)
        total = sum(len(p) for p in pieces)
        t = starts[beat["id"]]
        for p in pieces:
            d = beat["duration"] * len(p) / total
            out.append((t, t + d, wrap(p, limit)))
            t += d
    return sorted(out)


def main(index_html, timing_json, out_srt):
    html = open(index_html, encoding="utf-8").read()
    starts = {}
    for tag in re.findall(r"<audio\b[^>]*>", html):
        m_id = re.search(r'\bid="vo-([^"]+)"', tag)
        m_start = re.search(r'\bdata-start="([\d.]+)"', tag)
        if m_id and m_start:
            starts[m_id.group(1)] = float(m_start.group(1))
    timing = json.load(open(timing_json, encoding="utf-8"))
    missing = [b["id"] for b in timing["beats"] if b["id"] not in starts]
    rows = cues(starts, timing)
    with open(out_srt, "w", encoding="utf-8") as f:
        for i, (a, b, text) in enumerate(rows, 1):
            f.write(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n")
    print(json.dumps({"ok": not missing and bool(rows), "cues": len(rows), "missing_beats": missing,
                      "out": out_srt}))
    return 0 if not missing and rows else 1


def selfcheck():
    long_ko = "이름만 넣으면 바로 시작합니다. 가입도 필요 없고, 기록은 이 폰에만 남아요. 친구들이랑 한 판 해보세요."
    parts = split_text(long_ko, 16)
    assert all(len(p) <= 32 for p in parts) and "".join(parts).replace(" ", "") == long_ko.replace(" ", "")
    assert split_text("short line", 42) == ["short line"]
    assert stamp(3661.5) == "01:01:01,500"
    rows = cues({"b01": 2.0}, {"beats": [{"id": "b01", "text": long_ko, "duration": 6.0}]})
    assert rows[0][0] == 2.0 and abs(rows[-1][1] - 8.0) < 1e-9
    print("selfcheck ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selfcheck"]:
        selfcheck()
    elif len(sys.argv) == 4:
        sys.exit(main(*sys.argv[1:]))
    else:
        sys.exit(__doc__)
