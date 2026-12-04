#!/usr/bin/env python3
# Copyright Tejas Makwana, motionmaxxing (github.com/Tejashmakwana/motionmaxxing), Apache License 2.0.
# Adapted for video-studio-judge: storyboard scene boundaries replace render.mjs events as the cuts, output goes to
# videos/<slug>/review/ (gates.json there, images in review/look/), gates.json also lists cuts, stills and the end hold.
# See ../licenses/motionmaxxing-LICENSE and ../licenses/motionmaxxing-NOTICE.
"""look.py - make a finished render inspectable: contact sheet, cuts, frozen stretches, end hold, pre-cut frames, loudness. stdlib + ffmpeg.

Usage:
  python3 look.py film.mp4 [--out review] [--storyboard storyboard.json] [--frames 16] [--scene 0.3] [--scene-low 0.12]
                  [--freeze-min 0.6] [--hold-warn 1.4] [--hold-eps 0.35] [--shown 12]
                  [--expect S] [--expect-tol 0.15] [--expect-audio] [--min-shot 1.0] [--brief brief.md] [--strict]
  python3 look.py --self-test

Cuts - two sources, the storyboard wins:
  1. STORYBOARD (authoritative). With --storyboard, every scene start after 0 is a cut. Detection still runs and anything it
     finds that the storyboard does not explain is listed as a cross-check (a cut inside a scene, or a scene that drifted).
  2. DETECTION (no storyboard). A cut is a frame where (a) ffmpeg scene score >= --scene, or (b) scene >= --scene-low AND the picture is
     structurally different from the previous frame (luma correlation < 0.7) AND the change is abrupt (not a multi-frame animation), or (c) a pixel-difference spike (>= 2.5x the median of
     the neighbouring frame diffs, mean |diff| >= 5/255 on a 96x54 luma) with correlation < 0.6. (c) catches cuts between
     similar-toned shots that the scene score misses; the correlation test rejects fast pushes/zooms of one picture. Candidates
     within 3 frames of each other are merged (strongest kept).

Writes (nothing per-frame ever touches the disk; frames are tiled inside ffmpeg):
  <out>/gates.json      the gates below plus cuts, stills, end hold, motion and loudness as JSON
  <out>/look/sheet.jpg  contact sheet, N evenly spaced frames (4 columns) with timecodes burned in
  <out>/look/cuts.txt   cut times (s, frame, timecode, source)
  <out>/look/still.txt  stretches >= --freeze-min seconds where the picture does not change (ffmpeg freezedetect)
  <out>/look/mid.jpg    frames 2 frames BEFORE each cut (max --shown) - where broken transitions hide
  <out>/look/strips.jpg one row per cut (max --shown): frames cut-1 | cut | cut+1
Report adds: longest static-ish stretch (content diff < --hold-eps /255), the final shot (last cut -> end) and the END HOLD:
how long the picture is unchanged at the end (trailing frames with content diff < --hold-eps).
CONTENT DIFF: the summed |frame diff| divided by the pixels above the black level (frame minimum + 8) in either frame, with a 1 %
  floor. A camera drifting over a mostly black space frame reads as moving; a bright frame gives the plain mean diff.
--hold-warn S (default 1.4, 0 = off) prints a WARNING when the end hold exceeds S seconds.
GATES block (printed last, also written to <out>/gates.json): the gates this script can compute from the finished file.
  G0 render exists: decodes, is not blank (>= 5 % of frames have picture content), moves (>= 5 % of frames change, content diff), duration matches
     --expect S (+-0.15 s, --expect-tol; default the storyboard total) when given, an audio stream exists when --expect-audio.
  G2 no empty frame: a run of MORE than 3 consecutive frames that are one flat field (luma std < 1.5 and range < 8 on the 96x54 analysis
     frame) is a FAIL with its times; runs of <= 3 frames (a dip inside a transition) are ignored.
  G3 end card: the picture-unchanged end hold must be <= --hold-warn (1.4 s); a hold under 0.6 s is a NOTE (the film ends mid-motion:
     fine when intended); the final shot (last cut -> end) must be <= 25 % of the film.
  G6 readable pace: every visual change counts here, storyboard cuts and detected ones inside scenes alike (a field that changes
     colour on every beat is a cut to the eye). Shots shorter than --min-shot (1.0 s) in a run of 3 or more are a strobe. One strobe
     of at most 2 s is a NOTE (a textless montage of range is allowed once); a longer one, a second one, or more than 30 % of all
     shots under --min-shot (6 shots or more) is a FAIL with the times.
  G7 frame use: on the analysis frame a row or column is empty when it is one flat field (luma range < 8). A frame wastes an edge
     when the empty rows (or columns) in a row from that edge cover a third of the frame or more while the rest holds the
     picture. FAIL when one edge is wasted in more than half of the film (a vertical video with everything in the top 60 %),
     or, with a storyboard, when a scene wastes an edge for over 80 % of its frames (the scene is named). Whole-frame flat fields are G2's,
     not counted here. A textured or patterned ground is not flat, so decoration with no subject on it still passes.
  G8 seams (only when a storyboard scene declares "seam"): a seam declared match or cover is meant to hide the cut, so the picture
     must carry across it: luma correlation between the frames on both sides of the scene start >= 0.6. Measured on shipped films,
     a band sweeping over a hard cut reads 0.03-0.24 and a device that stays put 0.72-0.99. hard seams are not measured.
  G1 (proof readable), G4 (one hero per frame) are judged by judge.py and by eye on sheet.jpg; G5 (no page chrome) is lint.mjs.
AUDIO block (when the film has sound): integrated LUFS / LRA / true peak (peak above -1 dBTP is flagged), audible span (leading and
  trailing silence, dropouts of digital silence in the middle), silent tail > 0.5 s at the end, and audio onsets next to the picture
  cuts (share of cuts that land within +-80 ms of a sound onset; pros land about a third of their cuts on a hit).
MOTION note: mean content diff (0-255 on the 96x54 analysis frame), plus the whole-frame mean. Human-made films: median 6.8,
  IQR 4.4-9.8. A QUESTION, never a gate: below the band ask what is alive between beats; above it ask whether the picture is too
  busy to read. With a brief (--brief, or brief.md next to --storyboard) the note reads Taste motion_intensity: 1-3 expects a
  calm film below the band, 8-10 a busy one above it.
Facts only, no scores. Exit: 0 ok, 1 failure, 2 bad usage, 3 a gate FAILed under --strict.
"""
from __future__ import annotations
import argparse, json, math, operator, os, re, shutil, subprocess, sys

