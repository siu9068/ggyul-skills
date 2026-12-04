#!/usr/bin/env python3
"""Snap scene cuts in storyboard.json to the music's beats.

  python3 beat_snap.py <storyboard.json> <grid.json> [--window 0.3] [--bar-window 0.6] [--write]
  python3 beat_snap.py --self-test

grid.json is what music_fit.py writes ({"beats": [{"time", "strength", "bar"}], ...}; a `hyperframes beats` file
works too, without bars). Each cut moves to the strongest beat within --window seconds, or to a bar line or
section start within --bar-window: a cut on the bar reads as placed, a cut on any beat only as on time. A scene
with narration beats only ever grows, so speech keeps its air; a scene never drops below 1 s.
A grid with "pin" ({"scene", "time"}: the cut music_fit.py placed on the music's lift) keeps that cut exactly
there: cuts before it move only as far as the scenes between can give back, so growing an early scene never
pushes the peak off the lift. Prints "pinned": the scene, or null when holding it would cut into narration. Cuts land on whole frames. Footage scenes keep their footage length equal to duration
by moving each language's `out` (a montage list moves its last piece's `out`). Prints a table of the changes; --write saves them (and "beat_snapped": true).
"""
import json
import statistics
import sys

MIN_SCENE = 1.0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] not in ("--window", "--bar-window")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    window = float(sys.argv[sys.argv.index("--window") + 1]) if "--window" in sys.argv else 0.3
    bar_window = float(sys.argv[sys.argv.index("--bar-window") + 1]) if "--bar-window" in sys.argv else 0.6
    sb = json.load(open(args[0], encoding="utf-8"))
    grid = json.load(open(args[1], encoding="utf-8"))
    rows, pinned = snap(sb, grid["beats"], window, bar_window, grid.get("pin"))
    for sid, old, new in rows:
        print(f"{sid}\t{old:.3f} -> {new:.3f}\t({new - old:+.3f})")
    print(json.dumps({"changed": len(rows), "total": sb["total"], "pinned": pinned}))
    if "--write" in sys.argv:
        sb["beat_snapped"] = True
        json.dump(sb, open(args[0], "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def snap(sb, beats, window=0.3, bar_window=0.6, pin=None):
    floor = statistics.median(b["strength"] for b in beats) if beats else 0
    strong = [b for b in beats if b["strength"] >= floor]

    fps = sb.get("fps", 30)
    scenes = sb["scenes"]
    k = next((i for i, x in enumerate(scenes) if pin and x["id"] == pin["scene"]), None)   # the pinned cut is scene k's start
    k = k if k else None
    give = lambda x: 0.0 if x.get("beats") else bar_window          # what a later scene may give back
    t, rows, pinned = 0.0, [], None
    for i, s in enumerate(scenes):
        start = t
        end = start + s["duration"]
        if k is not None and i == k - 1 and pin["time"] - start >= MIN_SCENE \
                and not (s.get("beats") and pin["time"] < end - 1 / fps):
            end, pinned = pin["time"], pin["scene"]
        elif i < len(scenes) - 1:
            cap = float("inf")
            if k is not None and i < k - 1:                         # leave the scenes up to the pin their length
                cap = pin["time"] - sum(x["duration"] - give(x) for x in scenes[i + 1:k])

            def reach(b):
                w = bar_window if b.get("bar") else window
                return (end if s.get("beats") else end - w) <= b["time"] <= min(end + w, cap + 1e-6)  # narrated scenes only grow
            near = [b for b in strong if reach(b) and b["time"] - start >= MIN_SCENE]
            if near:
                end = max(near, key=lambda b: (b["strength"], -abs(b["time"] - end)))["time"]
        end = round(end * fps) / fps  # cuts land on whole frames
        new = round(end - start, 6)
        if new != s["duration"]:
            rows.append((s["id"], s["duration"], new))
            for segs in s.get("inputs", {}).get("segments", {}).values():
                seg = segs[-1] if isinstance(segs, list) else segs  # a montage absorbs the change in its last piece
                seg["out"] = round(seg["out"] + (new - s["duration"]) * seg.get("speed", 1.0), 3)
        s["start"], s["duration"] = round(start, 6), new
        t = end
    sb["total"] = round(t, 6)
    return rows, pinned


def self_test():
    # 120 bpm: beats every 0.5 s, bar lines every 2 s, a section start at 6 s
    beats = [{"time": 0.5 * i, "strength": 3 if i == 12 else 2 if i % 4 == 0 else 1, "bar": i % 4 == 0} for i in range(40)]
    sb = {"fps": 30, "scenes": [{"id": "s01", "duration": 3.6}, {"id": "s02", "duration": 1.9, "beats": ["b01"]},
                                 {"id": "s03", "duration": 4.0}]}
    snap(sb, beats)
    assert [s["start"] for s in sb["scenes"]] == [0, 4.0, 6.0], sb["scenes"]      # 3.6 -> the bar at 4.0, not the beat at 3.5
    assert sb["scenes"][1]["duration"] == 2.0                                      # narrated: 5.9 only grows, to the section at 6.0
    # the lift at 10.0 is pinned to s03's start: s01 may not grow to the bar at 4.0, because narrated s02 cannot give it back
    lift = {"fps": 30, "scenes": [{"id": "s01", "duration": 3.6}, {"id": "s02", "duration": 6.4, "beats": ["b01"]}, {"id": "s03", "duration": 4.0}]}
    rows, pinned = snap(lift, beats, pin={"scene": "s03", "time": 10.0})
    assert pinned == "s03" and [x["start"] for x in lift["scenes"]] == [0, 3.5, 10.0], lift["scenes"]
    cut = {"fps": 30, "scenes": [{"id": "s01", "duration": 4.0}, {"id": "s02", "duration": 6.4, "beats": ["b01"]}, {"id": "s03", "duration": 4.0}]}
    assert snap(cut, beats, pin={"scene": "s03", "time": 10.0})[1] is None    # holding the pin would cut 0.4 s of narration: not pinned
    plain = {"fps": 30, "scenes": [{"id": "s01", "duration": 3.4}, {"id": "s02", "duration": 3.0}]}
    snap(plain, [{"time": 0.5 * i, "strength": 1} for i in range(20)])              # a hyperframes beats file: no bars, 0.3 s window
    assert plain["scenes"][0]["duration"] == 3.5, plain
    print("beat_snap self-test: OK (bar line beats a nearer beat, narrated scenes only grow, the pinned lift holds, plain beats file still snaps)")


if __name__ == "__main__":
    main()
