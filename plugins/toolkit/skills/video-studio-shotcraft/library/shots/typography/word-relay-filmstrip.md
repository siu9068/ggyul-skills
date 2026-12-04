---
id: typography/word-relay-filmstrip
name: "Word Relay Filmstrip"
summary: "A left column of equal-height page cards alternating dark and light scrolls in steps (the focus card fully lit, neighbors defocused and darkened), while a large serif word on the right relays in place (constant noun + rotating verb); the column scrolls one card only at the moment the word changes, and the word block's vertical center aligns exactly with the current page card's midpoint."
use: "Enumeration segments of \"one subject x many capabilities\" (Shotcraft frames/builds/ships…); portfolio or case-study reels; a tour of a product across several scenarios."
duration: "~1.5-2s per word x 3-4 words; demo 180f (6s)"
energy: 2
tags: [ui-entrance, word-relay, filmstrip, serif, editorial]
---

> Energy: an editorial feel; the rhythm comes from the "click" of each word change.

## Intent
The left side is evidence (a filmstrip of page screenshots), the right side is the argument (the big word): each time the verb changes,
the filmstrip steps forward one frame with new evidence, so text and image annotate each other. The vital point is the **step system**:
the left column is completely still most of the time and scrolls one card only at the moment of the word change (the scroll = the mechanical act of swapping evidence).
Continuous scrolling would demote the left column to background decoration and the word change would lose its "click". The second vital point is
**alignment**: the vertical center of the big word block must align exactly with the current page card's midpoint (pixel-level);
if it is off, the whole layout's "editorial rigor" collapses.

## Motion essentials
- Stage: graphite near-monochrome dark scene + gold accents. Left column: equal-height page cards (940x530, spacing 105) stacked vertically,
  forced to alternate dark and light so the scroll steps are visible; within the word-change window, an 18f asymmetric in-out (EASE.swift) scroll of exactly one card height,
  zero movement the rest of the time, with vertical motion blur on the fast part
- Depth of field: by distance from focus `dist = |card top - 275| / 635`, neighbor cards are darkened by `0.68·dist`, scaled to 0.94, and blurred ≤3px.
  When stepping, the new evidence "comes into focus"
- Right side: serif (Didot-like, 140px), two lines. The subject noun "Shotcraft" in upright secondary ink stays constant; the verb in white italic relays in place:
  the old word grays out over 10f, then from the cut point rises out over the top edge of the mask with an 8f ease-in (out first); the new word starts at cut point +7f and rises letter by letter from the bottom edge of the mask
  (1.2f stagger, the gold period arrives last; in second). Out first, then in, with no ghosting allowed (precedent: the v2 ghost "resebuilds" was caught)
- Gold leader line: from the focus card's right edge to the word block's center line at y=540; it retracts over 6f from the start of the word change and redraws over 16f from cut point +10f.
  Above the word block a mono index 01/03, below it a 32px evidence footnote that relays in sync with the verb
- Alignment: each of the word block's two lines is a 154px line box, `top = 540 - 154`, so the overall center = current card top + card height/2 = y540@1080p
  (exact to the single pixel)
- Scroll and word change are synced: the scroll starts when the old word starts graying, and ends when the new word settles

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Page cards | Equal height (530px@1080p), alternating dark and light, about half the screen wide | Unequal heights or same-tone cards and the steps do not read; cards too narrow lose the weight of "evidence" |
| Word period | ~45-60f per word | <40f and the word cannot be read and the filmstrip cannot be seen clearly; word periods do not need to be even |
| Scroll window | ~16-18f asymmetric in-out, exactly one card height | Continuous scrolling = violating the vital point; overshooting or undershooting reads as a mechanical fault |
| Word relay | Old word grays out, then rises out over 8f; at cut point +7f the new word rises letter by letter (16f per letter, 1.2f stagger) | Crossing in the same frame always ghosts; a gap >10f reads as a dropped frame |
| Vertical alignment | Word block center = current card midpoint (pixel-level) | A single-point user comment: "the text height must align with the midpoint of the page in the middle"; a difference >8px is noticeable |
| Fonts | Serif Didot-like, verb in white italic / noun in upright secondary ink | Sans serif loses the "editorial" feel; the verb must be brighter than the noun, since it is the one that changes |
| Neighbor defocus | Darken 0.68·dist, shrink 6%, blur ≤3px | Without darkening the neighbor cards compete with the focus card; blur >5px and they no longer read as pages |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- Division of labor with text-column-converge: that card is a reveal play where left and right face off and close in;
  this card is a vertical evidence stream + in-place relay, with no close and no reveal
- Division of labor with pill-slot-cycle: that card is a capsule slot that rotates UI elements;
  this card is a layout-level system pairing image and text
- Production material: the page cards should use real screenshots (the demo uses hand-built fake pages: storyboard script / render pipeline / final-cut PR review, each verb stops on
  its matching evidence card, with a known residual gap); screenshot brightness must be sorted into tiers by hand so the alternation stays readable

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/word-relay-filmstrip/
(WordRelayFilmstrip.tsx)
Original source: perplexity-promo.mp4 ≈76-90s