FONTS = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Supplemental/Courier New.ttf",
         "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
AW, AH = 96, 54          # analysis resolution (luma)
ST = {}                  # per-frame luma stats filled by analyse(): mean, std, range, content area, empty edge bands
EDGE_MIN = 1 / 3         # G7: empty rows or columns in a row from one edge covering this share of the frame waste that edge
EDGE_FILM, EDGE_SCENE = 0.5, 0.8   # G7: share of the film's frames that FAILs; share of a scene's frames that names the scene
NOISE = 8                # luma steps above the frame's black level that count as picture content
MIN_AREA = 0.01          # content-area floor (share of the frame) so a few lit pixels cannot blow the normalised diff up
MERGE = 3                # frames: candidates closer than this are one cut
SEAM_CORR = 0.6          # G8: a match or cover seam whose frames correlate below this shows as a cut


def die(msg, code=1):
    print("error: " + msg, file=sys.stderr)
    sys.exit(code)


def ff(args, check=True):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y"] + args, capture_output=True, text=True)
    if check and r.returncode:
        die("ffmpeg failed: " + " ".join(args[:6]) + " ...\n" + r.stderr[-1000:])
    return r


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f], capture_output=True, text=True)
    if r.returncode:
        die("ffprobe cannot read %s: %s" % (f, r.stderr.strip()[:300]))
    return json.loads(r.stdout)


