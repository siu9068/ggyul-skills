#!/usr/bin/env python3
"""Check an mp4 against Apple's App Store app preview spec (iPhone).

usage: appstore_check.py <video> [...]
Prints one JSON object per file with "ok" and the failed checks. Exit 1 if any file fails.
"""
import json
import os
import subprocess
import sys

SIZES = {(886, 1920), (1920, 886), (1080, 1920), (1920, 1080), (750, 1334), (1334, 750)}


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def check(path):
    info = probe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    dur = float(info["format"]["duration"])
    errors = []
    if v is None:
        return {"file": path, "ok": False, "errors": ["no video stream"]}
    size = (v["width"], v["height"])
    num, den = (int(x) for x in v["avg_frame_rate"].split("/"))
    fps = num / den if den else 0
    if size not in SIZES:
        errors.append(f"size {size[0]}x{size[1]} not an accepted iPhone preview size")
    if not 15 <= dur <= 30:
        errors.append(f"duration {dur:.2f} s outside 15..30")
    if fps > 30.01:
        errors.append(f"fps {fps:.2f} above 30")
    if v["codec_name"] == "h264":
        if v.get("profile") not in ("High", "Main", "Constrained Baseline", "Baseline"):
            errors.append(f"h264 profile {v.get('profile')} above High")
        if int(v.get("level", 0)) > 40:
            errors.append(f"h264 level {v.get('level') / 10} above 4.0")
        if v.get("field_order", "progressive") not in ("progressive", "unknown"):
            errors.append("interlaced")
    elif not (v["codec_name"] == "prores" and path.endswith(".mov")):
        errors.append(f"video codec {v['codec_name']} (H.264, or ProRes 422 HQ in .mov)")
    if not a:
        errors.append("no audio track")
    for s in a:
        if s["codec_name"] not in ("aac", "pcm_s16le", "pcm_s24le", "pcm_s32le"):
            errors.append(f"audio codec {s['codec_name']}")
        if int(s["sample_rate"]) not in (44100, 48000):
            errors.append(f"audio sample rate {s['sample_rate']}")
    if not (len(a) == 1 and a[0].get("channels") == 2 or len(a) == 2):
        errors.append("audio is not stereo (one 2-channel track or two mono tracks)")
    mb = os.path.getsize(path) / 1e6
    if mb > 500:
        errors.append(f"file {mb:.0f} MB above 500")
    return {"file": path, "ok": not errors, "size": f"{size[0]}x{size[1]}",
            "duration": round(dur, 3), "fps": round(fps, 3), "mb": round(mb, 1), "errors": errors}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    results = [check(p) for p in sys.argv[1:]]
    for r in results:
        print(json.dumps(r, ensure_ascii=False))
    sys.exit(0 if all(r["ok"] for r in results) else 1)
