#!/usr/bin/env python3
"""Lint a storyboard's shot plan for slideshow monotony before anything renders.

  python3 storyboard_lint.py <storyboard.json> [--max-static 0.6]
  python3 storyboard_lint.py --self-test

Reads each scene's `shot` ({card, energy, shot_size, camera, hero, purpose, subject, signature?}) and prints
{"verdict": "pass|revise|fail", "issues": [{"scene", "rule", "fix"}], "notes": [{"scene", "rule", "fix"}]}.
Exit 0 on pass, 1 on revise or fail, 2 on bad usage.
fail = a scene has no usable shot (nothing else can be judged); revise = a scene says nothing of its own (no purpose or
subject, the same subject as its neighbour, the signature device spread thin).
notes never change the verdict: the count rules (shot-size runs, static share, hero, text runs, the energy curve) read
labels the planner wrote itself, and forcing them made every scene look different while the render got worse. They are
questions to weigh; whether the film is monotonous is judged on the rendered frames by video-studio-judge.
"""
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

SIZES = ("wide", "medium", "close", "macro")
CAMERAS = ("static", "push", "pull", "pan", "orbit", "track", "handheld")
FAIL_RULES = {"no-scenes", "shot-missing", "shot-invalid"}
NOTE_RULES = {"size-run", "static-share", "no-hero", "text-run", "energy-flat", "energy-end", "energy-plateau"}
RUN = 3              # this many equal neighbours in a row is a run
MAX_TEXT_RUN = 2     # text-only scenes allowed back to back
MAX_SIGNATURE = 2    # scenes that may carry the brief's signature device
END_SHARE = 0.4      # the energy peak should land in the last 40% of the running time


def shot_problem(shot):
    if not isinstance(shot, dict):
        return "no shot"
    card = shot.get("card")
    if not isinstance(card, str) or card.count("/") != 1:
        return "card %r is not <category>/<card-id>" % card
    e = shot.get("energy")
    if not isinstance(e, int) or isinstance(e, bool) or not 1 <= e <= 5:
        return "energy %r is not an integer 1-5" % e
    if shot.get("shot_size") not in SIZES:
        return "shot_size %r is not one of %s" % (shot.get("shot_size"), "|".join(SIZES))
    if shot.get("camera") not in CAMERAS:
        return "camera %r is not one of %s" % (shot.get("camera"), "|".join(CAMERAS))
    if not isinstance(shot.get("hero", False), bool):
        return "hero must be true or false"
    return None


def runs(values, length):
    """(start index, run length) for every run of equal non-None values at least `length` long."""
    out, i = [], 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and values[j + 1] is not None and values[j + 1] == values[i]:
            j += 1
        if values[i] is not None and j - i + 1 >= length:
            out.append((i, j - i + 1))
        i = j + 1
    return out


def norm(text):
    return " ".join(str(text or "").lower().split())


def is_text_only(scene):
    shot = scene["shot"]
    return scene.get("engine") == "hyperframes" and not scene.get("technique") and shot["card"].startswith("typography/")


