#!/usr/bin/env python3
"""judge.py - score each scene of a rendered video with a fresh-context LLM judge. stdlib + ffmpeg.

Usage:
  python3 judge.py <videos/slug> --video <mp4> [--video-start S] [--scenes s01,s03] [--backend claude|codex] [--target]
                   [--waive review/waived.json] [--max-rounds 3] [--max-gaps 3] [--jobs 3] [--model M] [--yes]
                   [--film-only | --no-film] [--baseline <older mp4>]
  python3 judge.py <videos/slug> --render-cmd [--scenes s05,s06]     print the hf draft render line, run nothing
  python3 judge.py --self-test

Without --yes it prints the plan (scenes, round numbers, how many headless LLM calls) and exits 0 without
calling anything: that is the confirmation gate. With --yes, per scene:
  1. frames: start, q1, mid, q3, end of the scene plus the frames on both sides of each cut (scene boundaries from
     storyboard.json, cuts inside the scene from review/gates.json) -> review/frames/<scene>-r<N>/*.png
  2. --target: review/target/<scene>.png made once with codex image generation (a real frame of the finished
     video, brand colours, no text); unavailable -> absolute mode, said in the output
  3. one judge call, fresh context: claude -p (default) or codex exec. The prompt lists the previous round's gaps as
     P1, P2, ... (not its JSON) and the judge first re-verifies each against the current frames as fixed | open | misread;
     waivers (review/waived.json) are listed as "do not raise again" and dropped from the reply's gaps. The reply is
     validated against schemas/verdict.schema.json, retried once with the error when invalid
  4. review/<scene>-r<N>.json, then review/verdict.md for all scenes with each scene's loop status:
     done (total >= 8) | continue | restructure (no +1 over 2 rounds, or a previous gap re-verified as open)
     | ask (restructured and still no +1, or the round cap is reached)
Rounds over --max-rounds are not run; the scene is reported as "ask" so the user decides.
Each verdict keeps at most --max-gaps gaps (the most severe first): a worker handed nine gaps fixed seven and the score
did not move, because the list buried the change that mattered.
Film call: when every scene of a full render is judged (no --scenes, no --video-start), one more call scores the film as
a whole from contact sheets of every scene (early, mid, late): one layout and type system, the arc with the sound off,
use of the frame, a look that is its own. No scene call can see these. It compares with the previous film round's sheets,
or with --baseline <older mp4> (an earlier version or an earlier video), and says better | same | worse.
--film-only runs just that one call; --no-film skips it. -> review/film/r<N>/*.jpg, review/film-r<N>.json
Last stdout line: one JSON summary {"ok", "calls", "scenes": [{scene, round, total, status, verdict}]}.
Exit: 0 ok (or plan printed), 1 a judge call failed twice, 2 bad usage.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCHEMA = SKILL / "schemas" / "verdict.schema.json"
PROMPT = SKILL / "references" / "judge-prompt.md"
FILM_SCHEMA = SKILL / "schemas" / "film.schema.json"
FILM_PROMPT = SKILL / "references" / "film-prompt.md"
FILM_MAXES = {"system": 3, "arc": 3, "frame": 2, "distinct": 2}
VERSUS = ("better", "same", "worse", "none")
FILM_GAPS = 5            # gaps kept from a film verdict
SHEET = 12               # frames per film contact sheet: 4 scenes of 3 frames
PORTRAIT_NOTE = ("This is a vertical video for a phone feed. The platform's own interface covers roughly the top 9 % and the bottom "
                 "31 % of the frame, so words and the subject belong between them: never ask to move text or the subject into "
                 "those bands. The picture still fills them with ground, texture or decoration; a flat empty band there is a gap.")
CATEGORIES = ("composition", "lighting", "craft", "details", "motion", "continuity", "brief")
PREV_STATUS = ("fixed", "open", "misread")
MAXES = {"composition": 3, "lighting": 3, "craft": 3, "details": 1}
BRIEF_KEYS = ("Mode", "Purpose", "Promise", "Structure", "Tone", "Brand", "Taste", "Signature device", "Angle")
ENGINE_HINTS = {
    "hyperframes": "a CSS property, GSAP tween (ease, duration, offset) or element in the scene's compositions/<id>.html; "
                   "with a technique, the video-studio-motion technique",
    "recording": "the footage segment in/out, crop, camera_plan zoom (one per scene, at most 1.3x on phone UI: do not ask for "
                 "a tighter crop than that), or the HyperFrames overlay on top of it",
    "blender": "a video-studio-blender flag (--move, --margin, --env, --bg, --samples, --dof, --glow, --body) or the custom bpy shot",
    "remotion": "the Remotion composition's props, springs or layout",
    "manim": "the Manim scene's objects, timing or camera",
    "isometric": "the video-studio-isometric scene: camera, objects, palette, motion",
    "three": "the video-studio-3dscene scene: camera, lights, materials, motion",
    "stock": "the video-studio-stock pick: its in and out points, crop, position or grade",
}
STOCK_RULE = ("This scene is real footage picked by video-studio-stock. Do not ask to replace it with real footage, a render or "
              "another clip, and do not score the footage's own content against a render. Judge only its composition (crop, "
              "framing, position), its in and out points, and how its grade matches the scenes on either side of its cuts.")
NO_TEXT = ("Absolutely no text, letters, numbers, words, logos, watermarks, user-interface elements, screens or charts anywhere "
           "in the image; typography and UI are added later in code.")


def die(msg, code=2):
    print("error: " + msg, file=sys.stderr)
    sys.exit(code)


# ------------------------------------------------------------------------------------------- validation
def validate(v, scene=None, rnd=None, prev_ids=None):
    """Return a list of problems with a verdict dict (empty = valid). Mirrors schemas/verdict.schema.json.
    prev_ids: the P-labels the reply must re-verify, each exactly once."""
    if not isinstance(v, dict):
        return ["verdict is not a JSON object"]
    errs = []
    keys = {"scene", "round", "previous", "scores", "total", "regressed", "gaps"}
    if set(v) != keys:
        errs.append("keys must be exactly %s, got %s" % (sorted(keys), sorted(v)))
    if not isinstance(v.get("scene"), str) or (scene and v.get("scene") != scene):
        errs.append("scene must be %r" % scene)
    if not isinstance(v.get("round"), int) or isinstance(v.get("round"), bool) or v.get("round", 0) < 1 or (rnd and v.get("round") != rnd):
        errs.append("round must be the integer %s" % rnd)
    sc = v.get("scores")
    if not isinstance(sc, dict) or set(sc) != set(MAXES):
        errs.append("scores must have exactly %s" % sorted(MAXES))
    else:
        for k, mx in MAXES.items():
            x = sc[k]
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= mx:
                errs.append("scores.%s must be a number 0-%d" % (k, mx))
    t = v.get("total")
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not 0 <= t <= 10:
        errs.append("total must be a number 0-10")
    elif not errs and abs(t - sum(sc.values())) > 0.051:
        errs.append("total %s is not the sum of the scores %s" % (t, round(sum(sc.values()), 2)))
    if not isinstance(v.get("regressed"), bool):
        errs.append("regressed must be true or false")
    pv = v.get("previous")
    if not isinstance(pv, list):
        errs.append("previous must be an array")
    else:
        for i, x in enumerate(pv):
            if not isinstance(x, dict) or set(x) != {"id", "status", "evidence"} or not isinstance(x["id"], str) \
                    or not re.match(r"^P\d+$", x["id"]) or x["status"] not in PREV_STATUS or not isinstance(x["evidence"], str):
                errs.append("previous[%d] must be {id: P<n>, status: %s, evidence: string}" % (i, "|".join(PREV_STATUS)))
        got = sorted(x.get("id") for x in pv if isinstance(x, dict) and isinstance(x.get("id"), str))
        if prev_ids is not None and got != sorted(prev_ids):
            errs.append("previous must re-verify each of %s exactly once, got %s" % (sorted(prev_ids), got))
    g = v.get("gaps")
    if not isinstance(g, list):
        errs.append("gaps must be an array")
    else:
        for i, x in enumerate(g):
            if not isinstance(x, dict) or set(x) != {"category", "where", "fix", "engine_hint"}:
                errs.append("gaps[%d] must have exactly category, where, fix, engine_hint" % i)
            elif x["category"] not in CATEGORIES or not all(isinstance(x[k], str) for k in ("where", "fix", "engine_hint")):
                errs.append("gaps[%d]: category one of %s, the rest strings" % (i, ", ".join(CATEGORIES)))
    return errs


def parse_reply(text):
    """The first {...} JSON object in a model reply (tolerates a code fence or prose around it)."""
    if isinstance(text, dict):
        return text
    s = (text or "").strip()
    try:
        return json.loads(s)
    except ValueError:
        pass
    a, b = s.find("{"), s.rfind("}")
    if a >= 0 and b > a:
        try:
            return json.loads(s[a:b + 1])
        except ValueError:
            return None
    return None


def validate_film(v, scene_ids=()):
    """Problems with a film verdict dict (empty = valid). Mirrors schemas/film.schema.json."""
    if not isinstance(v, dict):
        return ["verdict is not a JSON object"]
    errs = []
    keys = {"round", "scores", "total", "versus", "versus_evidence", "gaps"}
    if set(v) != keys:
        errs.append("keys must be exactly %s, got %s" % (sorted(keys), sorted(v)))
    sc = v.get("scores")
    if not isinstance(sc, dict) or set(sc) != set(FILM_MAXES):
        errs.append("scores must have exactly %s" % sorted(FILM_MAXES))
    else:
        for k, mx in FILM_MAXES.items():
            if isinstance(sc[k], bool) or not isinstance(sc[k], (int, float)) or not 0 <= sc[k] <= mx:
                errs.append("scores.%s must be a number 0-%d" % (k, mx))
    if v.get("versus") not in VERSUS or not isinstance(v.get("versus_evidence"), str):
        errs.append("versus must be one of %s with versus_evidence a string" % "|".join(VERSUS))
    g = v.get("gaps")
    if not isinstance(g, list):
        errs.append("gaps must be an array")
    else:
        for i, x in enumerate(g):
            if not isinstance(x, dict) or set(x) != {"category", "scenes", "fix"} or x["category"] not in FILM_MAXES \
                    or not isinstance(x["fix"], str) or not isinstance(x["scenes"], list) \
                    or not all(isinstance(q, str) and (not scene_ids or q in scene_ids) for q in x["scenes"]):
                errs.append("gaps[%d] must be {category: %s, scenes: [scene ids of this film], fix: string}" % (i, "|".join(FILM_MAXES)))
    return errs


# ------------------------------------------------------------------------------------------- loop status
def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def load_waivers(path):
    """[{scene, match, why}] from a human-checked waived.json; [] when there is no file."""
    if not path or not Path(path).exists():
        return []
    try:
        w = json.loads(Path(path).read_text())
    except (OSError, ValueError) as e:
        die("cannot read waivers %s: %s" % (path, e))
    if not isinstance(w, list) or not all(isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k].strip() for k in ("scene", "match", "why"))
                                          for x in w):
        die('waivers %s must be a JSON list of {"scene", "match", "why"} with non-empty strings' % path)
    return w


def waived(scene, gap, waivers):
    """A gap is waived when a waiver for its scene matches a substring of its fix or its category (case-insensitive)."""
    return any(w["scene"] == scene and (norm(w["match"]) in norm(gap["fix"]) or norm(w["match"]) in gap["category"]) for w in waivers)


def prev_gaps(v, waivers):
    """[(P-label, gap)] of verdict v for the next round to re-verify; the label is the gap's 1-based index in v, waived ones skipped."""
    return [("P%d" % (i + 1), g) for i, g in enumerate(v["gaps"]) if not waived(v["scene"], g, waivers)]


