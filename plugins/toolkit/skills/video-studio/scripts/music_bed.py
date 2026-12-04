#!/usr/bin/env python3
"""Free local music bed: MusicGen-small on Apple MPS (or CUDA, else CPU), generated to length.

  <venv>/bin/python music_bed.py --prompt "upbeat playful party pop, 120 bpm" --seconds 51 --out hf/assets/bgm/full.wav

Needs torch, transformers, soundfile, numpy in that venv. Generates a first clip of at most 28 s
(MusicGen's positional limit), then keeps extending it: each step hears the last 10 s and continues
them, so the melody runs on with no seam. (Looping one clip with a crossfade joined two unrelated
phrases mid-bar, and the repeat was audible.) Fades out the end.
"""
import argparse
import os

import numpy as np
import soundfile as sf
import torch
from transformers import AutoProcessor, MusicgenForConditionalGeneration

p = argparse.ArgumentParser()
p.add_argument("--prompt", required=True)
p.add_argument("--seconds", type=float, required=True, help="video length; the bed covers all of it")
p.add_argument("--out", required=True)
p.add_argument("--seed-seconds", type=float, default=24.0)
p.add_argument("--fade", type=float, default=2.0, help="fade-out seconds at the end; 0 when the bed will be trimmed later")
a = p.parse_args()

device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
torch.manual_seed(7)
proc = AutoProcessor.from_pretrained("facebook/musicgen-small")
model = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-small").to(device)
rate = model.config.audio_encoder.sampling_rate
tokens = int(min(a.seed_seconds, 28) * model.config.audio_encoder.frame_rate)
inputs = proc(text=[a.prompt], padding=True, return_tensors="pt").to(device)
with torch.no_grad():
    seed = model.generate(**inputs, max_new_tokens=tokens, do_sample=True, guidance_scale=3.0)[0, 0].float().cpu().numpy()

ctx = 10 * rate  # a whole number of codec frames, so the continuation starts right after it
step = int(18 * model.config.audio_encoder.frame_rate)  # context plus step stays under the 30 s limit
seam = rate // 10  # the decoder re-renders the context slightly differently; blend 0.1 s into it
ramp = np.linspace(0, 1, seam)
out = seed
target = int(a.seconds * rate)
while len(out) < target:
    inputs = proc(audio=out[-ctx:], sampling_rate=rate, text=[a.prompt], padding=True, return_tensors="pt").to(device)
    with torch.no_grad():
        more = model.generate(**inputs, max_new_tokens=step, do_sample=True, guidance_scale=3.0)[0, 0].float().cpu().numpy()
    # `more` is the context re-rendered, then the new music
    out = np.concatenate([out[:-seam], out[-seam:] * (1 - ramp) + more[ctx - seam:ctx] * ramp, more[ctx:]])
out = out[:target]
end = min(int(a.fade * rate), len(out))
if end:
    out[-end:] *= np.linspace(1, 0, end)
out *= 0.89 / max(np.abs(out).max(), 1e-6)  # about -1 dBFS peak
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
sf.write(a.out, out, rate)
print(f"{a.out} {len(out) / rate:.2f}s device={device}")
