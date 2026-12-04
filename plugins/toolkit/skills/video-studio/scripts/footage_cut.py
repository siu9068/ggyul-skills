#!/usr/bin/env python3
"""Cut one footage segment into a clip, re-pacing the frames the recorder delivered unevenly.

usage: footage_cut.py <recording.mp4> --in <s> --out <s> --speed <x> --fps <storyboard fps> -o <clip.mp4>
                      [--post <ffmpeg filter applied last, e.g. an App Store crop>]

`simctl recordVideo` stamps frames when they arrive, and on busy screens (games, Canvas, physics) they
arrive in bursts: 150-250 ms of nothing, then several frames 1-3 ms apart. Resampling that to a fixed
rate (`fps=60`, then `fps=30`) keeps one frame per slot and throws the burst away, so the clip holds and
jumps several times a second. This script reads the original take instead (`<flow>.mov` next to the
mp4, when there is one), keeps every frame that differs from the one before, and spaces them evenly
within each stretch of motion; a still of more than 0.5 s stays where it was, so taps and screen
changes keep their timing. Footage without a `.mov` (web flows) goes through the same path.
A slow take (`<flow>.json` has `time_scale` below 1) keeps every frame at its real time instead: its
frames already arrive steadily, and even spacing would bend its time (a 20 fps game clock under 60 fps
SwiftUI animation plays the race 1.36x fast and the heartbeat slow).
Prints one JSON line: distinct frames per clip second, and stalls left in the clip (holds of 50-300 ms
inside motion that end in a jump; 0 or 1 is clean). Run with --selfcheck to test the pacing and detector.
"""
import bisect
import json
import os
import re
import statistics
import subprocess
import sys

STILL, MOVING, RUN_BREAK = 0.15, 0.5, 0.5  # mean abs luma diff at 320 px wide; seconds


def segment(ss, to):
    # simctl's .mov stores frames out of order by seconds, and input seek (-ss before -i) on it can land
    # tens of seconds early (a ranking screen at 272.85 s came back as the slam screen before it). Decode
    # from the start and trim on real pts instead: slower for late segments, always the right frames.
    return f"trim=start={ss}:end={to},setpts=PTS-STARTPTS"


def probe(path, ss, to, full=False):
    """Per-frame (pts, diff to previous frame) for the segment, every frame the decoder emits."""
    cmd = ["ffmpeg", "-v", "quiet", "-i", path, "-fps_mode", "passthrough",
           "-vf", segment(ss, to) + ",scale=320:-2,format=gray,tblend=all_mode=difference,signalstats,"
           "metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"]
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    pts = [float(t) for t in re.findall(r"pts_time:([0-9.]+)", out)]
    d = [float(v) for v in re.findall(r"YAVG=([0-9.]+)", out)]
    # tblend emits nothing for the first frame: it is distinct by definition.
    return [0.0] + pts, [99.0] + d


def pace(pts, d, even=True):
    """Indices of distinct frames and their evenly spaced times, one linear ramp per stretch of motion."""
    keep = [i for i, v in enumerate(d) if v >= STILL]
    times = [pts[i] for i in keep]
    if not even:
        return keep, times
    out, a = [], 0
    for b in range(1, len(keep) + 1):
        if b == len(keep) or times[b] - times[b - 1] > RUN_BREAK:
            n = b - a
            for k in range(n):
                out.append(times[a] + (times[b - 1] - times[a]) * (k / (n - 1) if n > 1 else 0))
            a = b
    return keep, out


def stalls(d, fps):
    moving = [v for v in d if v >= MOVING]
    if not moving:
        return 0
    jump = 2 * statistics.median(moving)
    n, i = 0, 1
    while i < len(d):
        if d[i] < STILL and d[i - 1] >= MOVING:
            j = i
            while j < len(d) and d[j] < STILL:
                j += 1
            if j < len(d) and 0.05 <= (j - i) / fps <= 0.3 and d[j] >= jump:
                n += 1
            i = j
        i += 1
    return n


def size(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return tuple(int(x) for x in r.split(",")[:2])


def selfcheck():
    # burst delivery: frames every 33 ms, then a 200 ms gap, then 5 frames 2 ms apart
    pts = [k * 0.033 for k in range(10)] + [0.497 + k * 0.002 for k in range(5)] + [0.6 + k * 0.033 for k in range(5)]
    keep, t = pace(pts, [1.0] * len(pts))
    steps = [b - a for a, b in zip(t, t[1:])]
    assert max(steps) - min(steps) < 1e-9, steps
    # a long still keeps the change after it in place
    keep, t = pace([0.0, 0.03, 0.06, 2.0, 2.03], [99, 1, 1, 9, 1])
    assert t[3] == 2.0, t
    run = [1.2, 0.02] * 10
    assert stalls(run + [0.02] * 9 + [3.5] + run, 60) == 1
    assert stalls(run + [0.02] * 9 + [1.2] + run, 60) == 0
    assert stalls([0.0] * 60 + [9.0] + [0.0] * 60, 60) == 0
    # a slow take keeps real times
    assert pace(pts, [1.0] * len(pts), even=False)[1] == pts
    print("selfcheck ok")


def main():
    if "--selfcheck" in sys.argv:
        return selfcheck()
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if not a or opt("-o") is None or opt("--in") is None or opt("--out") is None:
        raise SystemExit(__doc__)
    src, t0, t1 = a[0], float(opt("--in")), float(opt("--out"))
    speed, fps, out = float(opt("--speed", 1)), float(opt("--fps", 30)), opt("-o")
    base = os.path.splitext(src)[0]
    meta = json.load(open(base + ".json")) if os.path.exists(base + ".json") else {}
    if os.path.exists(base + ".mov"):
        src = base + ".mov"
    pts, d = probe(src, t0, t1)
    keep, times = pace(pts, d, even=meta.get("time_scale", 1) >= 1)
    w, h = size(src)
    frame = w * h * 3 // 2
    n_out = round((t1 - t0) / speed * fps)
    picks = [keep[max(0, bisect.bisect_right(times, j * speed / fps) - 1)] for j in range(n_out)]

    dec = subprocess.Popen(["ffmpeg", "-v", "fatal", "-i", src, "-vf", segment(t0, t1), "-fps_mode",
                            "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}",
                            "-r", f"{fps:g}", "-i", "-"] + (["-vf", opt("--post")] if opt("--post") else []) +
                           ["-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    i, buf = -1, None
    for p in picks:
        while i < p:
            nxt = dec.stdout.read(frame)
            if len(nxt) < frame:  # decoder ended early: hold the last frame
                break
            buf, i = nxt, i + 1
        enc.stdin.write(buf)
    enc.stdin.close()
    dec.stdout.close()
    dec.wait()
    if enc.wait() != 0:
        raise SystemExit("encode failed")
    _, dout = probe(out, 0, 1e9)
    print(json.dumps({"clip": out, "source": os.path.basename(src),
                      "distinct_per_s": round(len(keep) * speed / (t1 - t0), 1), "stalls": stalls(dout[1:], fps)}))


if __name__ == "__main__":
    main()