def repeated(cur, prev, waivers):
    """Gaps of prev that cur re-verified as open (and that are not waived). Fixed, misread and unverified gaps do not count."""
    gaps = dict(prev_gaps(prev, waivers))
    return [gaps[x["id"]] for x in cur.get("previous", []) if x["status"] == "open" and x["id"] in gaps]


def stalled(h, i, waivers=()):
    """Round index i (0-based) is stalled: no +1 over the two rounds before it, or a gap of round i-1 re-verified as open
    in a round that did not gain a point either. A scene that rose a full point is improving, whatever is still open:
    a gap often holds several asks, and one left undone used to send a +1.25 scene to restructure."""
    if i >= 2 and max(h[i]["total"], h[i - 1]["total"]) < h[i - 2]["total"] + 1:
        return True
    return i >= 1 and h[i]["total"] < h[i - 1]["total"] + 1 and bool(repeated(h[i], h[i - 1], waivers))


def loop_status(h, cap, waivers=()):
    """h = verdicts of one scene, round 1 first. done | continue | restructure | ask."""
    if not h:
        return "continue"
    if h[-1]["total"] >= 8:
        return "done"
    r = next((i for i in range(len(h)) if stalled(h, i, waivers)), None)
    if r is not None and r < len(h) - 1 and max(x["total"] for x in h[r + 1:]) < h[r]["total"] + 1:
        st = "ask"                    # the restructure did not buy a point
    elif r == len(h) - 1:
        st = "restructure"
    else:
        st = "continue"
    return "ask" if len(h) >= cap and st != "ask" else st


# ------------------------------------------------------------------------------------------- inputs
def brief_sections(text):
    out, cur = {}, None
    for ln in text.splitlines():
        m = re.match(r"^#{1,4}\s+(.+?)\s*$", ln)
        if m:
            cur = m.group(1).strip()
            out[cur] = []
        elif cur:
            out[cur].append(ln)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def brief_text(vdir):
    p = vdir / "brief.md"
    if not p.exists():
        return "(no brief.md)"
    sec = brief_sections(p.read_text())
    keep = [(k, sec[k]) for k in BRIEF_KEYS if sec.get(k)]
    return "\n".join("%s: %s" % (k, v.replace("\n", " ")) for k, v in keep) or "(brief.md has none of %s)" % ", ".join(BRIEF_KEYS)


