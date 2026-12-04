---
name: video-studio-narrate
description: >-
  Synthesizes video narration in the user's own cloned voice via DeepInfra Qwen3-TTS, one wav per script beat plus timing.json.
  Turns the narration lines of a video script into speech with DeepInfra's OpenAI-compatible
  /audio/speech endpoint (model Qwen/Qwen3-TTS, the voice id in DEEPINFRA_TTS_VOICE, which is the
  user's cloned voice): one wav per beat, measured durations in timing.json, and a re-run that only
  pays for beats whose text changed. Use when the user wants narration, a voiceover or 내레이션 for a
  video in their voice: "이 대본 내 목소리로 읽혀줘", "나레이션 만들어줘", "보이스오버 다시 뽑아줘",
  "3번 비트 문장 바꿨으니 그것만 다시 녹음해", "generate the voiceover for this script". A full video
  request goes through video-studio, which calls this when narration is on. Not for HeyGen, ElevenLabs
  or local Kokoro voices, transcription, or music and sound effects (hyperframes media-use).
allowed-tools: Bash, Read, Write
---

# video-studio-narrate

Speech comes from a paid API in the user's own voice, so every call costs money and the output is the
user speaking. Synthesize only what was approved, and never spend on text nobody has read.
Paths below are relative to this SKILL.md's directory.

## Input

- `beats.json`: `{"beats": [{"id": "b01", "text": "..."}, ...]}`. Inside a video-studio project it is
  `videos/<slug>/narration/<lang>/beats.json`, written by the orchestrator from that language's script.
- Called directly with only a script or a paragraph: split it into beats yourself, one beat per
  sentence or short sentence pair, ids `b01`, `b02`, ... in reading order. Write the file, show it, and
  treat that as the text the user approves at the gate.

Text rules, because the model reads exactly what it gets:

- Write numbers, units and abbreviations the way they should be spoken when the reading is ambiguous
  ("v2.1" as "버전 2.1", "API" stays "API").
- No markdown, emoji, brackets or stage directions inside `text`.
- Keep a beat under about 300 characters; long inputs drift in pacing and cost more to redo.

## Steps

1. Plan, free of charge:
   ```bash
   python3 scripts/narrate.py <beats.json> <out-dir> --dry-run
   ```
   `python3 scripts/narrate.py --self-test` checks the tail cut offline.
   It prints the beat count, how many need synthesis, and their total characters. Beats whose wav already
   exists with unchanged text, model and voice are skipped.
2. Gate. Show the user the beats to synthesize (id and text) and the character total, and wait for an
   explicit yes in this turn. If `to_synthesize` is 0, skip the gate and go to step 4.
3. Synthesize:
   ```bash
   python3 scripts/narrate.py <beats.json> <out-dir>
   ```
   Needs `DEEPINFRA_API_KEY` and `DEEPINFRA_TTS_VOICE` in the environment. If either is missing the
   script stops with `✗ missing env`; point the user at `toolkit:video-studio-setup` step 4 and stop.
   Do not ask for the key in chat and do not write it to any file.

   The endpoint stops each clip a few tens of milliseconds early, so the last syllable ends cut off:
   speech at -20 to -30 dB, then digital zero, in wav, flac and mp3 alike, and trailing punctuation or
   spaces do not change it. The script therefore sends every beat with a throwaway tail phrase
   (" ... 네." for Hangul text, " ... okay." otherwise; `DEEPINFRA_TTS_TAIL` overrides it), cuts inside the
   pause before that phrase with a 60 ms fade, and trims trailing room tone and breath to 0.12 s after the
   last speech-level window. The real sentence keeps its natural decay to about -60 dB. When no pause
   is found it asks again once, then falls back to a plain request and marks the beat `"tail": "raw"`.
   The tail rule is part of each beat's `sig`, so beats made before it are synthesized again on the next
   run; the gate in step 2 shows that count.
4. Listen check. Play nothing; instead read `timing.json` and flag any beat whose duration is far from
   its length: roughly under 0.06 s or over 0.3 s per Korean, Japanese or Chinese character, or under
   0.03 s or over 0.15 s per character of Latin-script text. That usually means a dropped
   or repeated phrase. Also flag every id in the script's `tail_raw` list: its ending may be cut off. Re-synthesize a flagged beat only after the user agrees, by deleting its wav and
   running step 3 again.

## Output

`<out-dir>/<id>.wav` per beat and `<out-dir>/timing.json`:

```json
{"model": "Qwen/Qwen3-TTS", "total": 41.2,
 "beats": [{"id": "b01", "text": "...", "file": "b01.wav", "duration": 3.84, "sig": "...",
            "tail": "cut"}]}
```

Report in this shape:

```
video-studio-narrate: OK | SKIPPED | DECLINED | FAIL
beats: <n> (synthesized <k>, reused <n-k>)   total: <seconds> s
flagged: <ids or none>   tail raw: <ids or none>
```

`SKIPPED` means nothing needed synthesis. `DECLINED` means the user said no at the gate. `FAIL` carries
the script's `✗` line.

## Error recovery

| Symptom | Fix |
|---|---|
| `✗ HTTP 401` | Wrong or expired key; the user fixes `DEEPINFRA_API_KEY` |
| `✗ HTTP 4xx` naming the voice | `DEEPINFRA_TTS_VOICE` is not a voice on this account |
| `✗ response is not a wav` | The endpoint returned JSON; read the printed body, often a model name change. Override with `DEEPINFRA_TTS_MODEL` |
| A beat in `tail_raw` | No pause before the throwaway phrase in two tries; listen to its ending. Re-run after deleting its wav, or set `DEEPINFRA_TTS_TAIL` to another short phrase such as " ... 그렇습니다." |
| Durations changed after a re-run | Expected once after the tail rule (endings are no longer cut, room tone trimmed). Re-run video-studio stage 5 timing (`inputs.vo`, scene durations) before compositing |
| 429 or 5xx | The script retries with backoff three times; if it still fails, wait and re-run, finished beats are reused |
