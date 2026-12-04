#!/usr/bin/env python3
"""Bring a rendered video to the delivery loudness with one plain gain: no compressor, so the mix keeps its dynamics.

  python3 loudness.py <video.mp4> [--lufs -14] [--tp -1] [--check]
  python3 loudness.py --self-test

Measures integrated loudness and true peak (ffmpeg ebur128), then applies gain = target - measured, held back so
the true peak stays at or under --tp. The picture is copied, only the audio is re-encoded (AAC 256k), and the
file is replaced in place. Within 0.5 LU of the target nothing is written. --check only measures.
A file with no audio stream is left alone and reported as {"ok": true, "audio": false}.
Prints {"ok", "lufs", "true_peak", "gain_db", "after_lufs", "limited"}: "limited" is true when the peaks kept the
file under the target; lower the loudest effect or the music in the project instead of forcing it here.
Targets: -14 LUFS and -1 dBTP for YouTube, Shorts, Reels and TikTok (platforms turn loud files down and leave
quiet ones quiet, so every language and ratio of one video should land on the same number).
"""
import json
import os
import re
import subprocess
import sys
import tempfile


def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    s = r.stderr[r.stderr.rfind("Summary:"):]
    i, tp = re.search(r"I:\s+(-?[\d.]+) LUFS", s), re.search(r"Peak:\s+(-?[\d.]+) dBFS", s)
    if not i or not tp:
        return None                                   # no audio stream: a silent video has nothing to bring to a level
    return float(i.group(1)), float(tp.group(1))


def fit(path, lufs=-14.0, tp=-1.0, check=False):
    m = measure(path)
    if m is None:
        return {"ok": True, "audio": False, "gain_db": 0.0, "limited": False}
    i, peak = m
    gain = min(lufs - i, tp - peak)
    out = {"ok": True, "lufs": i, "true_peak": peak, "gain_db": round(gain, 2), "after_lufs": i, "limited": lufs - i > tp - peak + 0.05}
    if check or abs(gain) < 0.5:
        out["gain_db"] = 0.0 if not check else out["gain_db"]
        return out
    tmp = path + ".loud.mp4"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-c:v", "copy", "-af", "volume=%.2fdB" % gain,
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("loudness: ffmpeg failed: %s" % r.stderr.strip()[-300:])
    os.replace(tmp, path)
    out["after_lufs"] = measure(path)[0]
    return out


def self_test():
    with tempfile.TemporaryDirectory() as d:
        def clip(name, vol):
            p = os.path.join(d, name)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=30:d=4", "-f", "lavfi", "-i",
                            "sine=f=440:d=4", "-af", "volume=%s" % vol, "-c:a", "aac", "-pix_fmt", "yuv420p", p], check=True)
            return p
        quiet = fit(clip("quiet.mp4", "-12dB"))                    # far under: gain up, lands near -14 unless the peak stops it
        assert quiet["gain_db"] > 3 and (abs(quiet["after_lufs"] + 14) < 1 or quiet["limited"]), quiet
        loud = fit(clip("loud.mp4", "14dB"))                       # over: gain down to -14
        assert loud["gain_db"] < -1 and abs(loud["after_lufs"] + 14) < 1, loud
        again = fit(os.path.join(d, "loud.mp4"))                  # already on target: nothing written
        assert again["gain_db"] == 0.0, again
        assert fit(os.path.join(d, "quiet.mp4"), check=True)["ok"]
        mute = os.path.join(d, "mute.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=30:d=1", "-pix_fmt", "yuv420p", mute], check=True)
        assert fit(mute) == {"ok": True, "audio": False, "gain_db": 0.0, "limited": False}
    print("loudness self-test: OK (quiet file raised, loud file lowered to -14 LUFS, on-target file untouched, silent file skipped)")


def main(argv):
    if "--self-test" in argv:
        self_test()
        return 0
    opt = {k: float(argv[argv.index(k) + 1]) for k in ("--lufs", "--tp") if k in argv}
    args = [x for i, x in enumerate(argv) if not x.startswith("--") and (i == 0 or argv[i - 1] not in opt)]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    print(json.dumps(fit(args[0], opt.get("--lufs", -14.0), opt.get("--tp", -1.0), "--check" in argv)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
