#!/usr/bin/env python3
"""Synthesize narration beats with DeepInfra's OpenAI-compatible speech endpoint.

  python3 narrate.py <beats.json> <out-dir> [--dry-run]

beats.json: {"beats": [{"id": "b01", "text": "..."}, ...]}
Writes <out-dir>/<id>.wav per beat and <out-dir>/timing.json. A beat whose wav exists and whose
text, model and voice are unchanged is skipped, so a re-run only pays for edited beats.
Env: DEEPINFRA_API_KEY, DEEPINFRA_TTS_VOICE (required); DEEPINFRA_TTS_MODEL (default Qwen/Qwen3-TTS).

Tail rule: the endpoint stops a few tens of ms early, so the last syllable of every clip ends cut off
(measured: speech at -20 to -30 dB, then digital zero, in wav, flac and mp3 alike; trailing punctuation
does not help). Each beat is therefore sent with a throwaway tail phrase (" ... 네." for Hangul text,
" ... okay." otherwise, DEEPINFRA_TTS_TAIL overrides), and the clip is cut inside the pause before that
phrase, with a short fade, so the real sentence keeps its natural decay. When no pause is found the beat
is synthesized again once, then without the tail, and timing.json marks it "tail": "raw".
  python3 narrate.py --self-test     offline check of the pause finder and the cut
"""
import hashlib
import json
import os
import subprocess
import sys
import math
import struct
import time
import urllib.error
import wave
import urllib.request

BASE = os.environ.get("DEEPINFRA_BASE_URL", "https://api.deepinfra.com/v1/openai")
MODEL = os.environ.get("DEEPINFRA_TTS_MODEL", "Qwen/Qwen3-TTS")
TAIL_VERSION = "tail1"  # part of each beat's sig, so beats made before the tail rule are redone once
WIN = 0.02              # envelope window, seconds


def tail_phrase(text):
    if os.environ.get("DEEPINFRA_TTS_TAIL"):
        return os.environ["DEEPINFRA_TTS_TAIL"]
    return " ... 네." if any("\uac00" <= c <= "\ud7a3" for c in text) else " ... okay."


def envelope(samples, sr):
    w = max(1, int(sr * WIN))
    out = []
    for i in range(0, len(samples) - w + 1, w):
        seg = samples[i:i + w]
        rms = math.sqrt(sum(v * v for v in seg) / w) / 32768
        out.append(20 * math.log10(rms + 1e-9))
    return out


