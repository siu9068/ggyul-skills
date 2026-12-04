---
type: llm
focus: output
weight: 1
---
music-plan.md analyses the whole downloaded track with `hf audio` (bpm, beats, downbeats, sections, envelope) and uses music_fit.py to choose where in the track the bed starts, so the track's lift lands on the peak scene, before it cuts bed-raw.wav; it does not simply cut from the start of the track
