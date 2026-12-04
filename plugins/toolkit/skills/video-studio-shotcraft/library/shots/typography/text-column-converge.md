---
id: typography/text-column-converge
name: "Text Column Converge"
summary: "Two words face off and then close in: \"NEW\" on the left and a feature word on the right are pinned at equal screen margins and hard-cut through the list with zero shrinking; only after the last word do they make a single ease-in-out slide to center and lock into a phrase, and a line of small text appears below with a near hard cut. A closing reveal text card."
use: "Segments where a feature list resolves into a product name or tagline (\"NEW x a string of features, then NEW <product name>\"); launch-event style recaps; version number reveals."
duration: "Cycling 7-16f per word x 8-9 words + converge ~36f + rest after the small text; about 5-6s total"
energy: 2
tags: [outro, reveal, word-cycle, monospace, converge]
---

> Energy: machine rhythm with the feel of a fine-print spec sheet, not word slamming.

## Intent
Two words sit on the left and right like a facing table of contents, and the viewer assumes it is just rotating captions; only once the last word
settles does the viewer realize the left and right are two halves of one sentence. The single continuous close
retroactively turns the whole rotation into "suspense setup". The vital point is the **pin**: during the rotation the two words do not move one pixel,
and the left and right screen margins are exactly equal (measured in the original: 412 vs 413@1280). Any gradual shrinking would
spoil the close early and dilute the reveal into a progress bar. The close may happen only once, and it must come after the
last word. This is a closing reveal, not a continuous animation.

## Motion essentials
- The left word's left edge and the right word's right edge are each pinned at equal screen margins (measured in the original: 412/413px
  @1280, x1.5 gives 618/1302@1920); the right word is always positioned by its right edge, whether it gets longer or shorter
- Words change by pure hard cuts with uneven hold lengths (16/12/9/8/7/8/10/12f, machine rhythm
  with a human touch); spacing does not shrink at all during the rotation (precedent: a gradual-shrink version was rejected by the user and redone)
- **One single close**: ~10f after the last word settles, a ~1.2s (36f) ease-in-out
  (cubic) continuous slide brings the two words to rest centered on the screen's vertical midline
- The close end point is computed from the monospace font's actual advance (0.6em+letterSpacing x character count), so
  the two words lock together with exactly one space, no overlap and no gap; no stamp scale, no second correction move
  (demo: eight video-shotcraft feature words rotate, the last word is the all-lowercase wordmark video-shotcraft, the end point is computed from `NEW ` + the wordmark's character count;
  the small text is the second half of the brand line, "CRAFT THE SHOT.")
- ~18f after the hold, the italic small text appears with a near hard cut (4f quick fade, zero movement), sharing
  the left edge of the whole line and the body text size
- Look: cool dark background + very faint top light + vignette/grain; 1-frame brightening at each word change; NEW is secondary gray during the rotation and
  brightens to the primary color with the progress of the close; the close slide adds horizontal motion blur by velocity (≤4px, 0 at rest);
  demo length 180f (exports `TEXT_COLUMN_CONVERGE_DURATION`)

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Screen margin | 618px@1920 (**measured in the original** 412/413@1280 x1.5) | A left/right difference >2px reads as misaligned; the margin is this card's identity, do not change it to a golden ratio |
| Word hold | 7-16f, uneven | Even holds read as a metronome; <7f and the word cannot be read |
| Close trigger | Last word settles +10f (measured in the original 32.4 to 32.7s) | If the settle is too short, the slide starts before the viewer notices "this word is not changing anymore" |
| Close duration | 36f ease-in-out cubic (**measured in the original** ~1.2s continuous slide) | <24f reads as bouncing back into place; >50f reads as dragging |
| Lock advance | 0.6em+letterSpacing per character, monospace font | With a proportional font the advance is unpredictable and the words overlap or leave a gap |
| Type size | 42@1080p (**measured in the original** glyph height ~20/720) | This segment has a fine-print spec sheet feel; enlarge to 60+ and it becomes word slamming (for a single heavy word use outline-word-fill) |
| Small text appearance | Hold +18f, 4f quick fade with zero movement (appears directly between 34.4 and 34.6s in the original) | Adding a slide-in or long fade steals the scene from the close |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- Overlaps in territory with type-rhythm-sync (text property beats) and beat-cut-moves (hard-cut beats):
  in those two cards "the rotation itself is the content"; this card's vital point is the closing reveal of **pinned positions + a final close**,
  and the rotation is only setup. If the segment has no "close and reveal", do not use this card
- The close happens only once. The gradual version that shrank one notch per word was disproved against the original and
  deleted; do not bring it back
- A monospace font is required (the demo uses SF Mono); with a proportional font the lock end point cannot be computed exactly
- In the original, each word change has a 1-frame brightness flicker (a typewriter line-feed feel); the demo restores it as a 1f brightening.
  A flicker >1f reads as a glitch

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/text-column-converge/
(TextColumnConverge.tsx)
Original source: raycast-teams.mp4 28-36s
