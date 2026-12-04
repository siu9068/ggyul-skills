---
id: interaction/voice-waveform-live
name: Voice waveform live
summary: A live voiceprint in a recording pill. 64 thin vertical bars rise and fall with "speech", towering in the middle while speaking and shrinking to a dotted line during pauses, with the waveform scrolling right to left; a complete performance of speak, pause, speak, then submit and collapse.
use: Feature shots of voice input or an AI assistant "listening to you"; segments with no UI content to show that still need continuous liveness to hold the frame.
duration: "172f (~5.7s: entrance 14f + speak 1.4s + pause 0.8s + speak 1.4s + submit collapse / tuck into bubble 0.8s + hold 0.7s)"
energy: 3
tags: [interaction, voice-input, waveform, ai-assistant, liveness]
---

> Energy: Medium (functional liveness, not showing off)

## Intent
This card is a **functional** voiceprint: a live receipt of "listening to you". The crux is causality: the waveform
moves with "the user speaking" and is the product feature itself, not a decorative wrapper moving to the BGM. While
speaking the waveform towers, during pauses it shrinks to a row of dots, and the history scrolls off to the left.
From the rise and fall of the waveform the viewer reads "it is really listening", and a 6s+ stretch of frame is held
up entirely by this liveness, with no other content needed. Division of labor with gauge-readout-moves: the gauge is
the mechanical ritual of "reporting one value"; this card is the vital sign of "continuous listening", with no final
value.

## Motion essentials
- **Frame-deterministic pseudo-randomness is the crux**: mulberry32 sampled at integer points + smoothstep
  interpolation between neighbors (value noise), no Math.random, so rendering is reproducible and adjacent frames
  are continuous.
- Scrolling feel: sample time for bar i = f - (N-1-i)·1.6; the rightmost bar is "now" and history flows left. The
  bars are not translating; each bar reads the signal at a different moment.
- Bar height = speech envelope (trapezoid seg with two levels, speak/pause + syllable noise 0.55+0.45·noise) × middle
  spatial weight sin^0.8 × per-bar jitter (0.35+0.65·noise); silence is clamped to a 6px dotted line.
- Submit: the button compresses over 3f with scale 1 to 0.82 to 1 rebound, the waveform collapses 12f ease-in to
  0.06, and the microphone breathing ring expands with the envelope.
- The demo adds a live transcript layer (92px bold): each word rises from faint to solid at the syllable onset of its
  beat; the word just spoken is in the accent color and settles to ink after a few frames; during pauses a trailing
  cursor blinks. On submit, the whole transcript moves up, shrinks, and tucks into an accent-colored message bubble.
  "Pause" is readable from the text and the waveform at once, and the end frame is a complete conversation poster.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Bar count / gap | 64 bars, gap 5px (1240px-wide pill, voiceprint area ≈820px) | Fewer than 40 bars reads as an equalizer; denser than 90 and individual bars show no rise and fall |
| Scroll rate | 1.6 frames per sample point | Faster and history flushes too fast, like a glitch; slower and the "scroll" feel disappears into jitter in place |
| Speak/pause envelope | seg trapezoid rise 5f / fall 7f; demo speaks 15-57f, pauses 80-124f | The pause segment must truly collapse into a dotted line; without the contrast of "pause", "speak" does not hold |
| Syllable noise | 0.55+0.45·noiseAt(t/4.5) | Remove the syllable layer and the waveform is smooth hills, with no readable "cadence of a sentence" |
| Middle weight | sin^0.8 spatial envelope | No weight and the whole field is the same height, like an equalizer; exponent >1.5 and the middle stands alone, like a single bar jumping |
| Silence clamp | max 6px dotted line (dots in a weak neutral color, speaking bars in an accent gradient) | Clamping to 0 makes the waveform vanish and reads as a dropped line; the dotted line is "listening, but you are not speaking" |
| Submit collapse | 12f ease-in to 0.06 + button compress-rebound 3f | The collapse is "this speech was taken away"; a fade-out does not read as submit |
| Transcript rhythm | word appearance frame = that word's syllable onset (within the envelope rise segment), 8f from faint to solid | Words before the waveform read as subtitles ahead of the sound; 10f+ late reads as delayed recognition |
| Tuck into bubble | 22f EASE.swift move up + shrink to 0.72, bubble fill / white text follow within 10f | Only fading out the transcript does not read as "sent" |

## Known pitfalls
- The demo was tuned on the warm bright scene of the video-shotcraft voice-dictated storyboard ("Shotcraft is
  listening"). The parameters are a tuning starting point, not production final values; validate against real
  assets on first production use.
- **When there is a voice track, the waveform must follow the voice**: if the film has real narration/voice, the
  envelope's speak/pause segments must align with the track's speak/pause; one second off and the illusion breaks.
  A purely synthetic envelope is only for films with music and no voice.
- The demo is a solid warm-white pill in a bright scene (1.5px inner highlight at the top + two-layer drop shadow);
  for dark-scene films, switch to a glass pill with a 1.5px gradient edge; the voiceprint parameters stay the same.
- The microphone is already an SVG line icon (the early emoji + grayscale placeholder was replaced); in production
  just swap in the brand icon set.
- Sound: the frame of this card is "the shape of sound", so it pairs best with a human voice; one light pop on the
  submit button + a short falling tone with the collapse.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/voice-waveform-live/
(VoiceWaveformLive.tsx)
Original footage source: raycast-teams 19.5-26.0s