def tc(t):
    return "%d:%05.2f" % (int(t // 60), t % 60)


def drawtext_filter(font):
    if not font:
        return ""
    return ("drawtext=fontfile='%s':text='%%{pts\\:hms}':x=6:y=h-th-6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=4," % font)


def median(v):
    s = sorted(v)
    n = len(s)
    return 0.0 if not n else (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2)


def analyse(film):
    """One streamed pass over a tiny luma version of the film -> per-frame (mean |diff| to previous, luma correlation to previous,
    content diff: the summed |diff| divided by the pixels above the black level in either frame, so a slow camera move over a
    mostly black frame is not read as static; on a frame with no black area it equals the mean diff)."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", film, "-an", "-vf", "scale=%d:%d:flags=area,format=gray" % (AW, AH), "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size = AW * AH
    prev = None
    M, C, N = [], [], []
    sub, mul = operator.sub, operator.mul
    prev_stats = None
    ST.clear(); ST.update(mean=[], std=[], rng=[], area=[], edge=[])

    def lead(flat):                      # share of the axis that is empty in a row from its first line
        return next((i for i, f in enumerate(flat) if not f), len(flat)) / len(flat)
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        fr = buf
        mean = sum(fr) / size
        var = sum(map(mul, fr, fr)) - size * mean * mean
        lo = min(fr)
        ST["mean"].append(mean); ST["std"].append(math.sqrt(max(0.0, var) / size)); ST["rng"].append(max(fr) - lo)
        rf = [max(r) - min(r) < FLAT_RNG for r in (fr[y * AW:(y + 1) * AW] for y in range(AH))]
        cf = [max(c) - min(c) < FLAT_RNG for c in (fr[x::AW] for x in range(AW))]
        ST["edge"].append((lead(rf), lead(rf[::-1]), lead(cf), lead(cf[::-1])))     # top, bottom, left, right
        if prev is None:
            M.append(0.0); C.append(1.0); N.append(0.0); ST["area"].append(1.0)
        else:
            d = sum(map(abs, map(sub, fr, prev)))
            floor = min(lo, prev_lo) + NOISE
            area = bytes(map(max, fr, prev)).translate(bytes(int(v > floor) for v in range(256))).count(1)
            M.append(d / size)
            N.append(d / max(area, MIN_AREA * size))
            ST["area"].append(area / size)
            pm, pv = prev_stats
            if var < 1e-3 and pv < 1e-3:
                C.append(1.0 if abs(mean - pm) < 2 else 0.0)
            elif var < 1e-3 or pv < 1e-3:
                C.append(0.0)
            else:
                cov = sum(map(mul, fr, prev)) - size * mean * pm
                C.append(cov / math.sqrt(var * pv))
        prev, prev_stats, prev_lo = fr, (mean, var), lo
    p.wait()
    return M, C, N


def merge_frames(cands, gap=MERGE):
    """cands: [(frame, info[, strength])] -> non-max suppression: the strongest of every group closer than gap+1 frames survives
    (equal strength: the earlier one). Events carry no strength, so the first one wins."""
    order = sorted(cands, key=lambda x: (-(x[2] if len(x) > 2 else 0.0), x[0]))
    kept = []
    for c in order:
        if all(abs(c[0] - k[0]) > gap for k in kept):
            kept.append(c)
    return [(k[0], k[1]) for k in sorted(kept, key=lambda x: x[0])]


def detect(M, C, scene, scene_hi, scene_lo):
    n = len(M)
    cands = []
    for i in range(2, n):
        sc = scene.get(i, 0.0)
        strength = max(sc, min(1.0, M[i] / 150.0))
        if sc >= scene_hi:
            cands.append((i, "scene %.2f" % sc, strength)); continue
        before = median(M[max(1, i - 4):i])
        after = median(M[i + 1:i + 5]) if i + 1 < n else 0.0
        r = M[i] / (max(before, after) + 0.3)       # how much this frame stands out from its neighbours (an abrupt change, not an animation)
        if sc >= scene_lo and C[i] < 0.7 and M[i] >= 3.0 and r >= 1.8:
            cands.append((i, "scene %.2f + corr %.2f spike x%.1f" % (sc, C[i], r), strength)); continue
        if r >= 2.5 and M[i] >= 5.0 and C[i] < 0.6:
            cands.append((i, "pixel spike x%.1f diff %.1f corr %.2f scene %.2f" % (r, M[i], C[i], sc), strength))
    return merge_frames(cands)


def storyboard_cuts(path, fps, nframes):
    """Scene starts after 0 from storyboard.json -> [(frame, source)], plus the storyboard total."""
    try:
        sb = json.load(open(path))
    except (OSError, ValueError) as e:
        die("cannot read storyboard %s: %s" % (path, e), 2)
    out = []
    for sc in sb.get("scenes", []):
        fr = int(round(float(sc.get("start", 0)) * fps))
        if 0 < fr < nframes:
            out.append((fr, "scene %s" % sc.get("id", "?")))
    return merge_frames(out), sb.get("total")


def runs_below(M, eps):
    """[(first_frame, last_frame)] of consecutive frames (index>=1) whose diff to the previous frame is < eps."""
    out, s = [], None
    for i in range(1, len(M)):
        if M[i] < eps:
            s = i if s is None else s
        elif s is not None:
            out.append((s, i - 1)); s = None
    if s is not None:
        out.append((s, len(M) - 1))
    return out


# ------------------------------------------------------------------ gates + audio audit
HUMAN_MOTION = (6.8, 4.4, 9.8)    # median, Q1, Q3 of mean |frame diff| over human-made launch films (same 96x54 luma measure)
FLAT_STD, FLAT_RNG, FLAT_MAX_OK = 1.5, 8, 3


def audio_env(film, sr=8000, hop=0.01):
    """Mono 8 kHz decode -> RMS level in dBFS per 10 ms window. Pure python (array); ~0.3 s per 10 s of film."""
    import array
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", film, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True)
    raw = r.stdout[: len(r.stdout) // 2 * 2]
    a = array.array("h")
    a.frombytes(raw)
    n = int(sr * hop)
    env = []
    full = 32768.0 ** 2
    for i in range(0, len(a) - n + 1, n):
        seg = a[i:i + n]
        env.append(10 * math.log10(max(sum(x * x for x in seg) / n / full, 1e-12)))
    return env, hop


def audio_audit(film, dur, cut_times):
    env, hop = audio_env(film)
    if len(env) < 10:
        return None
    AUD, DIG = -50.0, -70.0
    idx = [i for i, v in enumerate(env) if v >= AUD]
    res = {"dur": dur, "env_n": len(env)}
    if not idx:
        res.update(audible=None, lead=dur, tail=dur, dropouts=[], onsets=[], silent=True)
        return res
    first, last = idx[0] * hop, (idx[-1] + 1) * hop
    # dropouts: digital silence (< -70 dB) of >= 0.25 s strictly between first and last audible
    drops, s0 = [], None
    for i in range(idx[0], idx[-1] + 1):
        if env[i] < DIG:
            s0 = i if s0 is None else s0
        elif s0 is not None:
            if (i - s0) * hop >= 0.25:
                drops.append((s0 * hop, i * hop))
            s0 = None
    # onsets: >= 8 dB above the median of the previous 70 ms, and above -38 dB; merged within 80 ms
    on = []
    for i in range(8, len(env) - 1):
        peak = max(env[i], env[i + 1])
        if peak >= -38 and peak - median(env[i - 8:i - 1]) >= 8 and env[i - 1] < peak - 3:
            t = i * hop
            if not on or t - on[-1] > 0.08:
                on.append(t)
    res.update(audible=(first, last), lead=first, tail=max(0.0, dur - last), dropouts=drops, onsets=on, silent=False)
    if cut_times and on:
        offs = []
        for c in cut_times:
            o = min(on, key=lambda x: abs(x - c))
            offs.append((c, o - c))
        res["cut_offsets"] = offs
    return res


def print_audio(res, loud, au, cut_times):
    if not au:
        return
    print("AUDIO")
    tp = loud.get("true_peak_dbfs") if loud else None
    flags = []
    try:
        if tp is not None and float(tp) > -1.0:
            flags.append("true peak %s dBFS is above -1 dBTP (inter-sample clipping risk on lossy encode)" % tp)
        lu = float(loud["integrated_lufs"]) if loud and loud.get("integrated_lufs") else None
        if lu is not None and not (-17.5 <= lu <= -11.5):
            flags.append("integrated %.1f LUFS is far from the -14 LUFS delivery target" % lu)
    except (TypeError, ValueError):
        pass
    if loud:
        print("  loudness   integrated %s LUFS   LRA %s LU   true peak %s dBFS" % (loud["integrated_lufs"], loud["lra_lu"], loud["true_peak_dbfs"]))
    if res is None:
        print("  (audio too short to analyse)")
    elif res["silent"]:
        print("  audible    NONE: the whole soundtrack is below -50 dBFS")
        flags.append("soundtrack is silent")
    else:
        a0, a1 = res["audible"]
        span = a1 - a0
        print("  audible    %.2f-%.2f s of %.2f s (%.0f %%)   lead silence %.2f s   tail silence %.2f s" % (a0, a1, res["dur"], 100 * span / res["dur"], res["lead"], res["tail"]))
        if res["tail"] > 0.5:
            flags.append("silent tail %.2f s at the end (> 0.5 s): the music ends early or the file is longer than the track; refit the music bed or end the picture sooner" % res["tail"])
        if res["lead"] > 0.5:
            flags.append("silence for the first %.2f s" % res["lead"])
        if res["dropouts"]:
            flags.append("digital-silence dropouts inside the film: " + ", ".join("%.2f-%.2f s" % d for d in res["dropouts"][:6]))
        on = res["onsets"]
        print("  onsets     %d sound onsets (>= 8 dB jump)%s" % (len(on), ": " + ", ".join("%.2f" % t for t in on[:16]) + (" ..." if len(on) > 16 else "") if on else ""))
        offs = res.get("cut_offsets")
        if offs:
            hit = [o for o in offs if abs(o[1]) <= 0.08]
            chance = min(1.0, len(on) * 0.16 / res["dur"])
            print("  cut sync   %d of %d cuts land within +-80 ms of a sound onset (%.0f %%; pros ~35 %%; chance level with %d onsets in %.0f s is ~%.0f %%)" % (len(hit), len(offs), 100.0 * len(hit) / len(offs), len(on), res["dur"], 100 * chance))
            near = [(c, d) for c, d in offs if 0.08 < abs(d) <= 0.3]
            if near:
                print("             near misses: " + ", ".join("cut %.2f s -> onset %+d ms" % (c, round(d * 1000)) for c, d in near[:8]) + "  (a hit 80-300 ms off the picture reads as late/early)")
        elif cut_times and not on:
            print("  cut sync   no onsets found: the sound has no hits to line up with the cuts")
    for f in flags:
        print("  FLAG       " + f)
    if not flags:
        print("  flags      none")


def pace_runs(cut_times, dur, min_shot):
    """Shot lengths between all cuts, and the runs of >= 3 consecutive shots shorter than min_shot as (start, end, count)."""
    b = [0.0] + sorted(cut_times) + [dur]
    shots = [(b[i], b[i + 1]) for i in range(len(b) - 1)]
    runs, cur = [], []
    for s_, e_ in shots + [(dur, dur + min_shot)]:   # sentinel closes the last run
        if e_ - s_ < min_shot:
            cur.append((s_, e_))
        else:
            if len(cur) >= 3:
                runs.append((cur[0][0], cur[-1][1], len(cur)))
            cur = []
    return shots, runs


def pace_gate(cut_times, dur, min_shot):
    shots, runs = pace_runs(cut_times, dur, min_shot)
    short = [x for x in shots if x[1] - x[0] < min_shot]
    st, why, allowed = "PASS", [], 0
    if runs:
        d = ", ".join("%.2f-%.2f s (%d shots)" % r_ for r_ in runs[:6])
        if len(runs) > 1 or any(e_ - s_ > 2.0 for s_, e_, _ in runs):
            st = "FAIL"; why.append("strobe of shots under %.1f s: %s; hold each change for its reading time and change on bars" % (min_shot, d))
        else:
            allowed = runs[0][2]   # the one allowed montage does not count toward the share below
            why.append("one strobe %s (NOTE: fine only as a textless montage)" % d)
    if len(shots) - allowed >= 6 and len(short) - allowed > 0.3 * (len(shots) - allowed):
        st = "FAIL"; why.append("%d of %d shots under %.1f s (> 30 %%)" % (len(short), len(shots), min_shot))
    if st == "PASS" and not runs:
        why.append("%d shots, %d under %.1f s, no strobe" % (len(shots), len(short), min_shot))
    return ("G6", "readable pace", st, "; ".join(why))


def compute_gates(a, dur, fps, nf, M, C, vs, au, cut_times, hold, final_dur, probe_ok=True, visual_cuts=None):
    G = []
    std, rng, mean = ST["std"], ST["rng"], ST["mean"]
    n = len(std)
    # ---- G0
    why, st = [], "PASS"
    nonflat = sum(1 for v in std if v >= FLAT_STD)
    moving = sum(1 for v in M[1:] if v >= 0.35)
    if n == 0 or nonflat < max(1, 0.05 * n):
        why.append("BLANK: only %d of %d frames have picture content (std >= %.1f)" % (nonflat, n, FLAT_STD)); st = "FAIL"
    if n and max(mean) < 3:
        why.append("all frames are black"); st = "FAIL"
    if n > 1 and moving < max(2, 0.05 * (n - 1)):
        why.append("NO MOTION: only %d of %d frames differ from the previous one" % (moving, n - 1)); st = "FAIL"
    if a.expect is not None:
        tol = a.expect_tol
        if abs(dur - a.expect) > tol:
            why.append("duration %.2f s but --expect %.2f s (+-%.2f)" % (dur, a.expect, tol)); st = "FAIL"
        else:
            why.append("duration %.2f s matches --expect %.2f s" % (dur, a.expect))
    else:
        why.append("duration %.2f s (not checked: no --expect)" % dur)
    if a.expect_audio:
        if not au:
            why.append("NO AUDIO STREAM but --expect-audio"); st = "FAIL"
        else:
            why.append("audio stream present")
    else:
        why.append("audio %s" % ("present" if au else "none (not required)"))
    G.append(("G0", "render exists", st, "; ".join(why)))
    # ---- G2: runs of > 3 flat frames
    runs, s0 = [], None
    for i in range(n):
        flat = std[i] < FLAT_STD and rng[i] < FLAT_RNG
        if flat:
            s0 = i if s0 is None else s0
        elif s0 is not None:
            runs.append((s0, i - 1)); s0 = None
    if s0 is not None:
        runs.append((s0, n - 1))
    bad = [(s, e) for s, e in runs if e - s + 1 > FLAT_MAX_OK]
    ign = [(s, e) for s, e in runs if e - s + 1 <= FLAT_MAX_OK]
    if bad:
        d = "; ".join("%.2f-%.2f s (%d f, luma %.0f)" % (s / fps, (e + 1) / fps, e - s + 1, mean[s]) for s, e in bad[:8])
        G.append(("G2", "no empty frame", "FAIL", "flat-field runs of > %d frames: %s" % (FLAT_MAX_OK, d)))
    else:
        G.append(("G2", "no empty frame", "PASS", "no run of > %d flat frames%s" % (FLAT_MAX_OK, ("; %d short dip(s) ignored: %s" % (len(ign), ", ".join("%.2fs" % (s / fps) for s, _ in ign[:6]))) if ign else "")))
    # ---- G3
    share = final_dur / dur if dur else 0
    st, why = "PASS", []
    if a.hold_warn > 0 and hold > a.hold_warn:
        st = "FAIL"; why.append("end hold %.2f s > %.2f s" % (hold, a.hold_warn))
    elif hold < 0.6:
        why.append("end hold %.2f s: ends mid-motion (NOTE: fine when intended)" % hold)
    else:
        why.append("end hold %.2f s (0.6-%.1f)" % (hold, a.hold_warn))
    if cut_times:
        if share > 0.25:
            st = "FAIL"; why.append("final shot %.2f s = %.0f %% of the film (> 25 %%)" % (final_dur, 100 * share))
        else:
            why.append("final shot %.2f s = %.0f %% of the film (<= 25 %%)" % (final_dur, 100 * share))
    else:
        why.append("no cuts: final-shot share not computed")
    G.append(("G3", "end card hold, CTA share", st, "; ".join(why)))
    G.append(pace_gate(cut_times if visual_cuts is None else visual_cuts, dur, a.min_shot))
    G.append(frame_use_gate(fps, getattr(a, "storyboard", None)))
    g8 = seam_gate(fps, C, getattr(a, "storyboard", None))
    if g8:
        G.append(g8)
    return G


def seam_gate(fps, C, storyboard=None):
    """G8: every scene whose storyboard row declares seam.type match or cover must not show as a cut. C[i] is the luma correlation
    of frame i with frame i-1; the lowest value within one frame of the scene start is the seam's. None when no scene declares a seam."""
    try:
        scenes = json.load(open(storyboard)).get("scenes", []) if storyboard else []
    except (OSError, ValueError):
        scenes = []
    seen, bad = 0, []
    for sc in scenes:
        kind = (sc.get("seam") or {}).get("type")
        fr = int(round(float(sc.get("start", 0)) * fps))
        if kind not in ("match", "cover") or not 1 <= fr < len(C):
            continue
        seen += 1
        c = min(C[max(1, fr - 1):fr + 2])
        if c < SEAM_CORR:
            bad.append("%s %s at %.2f s corr %.2f" % (sc.get("id", "?"), kind, fr / fps, c))
    if not seen:
        return None
    if bad:
        return ("G8", "seams", "FAIL", "the picture jumps on a seam meant to hide the cut (corr < %.1f): %s" % (SEAM_CORR, "; ".join(bad)))
    return ("G8", "seams", "PASS", "%d match or cover seam(s) carry the picture across the cut" % seen)


def frame_use_gate(fps, storyboard=None):
    """G7 from ST["edge"]: an edge wasted (EDGE_MIN of the frame or more empty from it) in over EDGE_FILM of the film's frames,
    or in over EDGE_SCENE of one storyboard scene's frames."""
    names = ("top", "bottom", "left", "right")
    live = [e for e in ST["edge"] if e[0] < 1]                      # whole-frame flat fields are G2's
    if not live:
        return ("G7", "frame use", "PASS", "no picture frames to measure")
    share = [sum(1 for e in live if e[k] >= EDGE_MIN) / len(live) for k in range(4)]
    k = max(range(4), key=lambda i: share[i])
    depth = median([e[k] for e in live if e[k] >= EDGE_MIN]) * 100 if share[k] else 0
    why = ["%s %d %% of the frame empty in %.0f %% of the film" % (names[k], depth, 100 * share[k])] if share[k] >= 0.05 else ["every edge in use"]
    scenes = []
    if storyboard:
        try:
            scenes = json.load(open(storyboard)).get("scenes", [])
        except (OSError, ValueError):
            pass
    named = False
    for sc in scenes:
        a = int(round(float(sc.get("start", 0)) * fps))
        fr = [e for e in ST["edge"][a:a + int(round(float(sc.get("duration", 0)) * fps))] if e[0] < 1]
        bad = [names[i] for i in range(4) if fr and sum(1 for e in fr if e[i] >= EDGE_MIN) / len(fr) > EDGE_SCENE]
        if bad:
            named = True
            why.append("%s: %s" % (sc.get("id", "?"), "+".join(bad)))
    return ("G7", "frame use", "FAIL" if named or share[k] > EDGE_FILM else "PASS", "; ".join(why))


def taste_intensity(path):
    """brief.md Taste motion_intensity (1-10) or None."""
    try:
        m = re.search(r"motion_intensity\W{0,4}(\d+)", open(path).read())
    except OSError:
        return None
    return int(m.group(1)) if m else None


def print_gates(G, M, fps, raw=None, intensity=None):
    print("GATES")
    for gid, name, st, why in G:
        print("  %s %-26s %-4s  %s" % (gid, name, st, why))
    print("  G1 proof readable / G4 one hero per frame: judge.py and the sheet.   G5 no page chrome: node lint.mjs --project <hf dir>")
    if len(M) > 2:
        mm = sum(M[1:]) / (len(M) - 1)
        med, q1, q3 = HUMAN_MOTION
        band = "inside" if q1 <= mm <= q3 else ("below" if mm < q1 else "above")
        print("MOTION")
        area = sum(ST["area"][1:]) / (len(M) - 1) if ST.get("area") else 1.0
        print("  mean frame-to-frame luma change %.1f/255 over the picture content (%.0f %% of the frame on average; whole-frame mean %.1f/255)"
              % (mm, 100 * area, sum(raw[1:]) / (len(raw) - 1) if raw else mm))
        print("  human-made films: median %.1f, IQR %.1f-%.1f: %s the human band" % (med, q1, q3, band))
        if intensity is not None:
            print("  brief Taste motion_intensity %d/10: %s" % (intensity, "a calm film by design, so below the band is expected; check only that the slow motion never stops"
                  if intensity <= 3 else "a busy film by design, so above the band is expected" if intensity >= 8 else "the band applies"))
        if band == "below":
            print("  question: between the beats, what on screen is alive? (drift, creep, a caret, a loop), or is the film mostly held?")
        elif band == "above":
            print("  question: is the picture busy enough that the proof frame cannot be read? Which frame is the one to remember?")
        else:
            print("  question: is the motion spent where the story needs it, or spread evenly?")


def self_test():
    """Synthetic 6 s dark clips: a 6 px dot drifting 1 px a frame over black passes G3; the same clip frozen for its last 3 s fails."""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        moving, frozen = os.path.join(td, "moving.mp4"), os.path.join(td, "frozen.mp4")
        ff(["-v", "error", "-f", "lavfi", "-i", "color=black:s=320x180:r=30:d=6", "-f", "lavfi", "-i", "color=0xd0d0d0:s=6x6:r=30:d=6",
            "-filter_complex", "[0]drawbox=x=250:y=20:w=50:h=50:color=0x606060:t=fill,format=rgb24[bg];[1]format=rgb24[s];"
            "[bg][s]overlay=x='20+n':y=120:format=rgb,format=yuv420p", moving])
        ff(["-v", "error", "-i", moving, "-vf", "trim=duration=3,tpad=stop_mode=clone:stop_duration=3,format=yuv420p", frozen])
        M, _, N = analyse(moving)
        assert max(M) < 0.35 < min(N[1:]), (max(M), min(N[1:]))       # whole-frame diff reads static, content diff does not
        got = {}
        for f in (moving, frozen):
            out = f[:-4]
            r = subprocess.run([sys.executable, os.path.abspath(__file__), f, "--out", out], capture_output=True, text=True)
            assert r.returncode == 0, r.stderr[-500:]
            g = json.load(open(os.path.join(out, "gates.json")))
            got[os.path.basename(f)] = {x["id"]: x["status"] for x in g["gates"]}, g["end_hold"]
        assert got["moving.mp4"][0]["G3"] == "PASS" and got["moving.mp4"][0]["G0"] == "PASS", got
        assert got["frozen.mp4"][0]["G3"] == "FAIL" and got["frozen.mp4"][1] >= 2.5, got
        full = os.path.join(td, "full.mp4")                           # a picture that reaches every edge
        ff(["-v", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=30:d=2", "-pix_fmt", "yuv420p", full])
        analyse(full)
        assert frame_use_gate(30)[2] == "PASS", frame_use_gate(30)
        top = os.path.join(td, "top.mp4")                             # everything in the top half of the frame, bottom half flat
        ff(["-v", "error", "-f", "lavfi", "-i", "color=0xf2f2ea:s=180x320:r=30:d=3", "-f", "lavfi", "-i", "color=0x202020:s=60x60:r=30:d=3",
            "-filter_complex", "[0][1]overlay=x='10+n':y=40,format=yuv420p", top])
        analyse(top)
        g7 = frame_use_gate(30)
        assert g7[2] == "FAIL" and g7[3].startswith("bottom"), g7
        jump, sb = os.path.join(td, "jump.mp4"), os.path.join(td, "sb.json")   # 1 s of one picture, then a different one: a hard cut at 1.0 s
        ff(["-v", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=30:d=1", "-f", "lavfi", "-i", "smptebars=s=180x320:r=30:d=1",
            "-filter_complex", "[0][1]concat=n=2:v=1,format=yuv420p", jump])
        _, C, _ = analyse(jump)
        seam = lambda kind, start: json.dump({"scenes": [{"id": "s01", "start": 0}, {"id": "s02", "start": start, "seam": {"type": kind}}]}, open(sb, "w"))
        seam("match", 1.0)
        assert seam_gate(30, C, sb)[2] == "FAIL", seam_gate(30, C, sb)             # declared match, but the picture jumps
        seam("match", 0.5)
        assert seam_gate(30, C, sb)[2] == "PASS", seam_gate(30, C, sb)             # the same picture on both sides
        seam("hard", 1.0)
        assert seam_gate(30, C, sb) is None                                         # hard seams are not measured
    print("self-test: ok (content diff on a dark drift, G3 pass on the drift, G3 fail on a 3 s frozen tail, G7 fail on an empty bottom half, G8 fail on a jump declared match)")
    return 0


def main():
    if "--self-test" in sys.argv[1:]:
        sys.exit(self_test())
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film")
    ap.add_argument("--out", default="review", help="review dir: gates.json here, images in <out>/look/")
    ap.add_argument("--storyboard", help="storyboard.json: scene starts are the cuts, total is the default --expect")
    ap.add_argument("--brief", help="brief.md for the Taste motion_intensity note (default: brief.md next to --storyboard)")
    ap.add_argument("--frames", type=int, default=16)
    ap.add_argument("--scene", type=float, default=0.3, help="scene score that alone makes a cut")
    ap.add_argument("--scene-low", type=float, default=0.12, help="lower scene score that counts when the picture also changed structurally")
    ap.add_argument("--freeze-min", type=float, default=0.6)
    ap.add_argument("--hold-warn", type=float, default=1.4, help="warn when the end hold exceeds this many seconds (0 = off)")
    ap.add_argument("--hold-eps", type=float, default=0.35, help="mean |frame diff| (0-255, 96x54 luma) below which the picture counts as held")
    ap.add_argument("--shown", type=int, default=12, help="max cuts shown in mid.jpg / strips.jpg")
    ap.add_argument("--expect", type=float, default=None, help="G0: expected film duration in seconds")
    ap.add_argument("--expect-tol", type=float, default=0.15, help="G0: duration tolerance in seconds")
    ap.add_argument("--expect-audio", action="store_true", help="G0: the film must contain an audio stream")
    ap.add_argument("--min-shot", type=float, default=1.0, help="G6: shots shorter than this, 3 or more in a row, are a strobe")
    ap.add_argument("--strict", action="store_true", help="exit 3 when any gate FAILs")
    a = ap.parse_args()
    if not os.path.isfile(a.film):
        die("film not found: " + a.film, 2)
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            die(t + " not found")
    review, a.out = a.out, os.path.join(a.out, "look")
    os.makedirs(a.out, exist_ok=True)
    font = next((f for f in FONTS if os.path.exists(f)), None)
    has_drawtext = " drawtext " in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    if not font or not has_drawtext:
        font = None
        print("warn: %s; sheets will have no timecodes" % ("ffmpeg has no drawtext filter (built without freetype)" if has_drawtext is False else "no font found"), file=sys.stderr)

    info = probe(a.film)
    vs = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    if not vs:
        die("no video stream in " + a.film)
    dur = float(info["format"].get("duration") or vs.get("duration") or 0)
    n_, d_ = (vs.get("avg_frame_rate") or "0/1").split("/")
    fps = float(n_) / float(d_) if float(d_) else 0.0
    if dur <= 0 or fps <= 0:
        die("cannot determine duration/fps")
    nframes = int(vs.get("nb_frames") or round(dur * fps))
    W, H = vs["width"], vs["height"]

    # ---- contact sheet (frame-number select = exact, evenly spaced, centred in their slots)
    N = max(1, min(a.frames, nframes))
    idx = sorted({min(nframes - 1, int((k + 0.5) * nframes / N)) for k in range(N)})
    sel = "+".join("eq(n\\,%d)" % i for i in idx)
    cols = 4 if len(idx) > 4 else len(idx)
    rows = math.ceil(len(idx) / cols)
    tw = 480 if cols >= 4 else 640
    ff(["-i", a.film, "-an", "-vf", "select='%s',%sscale=%d:-2,tile=%dx%d:padding=4:margin=4:color=0x111111" % (sel, drawtext_filter(font), tw, cols, rows),
        "-frames:v", "1", "-q:v", "3", "-fps_mode", "passthrough", os.path.join(a.out, "sheet.jpg")])

    # ---- one decode pass: scene scores + freezedetect;  one tiny-luma pass: frame diffs + correlation
    r = ff(["-i", a.film, "-an", "-vf", "freezedetect=n=-50dB:d=%s,select='gte(scene\\,0)',metadata=print:file=-" % a.freeze_min, "-f", "null", "-"])
    scene, cur = {}, None
    for ln in r.stdout.splitlines():
        m = re.match(r"frame:(\d+)", ln)
        if m:
            cur = int(m.group(1))
        m = re.search(r"scene_score=([\d.]+)", ln)
        if m and cur is not None:
            scene[cur] = float(m.group(1))
    frozen, cur = [], None
    for kind, val in re.findall(r"freeze_(start|end): ([\d.]+)", r.stderr):
        v = float(val)
        if kind == "start":
            cur = v
        elif cur is not None:
            frozen.append((cur, v)); cur = None
    if cur is not None:
        frozen.append((cur, dur))
    frozen = [(s, e) for s, e in frozen if e - s >= a.freeze_min]
    M, C, N = analyse(a.film)
    if len(M) < 2:
        die("could not decode frames for analysis")
    nf = len(M)

    # ---- cuts
    detected = detect(M, C, scene, a.scene, a.scene_low)
    ev_path = a.storyboard
    ev_cuts, sb_total = storyboard_cuts(ev_path, fps, nf) if ev_path else ([], None)
    if a.expect is None and sb_total:
        a.expect = float(sb_total)
    cut_list = ev_cuts if ev_cuts else detected          # [(frame, source)]
    source = "storyboard" if ev_cuts else "detected"
    cuts = [f / fps for f, _ in cut_list]
    unexplained = []
    if ev_cuts:
        evf = [f for f, _ in ev_cuts]
        unexplained = [(f, s) for f, s in detected if min(abs(f - e) for e in evf) > MERGE]

    with open(os.path.join(a.out, "cuts.txt"), "w") as f:
        f.write("# cuts from %s%s (time s, frame, timecode, source)\n" % (source, " " + ev_path if ev_cuts else " scene>=%s | scene>=%s+structure | pixel spike" % (a.scene, a.scene_low)))
        for (fr, s) in cut_list:
            f.write("%.3f\tframe %d\t%s\t%s\n" % (fr / fps, fr, tc(fr / fps), s))
        if not cut_list:
            f.write("none\n")
        if unexplained:
            f.write("# detected but not in storyboard:\n")
            for fr, s in unexplained:
                f.write("%.3f\tframe %d\t%s\t%s\n" % (fr / fps, fr, tc(fr / fps), s))
    with open(os.path.join(a.out, "still.txt"), "w") as f:
        f.write("# stretches >= %.2fs with no picture change (start end duration)\n" % a.freeze_min)
        for s, e in frozen:
            f.write("%.3f\t%.3f\t%.2f\n" % (s, e, e - s))
        if not frozen:
            f.write("none\n")

    # ---- mid.jpg (2 frames before each cut) and strips.jpg (cut-1 | cut | cut+1)
    shown = [f for f, _ in cut_list]
    if len(shown) > a.shown:
        shown = [shown[int(i * len(shown) / a.shown)] for i in range(a.shown)]
    mid, strips = os.path.join(a.out, "mid.jpg"), os.path.join(a.out, "strips.jpg")
    for p in (mid, strips):
        if os.path.exists(p):
            os.remove(p)
    if shown:
        before = sorted({max(0, f - 2) for f in shown})
        sel = "+".join("eq(n\\,%d)" % i for i in before)
        c = min(len(before), 6)
        ff(["-i", a.film, "-an", "-vf", "select='%s',%sscale=320:-2,tile=%dx%d:padding=4:margin=4:color=0x111111" % (sel, drawtext_filter(font), c, math.ceil(len(before) / c)),
            "-frames:v", "1", "-q:v", "3", "-fps_mode", "passthrough", mid])
    srows = [f for f in shown if 1 <= f <= nf - 2]
    if srows:
        sel = "+".join("eq(n\\,%d)" % i for f in srows for i in (f - 1, f, f + 1))
        ff(["-i", a.film, "-an", "-vf", "select='%s',%sscale=256:-2,tile=3x%d:padding=3:margin=4:color=0x111111" % (sel, drawtext_filter(font), len(srows)),
            "-frames:v", "1", "-q:v", "3", "-fps_mode", "passthrough", strips])

    # ---- static-ish stretches and the end hold
    runs = runs_below(N, a.hold_eps)
    longest = max(runs, key=lambda r_: r_[1] - r_[0], default=None)
    hold = 0.0
    if runs and runs[-1][1] == nf - 1:
        hold = (nf - runs[-1][0]) / fps
    last_cut = max(cuts) if cuts else 0.0
    final_dur = dur - last_cut

    # ---- loudness
    loud = None
    if au:
        r = ff(["-i", a.film, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], check=False)
        s = r.stderr[r.stderr.rfind("Summary:"):]
        g = lambda p: (re.search(p, s) or [None, None])[1]
        loud = {"integrated_lufs": g(r"I:\s+(-?[\d.]+) LUFS"), "lra_lu": g(r"LRA:\s+([\d.]+) LU"), "true_peak_dbfs": g(r"Peak:\s+(-?[\d.]+) dBFS")}

    # ---- report
    print("file        %s" % a.film)
    print("duration    %.2fs   fps %.3f   size %dx%d   codec %s   frames %d" % (dur, fps, W, H, vs.get("codec_name"), nframes))
    lst = ", ".join("%.2f" % t for t in cuts[:20]) + (" ..." if len(cuts) > 20 else "")
    if ev_cuts:
        print("cuts        %d from storyboard (%s): %s" % (len(cuts), os.path.basename(ev_path), lst))
        print("detected    %d by analysis; %s" % (len(detected), ("not in storyboard: " + ", ".join("%.2f" % (f / fps) for f, _ in unexplained)) if unexplained else "all explained by storyboard"))
    else:
        print("cuts        %d detected (scene>=%.2f | scene>=%.2f+structure | pixel spike)%s" % (len(cuts), a.scene, a.scene_low, ": " + lst if cuts else ""))
    print("shot length mean %.2fs over %d shots" % (dur / (len(cuts) + 1), len(cuts) + 1))
    if cuts:
        bounds = [0.0] + cuts + [dur]
        ls = [bounds[i + 1] - bounds[i] for i in range(len(bounds) - 1)]
        print("            min %.2fs  max %.2fs" % (min(ls), max(ls)))
    print("still       %s" % ("; ".join("%.2f-%.2fs (%.2fs)" % (s, e, e - s) for s, e in frozen) if frozen else "no frozen stretch >= %.1fs" % a.freeze_min))
    if longest:
        s0, e0 = (longest[0] - 1) / fps, (longest[1] + 1) / fps
        print("static-ish  longest %.2f-%.2fs (%.2fs, content diff < %.2f/255; slow drift counts)" % (s0, e0, e0 - s0, a.hold_eps))
    else:
        print("static-ish  none (every frame changes by >= %.2f/255)" % a.hold_eps)
    print("final shot  %.2f-%.2fs (%.2fs)   end hold ~ %.2f s (picture unchanged for the last %d frames)" % (last_cut, dur, final_dur, hold, round(hold * fps)))
    if a.hold_warn > 0 and hold > a.hold_warn:
        print("WARNING     end hold %.2fs > %.2fs: the last element sits resolved from %.2fs to the end. Trim: ffmpeg -i %s -t %.2f -c copy trimmed.mp4  (or keep the exit moving)" % (hold, a.hold_warn, dur - hold, a.film, min(dur, dur - hold + 0.8)))
    if au:
        print("audio       %s %s Hz ch %s   integrated %s LUFS   LRA %s LU   true peak %s dBFS" % (au.get("codec_name"), au.get("sample_rate"), au.get("channels"), loud["integrated_lufs"], loud["lra_lu"], loud["true_peak_dbfs"]))
    else:
        print("audio       none")
    print("files       %s/gates.json  %s/sheet.jpg  cuts.txt  still.txt  %s" % (review, a.out, ("mid.jpg  " if shown else "(no mid.jpg: no cuts)") + ("strips.jpg" if srows else "")))

    # ---- audio audit, gates, motion note
    print()
    ares = audio_audit(a.film, dur, cuts) if au else None
    print_audio(ares, loud, au, cuts)
    visual = sorted(cuts + [fr / fps for fr, _ in unexplained])   # G6 sees every change, inside scenes too
    G = compute_gates(a, dur, fps, nf, N, C, vs, au, cuts, hold, final_dur, visual_cuts=visual)
    brief = a.brief or (os.path.join(os.path.dirname(os.path.abspath(a.storyboard)), "brief.md") if a.storyboard else None)
    intensity = taste_intensity(brief) if brief else None
    print_gates(G, N, fps, M, intensity)
    mm = sum(M[1:]) / max(1, len(M) - 1)
    mn = sum(N[1:]) / max(1, len(N) - 1)
    with open(os.path.join(review, "gates.json"), "w") as f:
        json.dump({"film": os.path.abspath(a.film), "duration": dur, "fps": fps, "size": [W, H],
                   "status": "FAIL" if any(st == "FAIL" for _, _, st, _ in G) else "PASS",
                   "gates": [{"id": g, "name": n, "status": st, "detail": w} for g, n, st, w in G],
                   "cuts": [{"t": round(fr / fps, 3), "frame": fr, "source": s_} for fr, s_ in cut_list],
                   "unexplained_cuts": [{"t": round(fr / fps, 3), "frame": fr, "source": s_} for fr, s_ in unexplained],
                   "still": [[round(s_, 3), round(e_, 3)] for s_, e_ in frozen], "end_hold": round(hold, 3),
                   "motion_mean_luma_diff": round(mm, 2), "motion_mean_content_diff": round(mn, 2),
                   "content_area": round(sum(ST["area"][1:]) / max(1, len(N) - 1), 3), "motion_intensity": intensity, "human_band": {"median": HUMAN_MOTION[0], "q1": HUMAN_MOTION[1], "q3": HUMAN_MOTION[2]},
                   "audio": ({k: v for k, v in ares.items() if k not in ("env_n",)} if ares else None), "loudness": loud}, f, indent=1)
    if a.strict and any(st == "FAIL" for _, _, st, _ in G):
        sys.exit(3)


if __name__ == "__main__":
    main()
