---
id: typography/type-rhythm-sync
name: "Type Rhythm Sync"
summary: "Two ways to sync text with sound: font-weight-pump (strokes thicken on the drum hit and spring back) and karaoke-fill-sync (words light up one by one with the narration)."
use: "Segments where a title or tagline is tightly bound to the audio track; A binds to the beat (drum hits), B binds to speech (narration word by word)."
duration: "A FontWeightPump 165f / B KaraokeFillSync 150f; A 128 BPM, 14f per beat, decay window 9-13f; B 18-33f per word depending on speaking pace"
energy: 5
tags: [rhythm, audio-sync, font-weight, karaoke, narration]
---

> Energy: A high (club feel) / B medium (read-along guide).

## Intent
Until now the text animation library was all about "how it enters"; nothing covered "how text already on screen comes alive with the sound".
These two variants fill that gap. A turns the title into a rhythm organ: strokes twitch thicker with the bass drum and spring back,
the text is dancing, a visual subwoofer for high-energy segments. B turns the tagline into read-along subtitles:
whichever word the narration reaches fills and lights up from left to right, leading the eye; good for voiceover/
tagline emphasis segments. What they share: **the text does not move, its properties do**: no displacement, no entrance or exit,
only weight/color breathing on the beats of the sound.

## Choosing a variant
| Variant | How | Use |
|----|------|------|
| A font-weight-pump weight pulse | On the hit frame the thin letters instantly swell to black weight (continuous variable-weight interpolation), springing back over a 9-13f decay; accent beats additionally widen by 6%; in bar 2 outlined echo lines grow above and below and follow the beat; on the drop beat it settles into a bold gradient poster | High-energy, music-driven segments; the title as subwoofer |
| B karaoke-fill-sync read-along fill | Two lines of tagline on a light background (demo "FRAME MOTION / CRAFT SHOTS"), each word fills bright from left to right with a soft edge, progress follows speaking pace; the word being read fills with the accent color, then returns to the main ink color once read and stays; the active word has a reading-pointer underline | Narration/voiceover emphasis segments; guiding the eye through multi-word taglines |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A pulse envelope | `env=(1−t/D)^0.8` (t = frames since hit; demo staggers the spring-back from 9f at the center letters to 13f at the edges, returns exactly to 0 at ≥D); fontWeight `250+650·env` continuous interpolation (SF Pro variable weight); each letter is pinned in a slot laid out at **900 weight**: at rest the thin letters leave gaps, on a hit the strokes fill the slots and "close up", and the line never reflows; without a variable font fall back to a 300↔900 jump in the env>0.15 window + a continuously decaying `-webkit-text-stroke` to smooth the transition | Laying out the slots at the heaviest weight is the point: lay out at regular weight and the letters squeeze into and overlap each other at the peak |
| A beat | 128 BPM, one beat every 14f (16/30/…/114) + drop on beat 9 (128f); beat 1 of each bar is accented with `scaleX = 1+0.06·env` and tinted pink; the drop goes to 900 and does not return to thin, after ~16f it settles at 780 weight + purple-to-pink gradient per letter + one horizontal light band | Beat spacing must be > the longest decay window (14>13); overlapping beats read as twitching |
| A echo lines | From bar 2, one line of the same text with a 2px stroke above and below, pulsing 2f behind the beat, pushed apart 26px on each beat (pushed 60px on the drop, then return) | Build progression by "adding layers", not by increasing amplitude; put echoes in bar 1 and you have nothing left to play later |
| A beat reference | An 8+1 cell step sequencer at the bottom of the frame (two bars + a DROP cell); the cell for the hit beat lights up and scales up 12%, past cells stay dimly lit | In silent contexts (previews/stills) without this row of cells, "following the beat" does not read; only the cells and the text move, no whole-frame pump per beat |
| B word timing table | Per word a [start,end] frame range, linear fill within the word; 4-10f pauses between words (breaths) | In production timestamps come from the narration marker sheet; even distribution reads as machine speech |
| B word timing table (demo) | FRAME 20-38, MOTION 42-75 (long word read slowly), CRAFT 85-103, SHOTS 107-130; 0-19f setup, 130-149f truly still | Longer words get longer reading windows, which reads as a real human pace |
| B fill implementation | Each word has two stacked layers of the same text: bottom layer light gray (ink at 13% opacity) + top layer revealed by progress: `mask-image: linear-gradient(90deg, #000 e−4%, transparent e+4%)`, e=p·108−4 (±4% soft leading edge; for a hard cut use `clipPath: inset(0 (1−p)·100% 0 0)`); the word being read fills with the accent color, and 10f after being read returns to the main ink color | Independent per-word layers avoid measuring each word's share of the width; a single-layer clip on the whole line needs an exact pixel table and drifts easily |
| B reading pointer | An 8px rounded underline under the active word (accent color in the demo), width = p·100%; after the word is read it retracts left to right over 6f | A 4px light gray line is invisible in a 1080p thumbnail (a pitfall hit in this batch's real renders); read words keep no line |
| B narration reference | A 48-bar narration waveform under the tagline: it rises where words are read, drops at breaths, and the played part is tinted with the accent color | In silent previews/stills without this waveform, "reading along" does not read |
| Ending | A after the last beat decays to zero / B after the last word fills, truly still ≥20f | R1 breathing precedent |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- Both variants are **strongly sound-dependent**: in A the hit frame must be on the same frame as the drum hit, in B the fill ranges must
  follow the narration's word boundaries (pin frames using sound-design §4.5 relative start points). Shipped without sound, A reads as
  a seizure and B reads as random color changes; do not use them in segments without an audio track
- Variant A relies on a system variable font (macOS SF Pro) for continuous wght interpolation; with a different font or on a render machine without variable fonts
  it degrades to a few discrete jumps. Confirm font loading and renderer support first, otherwise use the stroke + jump fallback
- Variant A: ≤1 segment per film (P4). A dancing title steals the scene, and two segments in one film undercut each other
- Variant B: ≤6 words per screen. With more words the fill progress cannot be followed; split the line or the shot

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/type-rhythm-sync/
(FontWeightPump.tsx / KaraokeFillSync.tsx)
