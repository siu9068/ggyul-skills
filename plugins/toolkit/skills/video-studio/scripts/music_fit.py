#!/usr/bin/env python3
"""Fit a music track to the storyboard: where to cut the bed from the track, then the beat grid of that bed.

  hf audio <track> --only bpm,beats,downbeats,sections,envelope --json > hf/assets/bgm/audio.json
  python3 music_fit.py hf/assets/bgm/audio.json storyboard.json [--peak <scene id>]              plan
  python3 music_fit.py hf/assets/bgm/audio.json storyboard.json --ss <s> --grid hf/assets/bgm/grid.json
  python3 music_fit.py --self-test

Plan: the film's peak scene (the highest shot.energy, or --peak) should start where the music lifts. A lift is a
section start where the level rises (mean of the 4 s after it minus the 4 s before it, in dB). For each lift that
leaves room, ss = lift - peak start (moved to the nearest beat) is where the bed starts in the track. Prints up to
three candidates, strongest lift first, with the level the bed opens at, and every section's level. With no lift of
1.5 dB or more it offers the fullest section that leaves room, as "fullest".
Grid: writes {"bpm", "ss", "pulse", "beats": [{"time", "strength", "bar", "section"}], "sections": [...]} in bed
time for beat_snap.py and for accents at stage 9. strength: 3 a section start, 2 a bar line, 1 a beat, 0.5 a beat the
detector could not hear. "pin" is the peak scene and the section start within 0.3 s of it: beat_snap.py holds that
cut there. Also prints each scene's music level, so a quiet scene on the loudest section shows.
pulse is "weak" when the detector could not hear a fifth of the beats (a pad, a drone): do not snap cuts to those.
"""
import json
import sys
import tempfile
from pathlib import Path

LIFT_DB = 1.5        # a section start counts as a lift from this rise
WIN = 4.0            # seconds of level compared on each side of a section start
TAIL = 3.0           # the bed runs this much past the film for the fade


def load(path):
    it = json.load(open(path, encoding="utf-8"))["items"][0]
    if it.get("error"):
        raise SystemExit("music_fit: hf audio reported %s for %s" % (it["error"], it.get("file")))
    env = it["envelope"]
    return {"dur": it["duration"], "bpm": it["bpm"]["value"], "beats": it["beats"]["times"],
            "unheard": it["beats"].get("unheard") or [False] * len(it["beats"]["times"]),
            "bars": it["downbeats"]["times"], "spans": it["sections"]["spans"],
            "env": env["values"], "hop": env["hopMs"] / 1000.0, "t0": env.get("startsAt", 0)}


def level(a, t0, t1):
    """Mean level in dB between two track times (floor -60 so silence does not swamp the mean)."""
    i0, i1 = max(0, int(round((t0 - a["t0"]) / a["hop"]))), min(len(a["env"]), int(round((t1 - a["t0"]) / a["hop"])))
    v = [max(-60.0, x) for x in a["env"][i0:i1]]
    return sum(v) / len(v) if v else -60.0


def nearest(times, t):
    return min(times, key=lambda x: abs(x - t)) if times else t


def peak_scene(sb, want=None):
    scenes = sb["scenes"]
    if want:
        return next(s for s in scenes if s["id"] == want)
    return max(scenes, key=lambda s: ((s.get("shot") or {}).get("energy", 0), s.get("start", 0)))


def plan(a, sb, want=None):
    total = float(sb.get("total") or sum(s["duration"] for s in sb["scenes"]))
    need = total + TAIL
    pk = peak_scene(sb, want)
    p = float(pk.get("start", 0))
    cands = []
    for sp in a["spans"][1:]:
        b = sp["start"]
        ss = nearest(a["beats"], b - p) if pulse(a) == "steady" else b - p   # no pulse to keep: put the lift exactly on the cut
        if b - p < 0 or ss + need > a["dur"]:
            continue
        jump = level(a, b, b + WIN) - level(a, b - WIN, b)
        if jump >= LIFT_DB:
            cands.append({"ss": round(ss, 3), "lift_in_track": b, "lift_in_bed": round(b - ss, 3), "jump_db": round(jump, 1),
                          "section": sp["label"], "opens_db": round(level(a, ss, ss + 2), 1)})
    cands.sort(key=lambda c: -c["jump_db"])
    if not cands:
        room = [sp for sp in a["spans"] if sp["start"] + need <= a["dur"]]
        if room:
            sp = max(room, key=lambda s: level(a, s["start"], min(s["end"], s["start"] + need)))
            cands = [{"ss": sp["start"], "fullest": True, "section": sp["label"], "opens_db": round(level(a, sp["start"], sp["start"] + 2), 1)}]
    return {"bpm": a["bpm"], "track_seconds": a["dur"], "need_seconds": round(need, 2), "pulse": pulse(a),
            "peak_scene": pk["id"], "peak_at": p, "track_db": round(level(a, 0, a["dur"]), 1), "candidates": cands[:3],
            "sections": [{"start": s["start"], "end": s["end"], "label": s["label"], "db": round(level(a, s["start"], s["end"]), 1)} for s in a["spans"]]}


def pulse(a):
    n = len(a["beats"])
    return "weak" if not n or sum(1 for u in a["unheard"] if u) / n >= 0.2 else "steady"


