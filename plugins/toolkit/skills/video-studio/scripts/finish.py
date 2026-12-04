#!/usr/bin/env python3
"""Last check before the report: the things the end of a long run forgets.

  python3 finish.py <videos/slug>
  python3 finish.py --self-test

In four of five real videos the ledger row was never written, in four the timings were missing, and the DOM lint had
timed out into an empty file that the report then called unreadable. Each line below is one of those:
  timings.log        exists and has lines (the report's minutes per stage come from it)
  ../ledger.md       has a row for this slug (the next video reads it to differ from this one)
  review/gates.json  exists (look.py ran on a full render); its FAILs are listed for the report
  review/lint.json   exists and is not empty (an empty file means lint.mjs timed out, which is not a pass)
  hf/assets/bgm/credits.json  when hf/assets/bgm/track.wav exists
  out/*.mp4          at least one, each within 1 LU of -14 LUFS or held back by its peaks (loudness.py)
Prints {"ok", "missing": [...], "gate_fails": [...]} and exits 1 when anything is missing.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loudness  # noqa: E402


def check(v, measure=loudness.fit):
    v = Path(v).resolve()                              # `finish.py .` must still know the slug
    missing, fails = [], []
    if not (v / "timings.log").is_file() or not (v / "timings.log").read_text().strip():
        missing.append("timings.log: log each stage's start and end (SKILL.md Time)")
    led = v.parent / "ledger.md"
    if not led.is_file() or "| %s |" % v.name not in led.read_text():
        missing.append("ledger.md: append this video's row (SKILL.md Report)")
    g = v / "review" / "gates.json"
    if g.is_file():
        fails = ["%s %s: %s" % (x["id"], x["name"], x["detail"]) for x in json.loads(g.read_text()).get("gates", []) if x["status"] == "FAIL"]
    else:
        missing.append("review/gates.json: run video-studio-judge step 2 on the full render")
    lint = v / "review" / "lint.json"
    if not lint.is_file() or not lint.read_text().strip():
        missing.append("review/lint.json: lint.mjs did not run or timed out; run it again and report `lint FAIL (did not run)` if it still fails")
    bgm = v / "hf" / "assets" / "bgm"
    if (bgm / "track.wav").is_file() and not (bgm / "credits.json").is_file():
        missing.append("hf/assets/bgm/credits.json: the music has no source and licence on file")
    outs = sorted((v / "out").glob("*.mp4")) if (v / "out").is_dir() else []
    if not outs:
        missing.append("out/*.mp4: no delivery render")
    for o in outs:
        m = measure(str(o), check=True)
        if m.get("audio") is not False and abs(m["lufs"] + 14) > 1 and not m["limited"]:
            missing.append("out/%s is at %.1f LUFS: run loudness.py on it" % (o.name, m["lufs"]))
    return {"ok": not missing, "missing": missing, "gate_fails": fails}


def self_test():
    quiet = lambda path, check: {"lufs": -19.0, "limited": False}
    fine = lambda path, check: {"lufs": -14.2, "limited": False}
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "videos" / "demo"
        (v / "out").mkdir(parents=True)
        (v / "out" / "demo-ko.mp4").write_bytes(b"x")
        r = check(v, quiet)
        assert not r["ok"] and len(r["missing"]) == 5, r             # timings, ledger, gates, lint, loudness
        (v / "timings.log").write_text("1 brief start\n")
        (v.parent / "ledger.md").write_text("| 2026-11-12 | demo | topic |\n")
        (v / "review").mkdir()
        (v / "review" / "gates.json").write_text(json.dumps({"gates": [{"id": "G7", "name": "frame use", "status": "FAIL", "detail": "s02: bottom"}]}))
        (v / "review" / "lint.json").write_text("")                  # the timed-out lint: an empty file is not a pass
        r = check(v, fine)
        assert [m.split(":")[0] for m in r["missing"]] == ["review/lint.json"] and r["gate_fails"] == ["G7 frame use: s02: bottom"], r
        (v / "review" / "lint.json").write_text('{"gate": "PASS"}')
        (v / "hf" / "assets" / "bgm").mkdir(parents=True)
        (v / "hf" / "assets" / "bgm" / "track.wav").write_bytes(b"x")
        assert check(v, fine)["missing"][0].startswith("hf/assets/bgm/credits.json")
        (v / "hf" / "assets" / "bgm" / "credits.json").write_text("{}")
        assert check(v, fine)["ok"]
        assert check(v, lambda path, check: {"ok": True, "audio": False})["ok"]      # a silent video has no level to miss
        import os
        cwd = os.getcwd(); os.chdir(v)
        try:
            assert check(".", fine)["ok"]                                            # run from inside the video folder
        finally:
            os.chdir(cwd)
    print("finish self-test: OK (missing timings, ledger row, gates, empty lint, credits and loudness are each caught)")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        self_test()
        sys.exit(0)
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    res = check(sys.argv[1])
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(0 if res["ok"] else 1)