def find_cut(samples, sr):
    """Sample index inside the last pause (>= 0.1 s) that has voiced audio after it, or None."""
    env = envelope(samples, sr)
    if len(env) < 20:
        return None
    floor = sorted(env)[len(env) // 10]
    quiet = [v < max(floor + 8, -42) for v in env]  # room tone of a cloned voice sits near -48 dB
    for i in range(1, len(quiet) - 1):  # a one-window blip inside a pause is still the pause
        if not quiet[i] and quiet[i - 1] and quiet[i + 1]:
            quiet[i] = True
    runs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            k = i
            while k < len(quiet) and quiet[k]:
                k += 1
            runs.append((i, k))  # [start, end) in windows
            i = k
        else:
            i += 1
    voiced_after = [(s_, e_) for s_, e_ in runs if e_ < len(quiet) and (e_ - s_) * WIN >= 0.1
                    and any(not q for q in quiet[e_:])]
    if not voiced_after:
        return None
    s_, e_ = voiced_after[-1]
    if s_ < 0.5 * len(env):  # the pause must come after the real sentence, not inside its first half
        return None
    return int(min(s_ * WIN + 0.08, (e_ - 1) * WIN) * sr)


def trim_trailing(samples, sr, keep=0.12):
    """End the clip `keep` seconds after the last window at speech level (-36 dB or louder), so room tone
    and the breath before the throwaway phrase (about -38 to -45 dB) do not push into the next beat."""
    env = envelope(samples, sr)
    last = max((i for i, v in enumerate(env) if v >= -36), default=None)
    if last is None:
        return samples
    at = min(len(samples), int(((last + 1) * WIN + keep) * sr))
    return cut_with_fade(samples, sr, at) if at < len(samples) else samples


def cut_with_fade(samples, sr, at, fade=0.06):
    keep = list(samples[:at])
    n = min(len(keep), int(sr * fade))
    for i in range(n):
        keep[len(keep) - n + i] = int(keep[len(keep) - n + i] * (1 - (i + 1) / n))
    return keep


def read_wav(data):
    import io
    w = wave.open(io.BytesIO(data))
    if w.getsampwidth() != 2 or w.getnchannels() != 1:
        return None
    n = w.getnframes()
    return w.getframerate(), list(struct.unpack("<%dh" % n, w.readframes(n)))


def write_wav(path, sr, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(struct.pack("<%dh" % len(samples), *samples))


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True).stdout
    return round(float(out.strip()), 3)


def request(text, voice, key):
    body = json.dumps({"model": MODEL, "voice": voice, "input": text, "response_format": "wav"}).encode()
    req = urllib.request.Request(f"{BASE}/audio/speech", data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 ** attempt * 2)
                continue
            raise SystemExit(f"✗ HTTP {e.code} for beat text {text[:30]!r}: {e.read()[:300].decode(errors='replace')}")
    if data[:4] != b"RIFF":
        raise SystemExit(f"✗ response is not a wav ({data[:120]!r})")
    return data


def synth(text, voice, key, dest):
    """Synthesize with the throwaway tail and cut it off; returns "cut" or "raw"."""
    tmp = dest + ".part"
    for _ in range(2):
        parsed = read_wav(request(text + tail_phrase(text), voice, key))
        at = find_cut(parsed[1], parsed[0]) if parsed else None
        if at:
            write_wav(tmp, parsed[0], trim_trailing(cut_with_fade(parsed[1], parsed[0], at), parsed[0]))
            os.replace(tmp, dest)
            return "cut"
    with open(tmp, "wb") as f:
        f.write(request(text, voice, key))
    os.replace(tmp, dest)
    return "raw"


def self_test():
    sr = 24000
    tone = lambda sec, amp: [int(amp * math.sin(2 * math.pi * 220 * i / sr)) for i in range(int(sec * sr))]
    hiss = lambda sec: [((i * 7919) % 41) - 20 for i in range(int(sec * sr))]  # about -60 dB room tone
    clip = hiss(0.4) + tone(2.0, 6000) + hiss(0.3) + tone(0.35, 6000)
    at = find_cut(clip, sr)
    assert at is not None and abs(at / sr - (2.4 + 0.08)) < 0.03, at
    out = cut_with_fade(clip, sr, at)
    assert len(out) == at and abs(out[-1]) <= 1
    assert find_cut(hiss(0.4) + tone(2.5, 6000), sr) is None          # no pause before the end
    assert find_cut(hiss(0.4) + tone(0.3, 6000) + hiss(0.3) + tone(2.0, 6000), sr) is None  # pause too early
    long_tone = tone(2.0, 6000) + hiss(0.8)
    assert abs(len(trim_trailing(long_tone, sr)) / sr - 2.12) < 0.03
    assert tail_phrase("가나다") == " ... 네." and tail_phrase("hello") == " ... okay."
    print("self-test: ok (pause found and cut with fade, no pause, early pause, trailing room tone trimmed, tail phrase by script)")


def main():
    if "--self-test" in sys.argv:
        return self_test()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    beats = json.load(open(args[0], encoding="utf-8"))["beats"]
    out = args[1]
    dry = "--dry-run" in sys.argv
    key, voice = os.environ.get("DEEPINFRA_API_KEY"), os.environ.get("DEEPINFRA_TTS_VOICE")
    timing_path = os.path.join(out, "timing.json")
    prev = {}
    if os.path.exists(timing_path):
        prev = {b["id"]: b for b in json.load(open(timing_path, encoding="utf-8"))["beats"]}

    plan = []
    for b in beats:
        sig = hashlib.sha256(f"{MODEL}\n{voice}\n{TAIL_VERSION}\n{b['text']}".encode()).hexdigest()[:16]
        wav = os.path.join(out, f"{b['id']}.wav")
        fresh = prev.get(b["id"], {}).get("sig") == sig and os.path.exists(wav)
        plan.append((b, sig, wav, fresh))
    todo = [p for p in plan if not p[3]]
    summary = {"beats": len(beats), "to_synthesize": len(todo),
               "chars": sum(len(p[0]["text"]) for p in todo), "model": MODEL}
    if dry:
        print(json.dumps(summary, ensure_ascii=False))
        return
    missing = [n for n, v in (("DEEPINFRA_API_KEY", key), ("DEEPINFRA_TTS_VOICE", voice)) if not v]
    if missing:
        raise SystemExit(f"✗ missing env: {', '.join(missing)}")

    os.makedirs(out, exist_ok=True)
    result = []
    for b, sig, wav, fresh in plan:
        tail = synth(b["text"], voice, key, wav) if not fresh else prev[b["id"]].get("tail", "cut")
        result.append({"id": b["id"], "text": b["text"], "file": os.path.basename(wav),
                       "duration": duration(wav), "sig": sig, "tail": tail})
    total = round(sum(r["duration"] for r in result), 3)
    json.dump({"model": MODEL, "beats": result, "total": total},
              open(timing_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    raw = [r["id"] for r in result if r["tail"] == "raw"]
    print(json.dumps({**summary, "ok": True, "total_seconds": total, "tail_raw": raw}, ensure_ascii=False))


if __name__ == "__main__":
    main()