def grid(a, sb, ss, want=None):
    total = float(sb.get("total") or sum(s["duration"] for s in sb["scenes"]))
    end = ss + total + TAIL
    starts = {s["start"]: s["label"] for s in a["spans"]}
    bars = set(a["bars"])
    beats = []
    for t, un in zip(a["beats"], a["unheard"]):
        if ss - 1e-6 <= t <= end:
            sec = starts.get(t)
            beats.append({"time": round(t - ss, 3), "strength": 3 if sec else 2 if t in bars else 0.5 if un else 1,
                          "bar": t in bars, "section": sec})
    sections = [{"start": round(max(0.0, s["start"] - ss), 3), "end": round(min(end, s["end"]) - ss, 3), "label": s["label"],
                 "db": round(level(a, max(ss, s["start"]), min(end, s["end"])), 1)} for s in a["spans"] if s["end"] > ss and s["start"] < end]
    scenes = [{"id": s["id"], "energy": (s.get("shot") or {}).get("energy"),
               "music_db": round(level(a, ss + s["start"], ss + s["start"] + s["duration"]), 1)} for s in sb["scenes"] if "start" in s]
    pk = peak_scene(sb, want)
    lift = [b["time"] for b in beats if b["section"] and abs(b["time"] - float(pk.get("start", 0))) <= 0.3 and b["time"] > 0]
    pin = {"scene": pk["id"], "time": lift[0]} if lift else None
    return {"bpm": a["bpm"], "ss": ss, "pulse": pulse(a), "pin": pin, "beats": beats, "sections": sections}, scenes


def self_test():
    # 120 bpm, 60 s: a quiet 16 s intro (A), then a full section (B) from 16 s, a drop back (C) at 40 s
    beats = [round(0.5 * i, 3) for i in range(120)]
    env = [-30.0 if t < 16 else -12.0 if t < 40 else -20.0 for t in (0.1 * i for i in range(600))]
    doc = {"items": [{"duration": 60.0, "bpm": {"value": 120}, "beats": {"times": beats, "unheard": [False] * 120},
                      "downbeats": {"times": beats[::4]}, "sections": {"spans": [{"start": 0, "end": 16, "label": "A"},
                      {"start": 16, "end": 40, "label": "B"}, {"start": 40, "end": 60, "label": "C"}]},
                      "envelope": {"startsAt": 0, "hopMs": 100, "values": env}}]}
    sb = {"total": 20, "scenes": [{"id": "s01", "start": 0, "duration": 6, "shot": {"energy": 2}},
                                   {"id": "s02", "start": 6, "duration": 8, "shot": {"energy": 5}},
                                   {"id": "s03", "start": 14, "duration": 6, "shot": {"energy": 3}}]}
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a.json"
        p.write_text(json.dumps(doc))
        a = load(p)
    pl = plan(a, sb)
    assert pl["peak_scene"] == "s02" and pl["pulse"] == "steady", pl
    c = pl["candidates"][0]
    assert c["ss"] == 10.0 and c["lift_in_bed"] == 6.0 and c["section"] == "B" and c["jump_db"] == 18.0, c   # the lift lands on s02
    assert len(pl["candidates"]) == 1, "the drop at 40 s is not a lift"
    g, scenes = grid(a, sb, 10.0)
    at = {b["time"]: b for b in g["beats"]}
    assert at[6.0]["strength"] == 3 and at[6.0]["section"] == "B" and at[2.0]["strength"] == 2 and at[0.5]["strength"] == 1, at[6.0]
    assert g["pin"] == {"scene": "s02", "time": 6.0} and grid(a, sb, 12.0)[0]["pin"] is None, g["pin"]
    assert g["beats"][-1]["time"] == 23.0 and [s["music_db"] for s in scenes] == [-30.0, -12.0, -12.0], scenes
    flat = dict(a, env=[-15.0] * 600)                                   # no lift anywhere: the fullest section that leaves room
    assert plan(flat, sb)["candidates"][0].get("fullest") is True
    weak = dict(a, unheard=[True] * 30 + [False] * 90, spans=[{"start": 0, "end": 16.2, "label": "A"}, {"start": 16.2, "end": 40, "label": "B"},
                                                             {"start": 40, "end": 60, "label": "C"}])
    assert pulse(weak) == "weak" and plan(weak, sb)["candidates"][0]["ss"] == 10.2   # weak pulse: exact, not moved to a beat
    assert plan(a, sb, "s03")["candidates"][0]["ss"] == 2.0             # --peak moves the bed so the lift lands on s03 at 14 s
    print("music_fit self-test: OK (lift lands on the peak scene, grid strengths, fullest fallback, weak pulse, --peak)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    opt = {k: argv[argv.index(k) + 1] for k in ("--peak", "--ss", "--grid") if k in argv}
    args = [x for i, x in enumerate(argv) if not x.startswith("--") and (i == 0 or argv[i - 1] not in opt)]
    if len(args) != 2 or ("--grid" in opt) != ("--ss" in opt):
        print(__doc__, file=sys.stderr)
        return 2
    a, sb = load(args[0]), json.load(open(args[1], encoding="utf-8"))
    if "--ss" not in opt:
        print(json.dumps(plan(a, sb, opt.get("--peak")), ensure_ascii=False, indent=1))
        return 0
    g, scenes = grid(a, sb, float(opt["--ss"]), opt.get("--peak"))
    json.dump(g, open(opt["--grid"], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, "grid": opt["--grid"], "beats": len(g["beats"]), "bars": sum(1 for b in g["beats"] if b["bar"]),
                      "pulse": g["pulse"], "pin": g["pin"], "scenes": scenes}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