def lint(sb, max_static=0.6):
    scenes = sb.get("scenes") or []
    issues = []

    def add(scene, rule, fix):
        issues.append({"scene": scene, "rule": rule, "fix": fix})

    if not scenes:
        add(None, "no-scenes", "storyboard.json has no scenes")
        return issues
    for s in scenes:
        problem = shot_problem(s.get("shot"))
        if problem:
            add(s.get("id"), "shot-missing" if problem == "no shot" else "shot-invalid",
                "give the scene a shot object: " + problem if problem == "no shot" else "fix shot: " + problem)
    if issues:
        return issues  # the rules below need every shot

    ids = [s.get("id") for s in scenes]
    shots = [s["shot"] for s in scenes]
    for s, shot in zip(scenes, shots):
        for field in ("purpose", "subject"):
            if not norm(shot.get(field)):
                add(s["id"], field + "-missing",
                    "write shot.%s: %s" % (field, "one sentence on what the viewer gets from this scene" if field == "purpose"
                                           else "the one thing the eye should land on"))

    for i, n in runs([sh["shot_size"] for sh in shots], RUN):
        size = shots[i]["shot_size"]
        other = "close" if size in ("wide", "medium") else "wide"
        add(ids[i + 2], "size-run", "%s to %s are all %s; make %s %s (or change the card)" % (ids[i], ids[i + n - 1], size, ids[i + 2], other))

    static = sum(1 for sh in shots if sh["camera"] == "static")
    if len(shots) >= 4 and static / len(shots) > max_static:
        add(None, "static-share", "%d of %d scenes have a static camera (limit %d%%); give push, pull, pan or orbit to the scenes "
            "whose subject moves or must be revealed" % (static, len(shots), round(max_static * 100)))

    if not any(sh.get("hero") for sh in shots):
        add(None, "no-hero", "mark one scene hero: true, the single protagonist with a full action arc of 3 s or more (shot-rules Q5)")

    for i, n in runs([True if is_text_only(s) else None for s in scenes], MAX_TEXT_RUN + 1):
        add(ids[i + MAX_TEXT_RUN], "text-run", "%s to %s are text-only HyperFrames scenes; turn %s into a picture of the subject "
            "(data, camera, effects card or another engine) or merge the text" % (ids[i], ids[i + n - 1], ids[i + MAX_TEXT_RUN]))

    for a, b in zip(range(len(shots)), range(1, len(shots))):
        if norm(shots[a].get("subject")) and norm(shots[a]["subject"]) == norm(shots[b].get("subject")):
            add(ids[b], "same-subject", "%s shows the same subject as %s (%r); show a different subject or merge the two scenes"
                % (ids[b], ids[a], shots[b]["subject"]))

    energy = [sh["energy"] for sh in shots]
    if len(energy) >= 3 and max(energy) - min(energy) < 2:
        add(None, "energy-flat", "energy only spans %d to %d; drop a breathing scene to 1-2 and raise the peak scene "
            "(energy-arc.md)" % (min(energy), max(energy)))
    starts, t = [], 0.0
    for s in scenes:
        starts.append(float(s.get("start", t)))
        t = starts[-1] + float(s.get("duration", 0))
    total = float(sb.get("total") or t)
    tail = [e for e, st, s in zip(energy, starts, scenes) if st + float(s.get("duration", 0)) > total * (1 - END_SHARE)]
    if len(energy) >= 3 and tail and max(tail) < max(energy):
        peak = ids[energy.index(max(energy))]
        add(peak, "energy-end", "the peak (%d) sits at %s, before the last 40%% of the runtime; raise a scene in the last 40%% to %d or lower %s"
            % (max(energy), peak, max(energy), peak))
    for i, n in runs(energy, RUN):
        add(ids[i + 2], "energy-plateau", "%s to %s all have energy %d; alternate a high scene with a steady one"
            % (ids[i], ids[i + n - 1], energy[i]))

    sig = [ids[i] for i, sh in enumerate(shots) if sh.get("signature")]
    if len(sig) > MAX_SIGNATURE:
        add(sig[MAX_SIGNATURE], "signature-overuse", "the signature device is on %s; keep it to the %d scenes where it means most"
            % (", ".join(sig), MAX_SIGNATURE))
    return issues


def verdict(issues):
    if any(i["rule"] in FAIL_RULES for i in issues):
        return "fail"
    return "revise" if any(i["rule"] not in NOTE_RULES for i in issues) else "pass"


def scene(sid, start, dur, engine, card, energy, size, camera, subject, hero=False, purpose="say one new thing", **extra):
    shot = {"card": card, "energy": energy, "shot_size": size, "camera": camera, "hero": hero, "purpose": purpose, "subject": subject}
    shot.update(extra)
    return {"id": sid, "start": start, "duration": dur, "engine": engine, "intent": subject, "shot": shot}