def frame_plan(scenes, idx, fps, cuts):
    """[(label, frame)] for scene idx: start/q1/mid/q3/end, the neighbours across its two cuts, and cuts inside it (max 2)."""
    sc = scenes[idx]
    k0 = int(round(float(sc["start"]) * fps))
    k1 = max(k0, int(round((float(sc["start"]) + float(sc["duration"])) * fps)) - 1)
    out = []
    if idx > 0:
        out.append(("prev-last", k0 - 1))
    out += [("start", k0), ("q1", k0 + (k1 - k0) // 4), ("mid", (k0 + k1) // 2), ("q3", k0 + 3 * (k1 - k0) // 4), ("end", k1)]
    if idx < len(scenes) - 1:
        out.append(("next-first", k1 + 1))
    inner = [c for c in cuts if k0 + 2 < c < k1 - 2][:2]
    for c in inner:
        out += [("cut%d-before" % c, c - 1), ("cut%d-after" % c, c)]
    return sorted(out, key=lambda x: (x[1], x[0]))


def extract(video, frames, fps, dest, start=0.0):
    # -ss before -i drops frames with pts < t, so half a frame early lands exactly on frame k.
    # start: film time of the video's first frame (a partial render of some scenes); frame numbers stay film frames.
    dest.mkdir(parents=True, exist_ok=True)
    paths = []
    k_first = int(round(start * fps))
    for label, k in frames:
        if k < k_first:
            die("frame %d (%s) is before the video starts at %.3f s: render from one frame earlier" % (k, label, start))
        p = dest / ("%s-f%05d.png" % (label, k))
        if not p.exists():
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.4f" % max(0.0, (k - k_first - 0.5) / fps), "-i", str(video), "-frames:v", "1",
                                "-vf", "scale='min(1280,iw)':-2", str(p)], capture_output=True, text=True)
            if r.returncode or not p.exists():
                die("ffmpeg could not extract frame %d: %s" % (k, r.stderr.strip()[-300:]), 1)
        paths.append((label, p))
    return paths


def history(review, scene):
    h = []
    for p in sorted(review.glob("%s-r*.json" % scene), key=lambda q: int(re.search(r"-r(\d+)\.json$", q.name).group(1))):
        try:
            v = json.loads(p.read_text())
        except ValueError:
            continue
        if isinstance(v, dict):
            v.setdefault("previous", [])        # verdicts written before the re-verify protocol
        if not validate(v):
            h.append(v)
    return h


def draft_cmd(vdir, sb, scenes=None):
    """(argv, start) of the hf draft render for the primary language, run from $V/hf. --variables only when
    hf/variables/<lang>.json is a file. With scenes, only the span from one frame before the first of them to one
    frame after the last, so the cut neighbours are in it; start is that span's film time for --video-start."""
    lang = (sb.get("languages") or ["en"])[0]
    fps = float(sb.get("fps", 30))
    cmd = ["hf", "render"]
    vf = Path(vdir) / "hf" / "variables" / ("%s.json" % lang)
    if vf.is_file():
        cmd += ["--variables", vf.read_text().strip(), "--strict-variables"]
    cmd += ["--quality", "draft", "--fps", "%g" % fps]
    start, out = 0.0, "../review/draft.mp4"
    if scenes:
        sel = [s for s in sb["scenes"] if s["id"] in scenes]
        k0 = max(0, int(round(min(float(s["start"]) for s in sel) * fps)) - 1)
        k1 = int(round(max(float(s["start"]) + float(s["duration"]) for s in sel) * fps)) + 1
        start = k0 / fps
        cmd += ["--start", "%.4f" % start, "--end", "%.4f" % ((k1 + 1) / fps)]
        out = "../review/draft-%s.mp4" % "-".join(s["id"] for s in sel)
    return cmd + ["--output", out], start


# ------------------------------------------------------------------------------------------- prompt
def build_prompt(sc, rnd, frames, brief, target, prev, waivers, backend, max_gaps=3, portrait=False, earlier=()):
    """prev: {"verdict", "frames"} of the scene's last round or None; waivers: the scene's human-checked waivers."""
    tpl = PROMPT.read_text().split("\n---\n", 1)[1]
    if backend == "claude":
        note = "Open every PNG listed under FRAMES with the Read tool before you score (and the target and previous frames when given)."
    else:
        note = "The FRAMES images are attached in the order listed below%s." % (", then the target frame" if target else "")
    eng = sc.get("engine", "hyperframes")
    if prev:
        pv = prev["verdict"]
        listed = prev_gaps(pv, waivers)
        prev_block = "PREVIOUS round %d (total %s/10, its frames in %s for comparison) named these gaps:\n%s" % (
            pv["round"], pv["total"], prev["frames"],
            "\n".join("- %s [%s] %s: %s" % (pid, g["category"], g["where"], g["fix"]) for pid, g in listed) or "- none")
    else:
        prev_block = "PREVIOUS: none, this is round 1."
    if earlier:   # without this a fresh judge asked for a rim light in round 1, its removal in round 2 and the light again in round 3
        prev_block += ("\nEARLIER rounds asked for these changes and they were made. Do not ask to undo one unless the current frames "
                       "show a defect it causes, and then name that defect:\n" + "\n".join("- " + f for f in earlier))
    mine = [w for w in waivers if w["scene"] == sc["id"]]
    fill = {
        "IMAGES_NOTE": note,
        "SCENE_ID": sc["id"],
        "ROUND": str(rnd),
        "FRAMES": "\n".join("- %s: %s" % (lab, p) for lab, p in frames),
        "SCENE_JSON": json.dumps(sc, ensure_ascii=False),
        "BRIEF": brief,
        "TARGET_BLOCK": ("TARGET frame for this scene: %s. Score how close the scene's frames come to it: camera, framing and the "
                         "position and scale of every major element (composition), palette, exposure and contrast (lighting), "
                         "surfaces (craft), every small detail (details). The target is a guide, not the brief: where they "
                         "disagree, the brief wins." % target) if target else
                        "TARGET: none (absolute mode). Score against a finished professional piece in the brief's style.",
        "ENGINE_BLOCK": "ENGINE: %s.%s" % (eng, (" " + STOCK_RULE) if eng == "stock" else ""),
        "PREVIOUS_BLOCK": prev_block,
        "WAIVED_BLOCK": ("WAIVED: a person checked these and found them wrong or accepted. Do not raise a gap about them again:\n" +
                         "\n".join("- %s (%s)" % (w["match"], w["why"]) for w in mine)) if mine else "",
        "COMPOSITION_MODE": "Compare with the target frame." if target else "",
        "ENGINE": eng,
        "ENGINE_HINT": ENGINE_HINTS.get(eng, "the scene's engine worker"),
        "MAX_GAPS": str(max_gaps),
        "SAFE_NOTE": PORTRAIT_NOTE if portrait else "",
    }
    for k, v in fill.items():
        tpl = tpl.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
    if left:
        die("prompt template has unfilled fields: %s" % left, 1)
    return tpl


# ------------------------------------------------------------------------------------------- backends
def call_claude(prompt, cwd, model, timeout, schema=SCHEMA):
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--allowedTools", "Read",
           "--json-schema", schema.read_text(), "--no-session-persistence"]
    if model:
        cmd += ["--model", model]
    r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    try:
        out = json.loads(r.stdout)
    except ValueError:
        return None, "claude printed no JSON (exit %d): %s" % (r.returncode, (r.stderr or r.stdout)[-400:])
    if out.get("is_error"):
        return None, "claude error: %s" % str(out.get("result"))[:400]
    so = out.get("structured_output")
    return (so if isinstance(so, dict) else parse_reply(out.get("result"))), out.get("result")


def call_codex(prompt, cwd, images, model, timeout, schema=SCHEMA):
    with tempfile.TemporaryDirectory() as td:
        last = Path(td) / "last.txt"
        cmd = ["codex", "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-C", str(cwd),
               "--output-schema", str(schema), "-o", str(last)]
        if model:
            cmd += ["-m", model]
        for p in images:
            cmd += ["-i", str(p)]
        cmd.append("-")                              # prompt on stdin: -i takes several values and would eat it
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
        text = last.read_text() if last.exists() else ""
        if not text:
            return None, "codex wrote no final message (exit %d): %s" % (r.returncode, (r.stderr or r.stdout)[-400:])
        return parse_reply(text), text


def codex_image_ok():
    if not shutil.which("codex"):
        return False, "codex not on PATH"
    try:
        out = subprocess.run(["codex", "features", "list"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, "codex features list failed: %s" % e
    for ln in out.splitlines():
        parts = ln.split()
        if parts and parts[0] == "image_generation":
            return parts[-1] == "true", "image_generation is %s" % ("on" if parts[-1] == "true" else "off (codex features enable image_generation)")
    return False, "codex has no image_generation feature"


def make_target(sc, brief, size, base_frame, dest, model, timeout):
    """One target frame per scene, the way dream-loop asks for it: a real frame of the finished video, not concept art."""
    work = Path(tempfile.mkdtemp(prefix="%s-" % sc["id"], dir=str(dest.parent)))
    result = work / "result.png"
    shot = sc.get("shot") or {}
    spec = "\n".join([
        "Use your built-in image_gen tool to generate exactly ONE image, then copy the PNG to %s (absolute path) and print that path. "
        "Write no other files." % result,
        "What it is: the exact frame at the middle of this scene in the finished, professionally made video, as the video player "
        "shows it. A real rendered frame of the final video, not concept art, not a poster, not a cinematic still or an illustration "
        "of the idea. It will be used as a pixel target to match.",
        "Frame: %dx%d (%s)." % (size[0], size[1], "landscape" if size[0] > size[1] else "portrait" if size[1] > size[0] else "square"),
        "Scene: %s. Subject: %s. Purpose: %s. Shot size: %s. Camera: %s." % (
            sc.get("intent", ""), shot.get("subject", "-"), shot.get("purpose", "-"), shot.get("shot_size", "-"), shot.get("camera", "-")),
        "Brief: %s" % brief.replace("\n", "; "),
        "Use only the brand colours from the brief.",
        "The attached image is the current frame: keep its subject and layout idea and make it the refined, finished version, "
        "not a different scene.",
        "Constraints: " + NO_TEXT,
    ])
    cmd = ["codex", "exec", "--skip-git-repo-check", "--ephemeral", "-s", "workspace-write", "-C", str(work), "-i", str(base_frame)]
    if model:
        cmd += ["-m", model]
    cmd.append("-")
    try:
        subprocess.run(cmd, input=spec, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        pass
    got = result if result.exists() else next(iter(sorted(work.rglob("*.png"), key=lambda q: -q.stat().st_mtime)), None)
    if got:
        shutil.move(str(got), str(dest))
    shutil.rmtree(work, ignore_errors=True)
    return dest.exists()


# ------------------------------------------------------------------------------------------- the film as a whole
def film_frames(scenes, fps):
    """Three frame numbers per scene, in film order: early, mid, late (0.3 s inside each end, or a quarter of a short scene)."""
    out = []
    for sc in scenes:
        k0 = int(round(float(sc["start"]) * fps))
        k1 = max(k0, int(round((float(sc["start"]) + float(sc["duration"])) * fps)) - 1)
        pad = min(int(round(0.3 * fps)), (k1 - k0) // 4)
        out += [k0 + pad, (k0 + k1) // 2, k1 - pad]
    return out


def n_frames(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    try:
        return int(r.stdout.strip().split(",")[0])
    except ValueError:
        die("ffprobe could not count the frames of %s" % video, 1)


def make_sheets(video, frames, portrait, dest):
    """Tile the given frame numbers, in order, SHEET per image: 6 across for a vertical film, 3 for a wide one. One decode pass per sheet."""
    dest.mkdir(parents=True, exist_ok=True)
    cols, w = (6, 320) if portrait else (3, 480)
    paths = []
    for i in range(0, len(frames), SHEET):
        chunk = frames[i:i + SHEET]
        p = dest / ("sheet-%d.jpg" % (i // SHEET + 1))
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-an", "-vf",
                            "select='%s',scale=%d:-2,tile=%dx%d:padding=4:margin=4:color=0x111111"
                            % ("+".join("eq(n\\,%d)" % k for k in chunk), w, cols, -(-len(chunk) // cols)),
                            "-frames:v", "1", "-q:v", "3", "-fps_mode", "passthrough", str(p)], capture_output=True, text=True)
        if r.returncode or not p.exists():
            die("ffmpeg could not build %s: %s" % (p, r.stderr.strip()[-300:]), 1)
        paths.append(p)
    return paths


def baseline_frames(frames, total):
    """The same frame numbers when the older file is long enough to hold them (the same film, re-rendered); else evenly spaced."""
    if frames and max(frames) < total:
        return frames, True
    n = min(len(frames), 36) or 12
    return [min(total - 1, int((k + 0.5) * total / n)) for k in range(n)], False


def build_film_prompt(scenes, rnd, sheets, brief, portrait, older, prev_gaps_, backend):
    """older: {"sheets": [paths], "what": text} or None; prev_gaps_: the previous film round's gaps."""
    tpl = FILM_PROMPT.read_text().split("\n---\n", 1)[1]
    order = []
    for i, p in enumerate(sheets):
        ids = [sc["id"] for sc in scenes[i * SHEET // 3:(i + 1) * SHEET // 3]]
        order.append("- %s: %s" % (p, ", ".join(ids)))
    fill = {
        "IMAGES_NOTE": ("Open every image listed below with the Read tool before you score." if backend == "claude" else
                        "The images are attached in the order listed below: this film's sheets first, then the older version's."),
        "ROUND": str(rnd),
        "SHEETS": "\n".join(order),
        "SCENES": "\n".join("- %s (%s, %.1f s at %.1f s): %s" % (sc["id"], sc.get("engine", "hyperframes"), float(sc["duration"]),
                                                               float(sc["start"]), sc.get("intent", "")) for sc in scenes),
        "BRIEF": brief,
        "SAFE_NOTE": PORTRAIT_NOTE if portrait else "",
        "OLDER_BLOCK": ("OLDER VERSION to compare with (%s):\n%s" % (older["what"], "\n".join("- %s" % p for p in older["sheets"])))
                       if older else "OLDER VERSION: none. Set `versus` to \"none\".",
        "PREVIOUS_BLOCK": ("The previous film round named these gaps; say in `versus_evidence` which of them the current sheets "
                           "still show:\n" + "\n".join("- [%s] %s: %s" % (g["category"], ", ".join(g["scenes"]) or "whole film", g["fix"])
                                                        for g in prev_gaps_)) if prev_gaps_ else "",
        "MAX_GAPS": str(FILM_GAPS),
    }
    for k, v in fill.items():
        tpl = tpl.replace("{{%s}}" % k, v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
    if left:
        die("film prompt template has unfilled fields: %s" % left, 1)
    return tpl


def film_history(review):
    h = []
    for p in sorted(review.glob("film-r*.json"), key=lambda q: int(re.search(r"-r(\d+)\.json$", q.name).group(1))):
        try:
            v = json.loads(p.read_text())
        except ValueError:
            continue
        if not validate_film(v):
            h.append(v)
    return h


def judge_film(job, a):
    scenes, rnd, review = job["scenes"], job["round"], job["review"]
    prompt = build_film_prompt(scenes, rnd, job["sheets"], job["brief"], job["portrait"], job["older"], job["prev_gaps"], a.backend)
    images = job["sheets"] + (job["older"]["sheets"] if job["older"] else [])
    ids = [sc["id"] for sc in scenes]
    v, why = None, ""
    for attempt in (1, 2):
        p = prompt if attempt == 1 else prompt + "\n\nYour previous reply was not valid: %s\nReply again with only the JSON object." % why
        try:
            v, raw = (call_claude(p, review.parent, a.model, a.timeout, FILM_SCHEMA) if a.backend == "claude" else
                      call_codex(p, review.parent, images, a.model, a.timeout, FILM_SCHEMA))
        except subprocess.TimeoutExpired:
            v, raw = None, "timeout after %d s" % a.timeout
        if isinstance(v, dict):
            v["round"] = rnd
            sc_ = v.get("scores")
            if isinstance(sc_, dict) and all(isinstance(sc_.get(k), (int, float)) for k in FILM_MAXES):
                v["total"] = round(sum(sc_[k] for k in FILM_MAXES), 2)
            if not job["older"]:
                v["versus"] = "none"
        errs = validate_film(v, ids) if v is not None else ["no JSON object in the reply: %s" % str(raw)[:300]]
        if not errs:
            break
        why, v = "; ".join(errs), None
    if v is None:
        return {"scene": "film", "round": rnd, "error": why}
    v["gaps"] = v["gaps"][:FILM_GAPS]
    out = review / ("film-r%d.json" % rnd)
    out.write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n")
    return {"scene": "film", "round": rnd, "total": v["total"], "versus": v["versus"], "verdict": str(out)}


# ------------------------------------------------------------------------------------------- one scene
def judge_scene(job, a):
    sc, rnd, frames, review, target, prev = job["scene"], job["round"], job["frames"], job["review"], job["target"], job["prev"]
    waivers = job["waivers"]
    prompt = build_prompt(sc, rnd, frames, job["brief"], target, prev, waivers, a.backend, a.max_gaps, job["portrait"], job.get("earlier", ()))
    prev_ids = [pid for pid, _ in prev_gaps(prev["verdict"], waivers)] if prev else []
    images = [p for _, p in frames] + ([Path(target)] if target else [])
    v, raw, why = None, None, ""
    for attempt in (1, 2):
        p = prompt if attempt == 1 else prompt + (
            "\n\nYour previous reply was not valid: %s\nReply again with only the JSON object." % why)
        try:
            if a.backend == "claude":
                v, raw = call_claude(p, review.parent, a.model, a.timeout)
            else:
                v, raw = call_codex(p, review.parent, images, a.model, a.timeout)
        except subprocess.TimeoutExpired:
            v, raw = None, "timeout after %d s" % a.timeout
        if isinstance(v, dict):
            v["scene"], v["round"] = sc["id"], rnd              # ours to set, not the model's
            sc_ = v.get("scores")
            if isinstance(sc_, dict) and all(isinstance(sc_.get(k), (int, float)) for k in MAXES):
                v["total"] = round(sum(sc_[k] for k in MAXES), 2)
        errs = validate(v, sc["id"], rnd, prev_ids) if v is not None else ["no JSON object in the reply: %s" % str(raw)[:300]]
        if not errs:
            break
        why = "; ".join(errs)
        v = None
    if v is None:
        return {"scene": sc["id"], "round": rnd, "error": why}
    if prev and v["total"] < prev["verdict"]["total"]:
        v["regressed"] = True
    v["gaps"] = [g for g in v["gaps"] if not waived(sc["id"], g, waivers)][:a.max_gaps]
    out = review / ("%s-r%d.json" % (sc["id"], rnd))
    out.write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n")
    return {"scene": sc["id"], "round": rnd, "total": v["total"], "verdict": str(out)}


# ------------------------------------------------------------------------------------------- verdict.md
def write_verdict_md(review, scenes, cap, mode, waivers=()):
    lines = ["# Review", ""]
    gp = review / "gates.json"
    if gp.exists():
        g = json.loads(gp.read_text())
        lines.append("Gates (look.py): %s. %s" % (g.get("status", "?"), "; ".join("%s %s" % (x["id"], x["status"]) for x in g.get("gates", []))))
        bad = [x for x in g.get("gates", []) if x["status"] == "FAIL"]
        for x in bad:
            lines.append("- %s %s: %s" % (x["id"], x["name"], x["detail"]))
    lp = review / "lint.json"
    if lp.exists():
        try:
            li = json.loads(lp.read_text())
            lines.append("Page chrome (lint.mjs): %s%s" % (li.get("gate"), (" (%s)" % ", ".join(li.get("failed", []))) if li.get("failed") else ""))
        except ValueError:
            lines.append("Page chrome (lint.mjs): lint.json unreadable")
    fh = film_history(review)
    if fh:
        f, fs = fh[-1], fh[-1]["scores"]
        lines.append("Film (round %d): %s/10 (system %s, arc %s, frame %s, distinct %s); versus the older version: %s%s" % (
            f["round"], f["total"], fs["system"], fs["arc"], fs["frame"], fs["distinct"], f["versus"],
            (" (%s)" % f["versus_evidence"]) if f["versus_evidence"] else ""))
        lines += ["- film, %s, %s: %s" % (x["category"], ", ".join(x["scenes"]) or "whole film", x["fix"]) for x in f["gaps"]]
    lines += ["Judge mode: %s. Round cap: %d per scene." % (mode, cap), "",
              "| scene | round | total | comp | light | craft | details | status |", "|---|---|---|---|---|---|---|---|"]
    detail = []
    summary = []
    for sc in scenes:
        h = history(review, sc["id"])
        if not h:
            continue
        v, st = h[-1], loop_status(h, cap, waivers)
        s = v["scores"]
        lines.append("| %s | %d | %s | %s | %s | %s | %s | %s%s |" % (sc["id"], v["round"], v["total"], s["composition"], s["lighting"],
                                                                     s["craft"], s["details"], st, " (regressed)" if v["regressed"] else ""))
        summary.append({"scene": sc["id"], "round": v["round"], "total": v["total"], "status": st,
                        "verdict": str(review / ("%s-r%d.json" % (sc["id"], v["round"])))})
        if v["gaps"] or v["previous"]:
            detail += ["", "## %s (%s, round %d)" % (sc["id"], sc.get("engine", "hyperframes"), v["round"])]
            detail += ["- previous %s %s: %s" % (x["id"], x["status"], x["evidence"]) for x in v["previous"]]
            detail += ["- %s, %s: %s [%s]" % (x["category"], x["where"], x["fix"], x["engine_hint"]) for x in v["gaps"]
                       if not waived(sc["id"], x, waivers)]
    (review / "verdict.md").write_text("\n".join(lines + detail) + "\n")
    return summary


# ------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video_dir", nargs="?")
    ap.add_argument("--video", help="the rendered mp4 to judge: the caller's render when it shows the current scenes")
    ap.add_argument("--video-start", type=float, default=0.0, help="film time (s) of the video's first frame, for a partial render")
    ap.add_argument("--waive", help="human-checked waivers JSON (default: <video_dir>/review/waived.json when it exists)")
    ap.add_argument("--render-cmd", action="store_true", help="print the hf draft render line (for --scenes only their span) and exit")
    ap.add_argument("--scenes", help="comma-separated scene ids (default: all)")
    ap.add_argument("--backend", choices=("claude", "codex"), default="claude")
    ap.add_argument("--target", action="store_true", help="generate a target frame per scene with codex image generation")
    ap.add_argument("--max-rounds", type=int, default=3)
    ap.add_argument("--max-gaps", type=int, default=3, help="gaps kept per scene verdict, the most severe first")
    ap.add_argument("--film-only", action="store_true", help="only the one film call, no scene calls")
    ap.add_argument("--no-film", action="store_true", help="skip the film call")
    ap.add_argument("--baseline", help="an older mp4 (earlier version or earlier video) for the film call to compare with")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--model", default=None)
    ap.add_argument("--timeout", type=int, default=600, help="seconds per LLM call")
    ap.add_argument("--yes", action="store_true", help="the user approved the calls in the plan")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.video_dir or not (a.video or a.render_cmd):
        die("need <videos/slug> and --video <mp4> (or --render-cmd)")
    vdir = Path(a.video_dir).resolve()
    sbp = vdir / "storyboard.json"
    if not sbp.exists():
        die("missing %s" % sbp)
    sb = json.loads(sbp.read_text())
    want = set(a.scenes.split(",")) if a.scenes else None
    if want and want - {s["id"] for s in sb["scenes"]}:
        die("unknown scene ids: %s" % ", ".join(sorted(want - {s["id"] for s in sb["scenes"]})))
    if a.render_cmd:
        cmd, start = draft_cmd(vdir, sb, want)
        print("cd %s && %s" % (shlex.quote(str(vdir / "hf")), shlex.join(cmd)))
        print("# then: --video %s%s" % (vdir / "review" / Path(cmd[-1]).name, " --video-start %.4f" % start if want else ""), file=sys.stderr)
        return 0
    video = Path(a.video).resolve()
    if not video.exists():
        die("missing %s" % video)
    if not shutil.which("ffmpeg"):
        die("ffmpeg not found")
    if not shutil.which(a.backend):
        die("%s CLI not on PATH" % a.backend)
    scenes, fps, size = sb["scenes"], float(sb.get("fps", 30)), sb.get("size", [1920, 1080])
    review = vdir / "review"
    review.mkdir(exist_ok=True)
    gp = review / "gates.json"
    cuts = [c["frame"] for c in json.loads(gp.read_text()).get("cuts", [])] if gp.exists() else []
    brief = brief_text(vdir)
    waivers = load_waivers(a.waive or review / "waived.json")

    portrait = size[1] >= size[0]
    if a.film_only and (want or a.video_start or a.no_film):
        die("--film-only judges the whole film: no --scenes, --video-start or --no-film with it")
    if a.baseline and not Path(a.baseline).exists():
        die("missing baseline %s" % a.baseline)
    fh = film_history(review)
    film = None
    if not a.no_film and not want and not a.video_start and len(fh) < a.max_rounds:
        film = {"scenes": scenes, "round": fh[-1]["round"] + 1 if fh else 1, "review": review, "brief": brief, "portrait": portrait,
                "prev_gaps": fh[-1]["gaps"] if fh else []}
    jobs, capped = [], []
    for i, sc in enumerate(scenes):
        if a.film_only or (want and sc["id"] not in want):
            continue
        h = history(review, sc["id"])
        rnd = len(h) + 1 if not h else h[-1]["round"] + 1
        if rnd > a.max_rounds:
            capped.append(sc["id"])
            continue
        tpath = review / "target" / ("%s.png" % sc["id"])
        jobs.append({"i": i, "scene": sc, "round": rnd, "review": review, "brief": brief, "waivers": waivers, "portrait": portrait,
                     "target": str(tpath) if tpath.exists() else None, "need_target": a.target and not tpath.exists(), "tpath": tpath,
                     "prev": ({"verdict": h[-1], "frames": str(review / "frames" / ("%s-r%d" % (sc["id"], h[-1]["round"])))} if h else None),
                     "earlier": [g["fix"] for v in h[:-1] for g in v["gaps"]]})
    n_targets = sum(1 for j in jobs if j["need_target"])
    target_ok, target_why = (codex_image_ok() if n_targets else (True, ""))
    if n_targets and not target_ok:
        print("target: unavailable (%s); judging in absolute mode" % target_why)
        n_targets = 0
        for j in jobs:
            j["need_target"] = False

    print("PLAN  backend %s   %d scene(s): %s" % (a.backend, len(jobs), ", ".join("%s r%d" % (j["scene"]["id"], j["round"]) for j in jobs) or "none"))
    print("      video %s%s (no render made: judging the file passed)" % (video, " from %.3f s" % a.video_start if a.video_start else ""))
    if waivers:
        print("      waived %d gap pattern(s) from %s" % (len(waivers), a.waive or review / "waived.json"))
    n_calls = len(jobs) + (1 if film else 0)
    print("      judge calls %d (up to %d with one retry each)   target images %d (codex, 1-2 min each)" % (n_calls, 2 * n_calls, n_targets))
    if film:
        print("      film call r%d: the whole film from %d contact sheet(s)%s" % (
            film["round"], -(-3 * len(scenes) // SHEET),
            ", against %s" % a.baseline if a.baseline else ", against film round %d" % fh[-1]["round"] if fh else ""))
    elif a.film_only:
        print("      film call not run: over the %d-round cap (raise --max-rounds after the user says yes)" % a.max_rounds)
    if capped:
        print("      over the %d-round cap, not run: %s (ask the user before more rounds; raise --max-rounds)" % (a.max_rounds, ", ".join(capped)))
    if film:                # sheets are local and free: built before the yes, so the user can look at both versions
        frames = film_frames(scenes, fps)
        film["sheets"] = make_sheets(video, frames, portrait, review / "film" / ("r%d" % film["round"]))
        film["older"] = None
        if a.baseline:
            bf, same = baseline_frames(frames, n_frames(a.baseline))
            film["older"] = {"sheets": make_sheets(a.baseline, bf, portrait, review / "film" / ("r%d-baseline" % film["round"])),
                             "what": "%s; %s" % (a.baseline, "the same frames as above, so each position shows the same moment" if same else
                                                 "a different cut, frames evenly spaced in time")}
        elif fh:
            old = sorted((review / "film" / ("r%d" % fh[-1]["round"])).glob("sheet-*.jpg"))
            if old:
                film["older"] = {"sheets": old, "what": "film round %d of this video, the same frames as above" % fh[-1]["round"]}
    if not a.yes:
        if film:
            print("      sheets %s%s" % (film["sheets"][0].parent, ("  older %s" % film["older"]["sheets"][0].parent) if film["older"] else ""))
        print("      not run: show this plan to the user and re-run with --yes after they approve")
        print(json.dumps({"ok": True, "plan_only": True, "calls": n_calls + n_targets, "capped": capped}))
        return 0

    for j in jobs:
        fr = frame_plan(scenes, j["i"], fps, cuts)
        j["frames"] = extract(video, fr, fps, review / "frames" / ("%s-r%d" % (j["scene"]["id"], j["round"])), a.video_start)
    for j in jobs:
        if j["need_target"]:
            j["tpath"].parent.mkdir(exist_ok=True)
            mid = next(p for lab, p in j["frames"] if lab == "mid")
            if make_target(j["scene"], brief, size, mid, j["tpath"], a.model, a.timeout):
                j["target"] = str(j["tpath"])
                print("target: %s" % j["tpath"])
            else:
                print("target: %s failed; absolute mode for this scene" % j["scene"]["id"])
    with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
        ff = ex.submit(judge_film, film, a) if film else None
        results = list(ex.map(lambda j: judge_scene(j, a), jobs))
    fres = ff.result() if ff else None
    if fres:
        results.append(fres)
    errors = [r for r in results if "error" in r]
    for r in errors:
        print("FAIL  %s r%d: %s" % (r["scene"], r["round"], r["error"]))
    mode = "target" if any(j["target"] for j in jobs) else "absolute"
    summary = [s for s in write_verdict_md(review, scenes, a.max_rounds, mode, waivers) if not want or s["scene"] in want]
    for s in summary:
        print("%-6s r%d  total %-5s %s" % (s["scene"], s["round"], s["total"], s["status"]))
    if fres and "error" not in fres:
        print("film   r%d  total %-5s versus older: %s" % (fres["round"], fres["total"], fres["versus"]))
    print("verdict: %s" % (review / "verdict.md"))
    print(json.dumps({"ok": not errors, "calls": n_calls + n_targets, "scenes": summary, "capped": capped,
                      "film": fres if fres and "error" not in fres else None}))
    return 1 if errors else 0


# ------------------------------------------------------------------------------------------- self-test
def self_test():
    def v(total_parts, fixes=(), rnd=1, previous=()):
        c, l, cr, d = total_parts
        return {"scene": "s01", "round": rnd, "previous": [{"id": i, "status": st, "evidence": "mid"} for i, st in previous],
                "scores": {"composition": c, "lighting": l, "craft": cr, "details": d}, "total": c + l + cr + d, "regressed": False,
                "gaps": [{"category": "craft", "where": "mid", "fix": f, "engine_hint": "hyperframes"} for f in fixes]}
    good = v((2, 2, 2, 0.5))
    assert validate(good, "s01", 1) == [], validate(good)
    assert validate(dict(good, total=9)), "total must equal the sum"
    assert validate(dict(good, extra=1)), "extra key"
    assert validate({k: x for k, x in good.items() if k != "previous"}), "previous is required"
    assert validate({**good, "scores": {**good["scores"], "details": 2}}), "details max 1"
    assert validate({**good, "gaps": [{"category": "text", "where": "", "fix": "", "engine_hint": ""}]}), "category enum"
    assert validate(good, "s02", 1), "wrong scene"
    assert validate(v((2, 2, 2, 0.5), previous=[("P1", "gone")]), "s01", 1), "status enum"
    assert validate(v((2, 2, 2, 0.5), previous=[("P1", "fixed")]), "s01", 2, ["P1", "P2"]), "every previous gap re-verified"
    assert validate(v((2, 2, 2, 0.5), rnd=2, previous=[("P2", "open"), ("P1", "misread")]), "s01", 2, ["P1", "P2"]) == []
    assert parse_reply('```json\n{"a": 1}\n```') == {"a": 1} and parse_reply("nope") is None
    schema = json.loads(SCHEMA.read_text())
    assert set(schema["required"]) == {"scene", "round", "previous", "scores", "total", "regressed", "gaps"}
    assert schema["properties"]["gaps"]["items"]["properties"]["category"]["enum"] == list(CATEGORIES)
    assert schema["properties"]["previous"]["items"]["properties"]["status"]["enum"] == list(PREV_STATUS)
    # loop status: a repeat counts only when the next round re-verified the gap as open and it is not waived
    assert loop_status([v((3, 3, 2, 0.5))], 3) == "done"
    assert loop_status([v((1, 1, 1, 0))], 3) == "continue"
    r1 = v((1, 1, 1, 0), ["drop the glow", "add 20 suns"])
    assert loop_status([r1, v((1.5, 1, 1, 0), ["drop the glow"], 2, [("P1", "open"), ("P2", "fixed")])], 3) == "restructure"
    assert loop_status([r1, v((2, 1, 1, 0), ["drop the glow"], 2, [("P1", "open"), ("P2", "fixed")])], 3) == "continue"   # +1: improving
    for prev in ([("P1", "fixed"), ("P2", "misread")], []):                        # fixed, misread, or not re-verified
        assert loop_status([r1, v((1.5, 1, 1, 0), ["drop the glow"], 2, prev)], 3) == "continue", prev
    w = [{"scene": "s01", "match": "GLOW", "why": "checked"}]
    assert loop_status([r1, v((1.5, 1, 1, 0), [], 2, [("P1", "open")])], 3, w) == "continue"   # open but waived
    assert loop_status([r1, v((1.5, 1, 1, 0), [], 2, [("P2", "open")])], 3, w) == "restructure"
    h = [v((1, 1, 1, 0), ["a"]), v((1, 1, 1.5, 0), ["b"], 2), v((1, 1.5, 1, 0), ["c"], 3)]             # 3 -> 3.5: no +1
    assert loop_status(h, 5) == "restructure", loop_status(h, 5)
    assert loop_status(h + [v((1, 1.5, 1.2, 0), ["d"], 4)], 5) == "ask"                                # restructure bought < 1
    assert loop_status(h + [v((2, 2, 2, 0.5), ["d"], 4)], 5) == "continue"                             # restructure worked
    assert loop_status([v((1, 1, 1, 0), ["a"]), v((2, 2, 1, 0), ["b"], 2), v((2, 2, 2, 0), ["c"], 3)], 3) == "ask"  # cap
    # waivers: substring of fix or category, per scene, case-insensitive
    g = {"category": "continuity", "where": "prev-last to start", "fix": "The First Frame is the previous scene's", "engine_hint": ""}
    assert waived("s06", g, [{"scene": "s06", "match": "first frame", "why": "x"}])
    assert waived("s06", g, [{"scene": "s06", "match": "continu", "why": "x"}])
    assert not waived("s05", g, [{"scene": "s06", "match": "first frame", "why": "x"}])
    assert [pid for pid, _ in prev_gaps(r1, w)] == ["P2"]                                            # labels keep the gap index
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / "w.json"
        bad.write_text('[{"scene": "s06", "match": ""}]')
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                load_waivers(bad)
            raise AssertionError("bad waivers accepted")
        except SystemExit:
            pass
        assert load_waivers(Path(td) / "none.json") == []
    # frame plan: 2 scenes of 2 s at 30 fps, one detected cut inside s02 at frame 90
    scenes = [{"id": "s01", "start": 0, "duration": 2}, {"id": "s02", "start": 2, "duration": 2}]
    assert frame_plan(scenes, 0, 30, [60]) == [("start", 0), ("q1", 14), ("mid", 29), ("q3", 44), ("end", 59), ("next-first", 60)]
    fp = frame_plan(scenes, 1, 30, [60, 90])
    assert ("prev-last", 59) in fp and ("start", 60) in fp and ("end", 119) in fp and ("cut90-after", 90) in fp and len(fp) == 8
    # brief parsing and prompt fill: re-verify list instead of the previous JSON, waived list, engine
    sec = brief_sections("# Brief\n## Taste\nvisual_variance 4\n## Signature device\nsquares\n")
    assert sec["Taste"] == "visual_variance 4" and sec["Signature device"] == "squares"
    prev = {"verdict": dict(r1, gaps=r1["gaps"] + [{"category": "brief", "where": "mid", "fix": "replace with real footage",
                                                    "engine_hint": ""}]), "frames": "/r/frames/s01-r1"}
    w = [{"scene": "s01", "match": "replace", "why": "real NOIRLab footage"}, {"scene": "s02", "match": "glow", "why": "other scene"}]
    pr = build_prompt({"id": "s01", "engine": "blender", "intent": "x"}, 2, [("mid", Path("/a/mid.png"))], "Taste: 4", None, prev, w, "claude")
    assert "/a/mid.png" in pr and "--move" in pr and "{{" not in pr and "s01-r1.json" not in pr
    assert "Re-verify the previous round first" in pr and "- P1 [craft] mid: drop the glow" in pr and "- P2 [craft]" in pr
    assert "P3" not in pr and "WAIVED" in pr and "replace (real NOIRLab footage)" in pr and "other scene" not in pr
    assert "ENGINE: blender." in pr and STOCK_RULE not in pr and "EARLIER rounds" not in pr
    pe = build_prompt({"id": "s01"}, 3, [("mid", Path("/a/mid.png"))], "", None, prev, [], "claude", earlier=["add a rim light"])
    assert "EARLIER rounds asked" in pe and "- add a rim light" in pe
    pr = build_prompt({"id": "s06", "engine": "stock"}, 1, [("mid", Path("/a/mid.png"))], "", None, None, [], "claude")
    assert "ENGINE: stock. " + STOCK_RULE in pr and "PREVIOUS: none" in pr and "WAIVED" not in pr and "a different clip" not in pr
    # draft render command: --variables only when the file exists; --scenes renders only their span
    sb = {"fps": 30, "languages": ["ko"], "scenes": [{"id": "s05", "start": 43.36, "duration": 6.72}, {"id": "s06", "start": 50.08, "duration": 6.32}]}
    with tempfile.TemporaryDirectory() as td:
        cmd, start = draft_cmd(td, sb)
        assert "--variables" not in cmd and "--strict-variables" not in cmd and cmd[-1] == "../review/draft.mp4" and start == 0.0, cmd
        (Path(td) / "hf" / "variables").mkdir(parents=True)
        cmd, _ = draft_cmd(td, sb)
        assert "--variables" not in cmd, "a variables dir without ko.json is still no file"
        (Path(td) / "hf" / "variables" / "ko.json").write_text('{"title": "x"}\n')
        cmd, _ = draft_cmd(td, sb)
        assert cmd[cmd.index("--variables") + 1] == '{"title": "x"}' and "--strict-variables" in cmd
        cmd, start = draft_cmd(td, sb, {"s05", "s06"})
        assert cmd[cmd.index("--start") + 1] == "43.3333" and cmd[cmd.index("--end") + 1] == "56.4667" and abs(start - 1300 / 30) < 1e-9, cmd
    # extract lands on the exact boundary frames: navy through frame 59, red from frame 60; also from a render starting at 1 s
    with tempfile.TemporaryDirectory() as td:
        clip, part = Path(td) / "c.mp4", Path(td) / "p.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x1d3557:s=64x36:r=30:d=2", "-f", "lavfi", "-i",
                        "color=c=0xe63946:s=64x36:r=30:d=2", "-filter_complex", "[0:v][1:v]concat=n=2:v=1,format=yuv420p", str(clip)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-vf", "trim=start_frame=30,setpts=PTS-STARTPTS", str(part)], check=True)
        for vid, st, sub in ((clip, 0.0, "f"), (part, 1.0, "g")):
            got = extract(vid, [("end", 59), ("next-first", 60)], 30, Path(td) / sub, st)
            red = [subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "crop=1:1:5:5", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  capture_output=True).stdout[0] > 150 for _, p in got]
            assert red == [False, True], (vid.name, red)
    # gap cap and the vertical-video note reach the scene prompt
    pr = build_prompt({"id": "s01", "engine": "hyperframes"}, 1, [("mid", Path("/a/mid.png"))], "", None, None, [], "claude", 3, True)
    assert "at most 3 gaps" in pr and PORTRAIT_NOTE in pr
    assert PORTRAIT_NOTE not in build_prompt({"id": "s01"}, 1, [("mid", Path("/a/mid.png"))], "", None, None, [], "claude")
    # film: frames per scene, baseline frames, verdict validation, prompt fill
    assert film_frames(scenes, 30) == [9, 29, 50, 69, 89, 110]
    assert baseline_frames([9, 29, 50], 60) == ([9, 29, 50], True) and baseline_frames([9, 29, 500], 120) == ([20, 60, 100], False)
    fv = {"round": 1, "scores": {"system": 2, "arc": 2, "frame": 1, "distinct": 1}, "total": 6, "versus": "none", "versus_evidence": "",
          "gaps": [{"category": "frame", "scenes": ["s02"], "fix": "fill the lower third"}]}
    assert validate_film(fv, ["s01", "s02"]) == []
    assert validate_film({**fv, "versus": "nicer"}) and validate_film({**fv, "scores": {**fv["scores"], "frame": 3}})
    assert validate_film({**fv, "gaps": [{"category": "frame", "scenes": ["s09"], "fix": "x"}]}, ["s01", "s02"]), "unknown scene id"
    fschema = json.loads(FILM_SCHEMA.read_text())
    assert set(fschema["required"]) == set(fv) and fschema["properties"]["versus"]["enum"] == list(VERSUS)
    assert fschema["properties"]["gaps"]["items"]["properties"]["category"]["enum"] == list(FILM_MAXES)
    fp = build_film_prompt(scenes, 2, [Path("/r/film/r2/sheet-1.jpg")], "Promise: x", True,
                           {"sheets": [Path("/r/film/r1/sheet-1.jpg")], "what": "film round 1"}, fv["gaps"], "claude")
    assert "/r/film/r2/sheet-1.jpg: s01, s02" in fp and "/r/film/r1/sheet-1.jpg" in fp and "fill the lower third" in fp
    assert PORTRAIT_NOTE in fp and "{{" not in fp
    with tempfile.TemporaryDirectory() as td:                              # sheets: 6 frames of a 4 s clip into one image
        clip = Path(td) / "c.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=64x36:r=30:d=4", "-pix_fmt", "yuv420p", str(clip)], check=True)
        assert n_frames(clip) == 120
        got = make_sheets(clip, film_frames(scenes, 30), False, Path(td) / "film")
        assert len(got) == 1 and got[0].stat().st_size > 0
    print("self-test: ok (validate, previous re-verify, waivers, loop_status, frame_plan, extract, brief, prompt, stock, draft_cmd, "
          "gap cap, film frames, sheets, film verdict and prompt)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