def self_test():
    good = {"total": 30, "scenes": [
        scene("s01", 0, 3, "hyperframes", "typography/brand-ink", 2, "wide", "static", "wordmark"),
        scene("s02", 3, 6, "blender", "camera/orbit", 3, "close", "orbit", "phone", hero=True, signature=True),
        scene("s03", 9, 5, "hyperframes", "data/chart", 4, "medium", "push", "growth chart"),
        scene("s04", 14, 3, "hyperframes", "typography/paper-title-card", 2, "wide", "static", "chapter title"),
        scene("s05", 17, 6, "recording", "interaction/type-and-filter", 4, "close", "track", "search box"),
        scene("s06", 23, 7, "hyperframes", "outro/group-photo", 5, "wide", "pull", "logo lockup", signature=True)]}
    flat = {"total": 30, "scenes": [
        scene("s01", 0, 5, "hyperframes", "typography/a", 3, "medium", "static", "title"),
        scene("s02", 5, 5, "hyperframes", "typography/b", 3, "medium", "static", "title"),
        scene("s03", 10, 5, "hyperframes", "typography/c", 3, "medium", "static", "list", purpose="", signature=True),
        scene("s04", 15, 2, "hyperframes", "data/d", 4, "wide", "static", "chart", signature=True),   # peak ends at 57%
        scene("s05", 17, 8, "hyperframes", "data/e", 3, "close", "push", "chart 2", signature=True),
        scene("s06", 25, 5, "hyperframes", "outro/f", 3, "wide", "static", "logo")]}
    broken = {"scenes": [scene("s01", 0, 3, "hyperframes", "typography/a", 2, "wide", "static", "x"),
                         {"id": "s02", "start": 3, "duration": 3, "engine": "hyperframes", "intent": "y"},
                         scene("s03", 6, 3, "hyperframes", "nocategory", 2, "wide", "static", "z")]}

    i_good = lint(good)
    assert verdict(i_good) == "pass", i_good
    calm = json.loads(json.dumps(good))            # peak ends at 73% of the runtime, logo close two levels below: no note
    calm["scenes"][4].update(duration=5)
    calm["scenes"][5].update(start=22, duration=8)
    calm["scenes"][4]["shot"]["energy"], calm["scenes"][5]["shot"]["energy"] = 5, 3
    assert not lint(calm), lint(calm)
    i_flat = lint(flat)
    rules = sorted({i["rule"] for i in i_flat})
    want = ["energy-end", "energy-flat", "energy-plateau", "no-hero", "purpose-missing", "same-subject", "signature-overuse",
            "size-run", "static-share", "text-run"]
    assert rules == want, rules
    assert verdict(i_flat) == "revise"
    notes_only = json.loads(json.dumps(flat))      # the same monotone plan with only the count rules left is a pass with notes
    for sc in notes_only["scenes"]:
        sc["shot"].update(purpose="say one new thing", subject=sc["id"], signature=False)
    i_notes = lint(notes_only)
    assert i_notes and {i["rule"] for i in i_notes} <= NOTE_RULES and verdict(i_notes) == "pass", i_notes
    i_broken = lint(broken)
    assert [(i["scene"], i["rule"]) for i in i_broken] == [("s02", "shot-missing"), ("s03", "shot-invalid")], i_broken
    assert verdict(i_broken) == "fail"
    assert verdict(lint({"scenes": []})) == "fail"

    with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):  # the CLI path: file in, exit code out
        p = Path(d) / "storyboard.json"
        p.write_text(json.dumps(good), encoding="utf-8")
        assert main([str(p)]) == 0
        p.write_text(json.dumps(flat), encoding="utf-8")
        assert main([str(p)]) == 1
    print("storyboard_lint self-test: OK (pass fixture passes; monotone fixture flags %d rules, count rules alone are notes; broken fixture fails)" % len(want))


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    args = [a for a in argv if not a.startswith("--")]
    max_static = 0.6
    if "--max-static" in argv:
        max_static = float(argv[argv.index("--max-static") + 1])
        args.remove(argv[argv.index("--max-static") + 1])
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        sb = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("storyboard_lint: %s" % e, file=sys.stderr)
        return 2
    issues = lint(sb, max_static)
    v = verdict(issues)
    print(json.dumps({"verdict": v, "issues": [i for i in issues if i["rule"] not in NOTE_RULES],
                      "notes": [i for i in issues if i["rule"] in NOTE_RULES]}, ensure_ascii=False, indent=1))
    return 0 if v == "pass" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
