---
id: typography/title-demote-to-label
name: "Title Demote to Label"
summary: "Two variants of a big title demoting into a section label: A, the big title reveals at center, holds a beat, then continuously shrinks to 0.3x and travels to the top-left corner to become the section label while the content area grows beneath it; B, the same pattern but the entrance includes a text-selection highlight block that sweeps in and is then removed."
use: "Chapter openers (the title is the lead first, then yields to the content); section handoffs in tutorial or feature-demo films; variant B adds an identity hint for text/editing products."
duration: "A ~3.7s (112f) / B ~4.5s (134f); the demo plays both back to back, 246f"
energy: 2
tags: [transition, title, section-label, layout, chapter]
---

> Energy: a layout-change shot for atmosphere.

## Intent
The usual fate of a chapter title is "appear, disappear, content enters", and the title and the content never meet.
This card makes the title **demote instead of exit**: the big centered title holds a beat to announce the topic, then in a single continuous
tween shrinks to 0.3x and flies to the top-left corner, where it becomes this section's column label. It is still on screen,
only it has gone from lead to door sign. The viewer gets spatial memory for free: the big word from a moment ago is
the small word in the top-left now, and this section is about it. The content skeleton starts growing while the demotion is still in progress,
so the handoff has zero gap.

## Motion essentials
- The demotion is **one continuous tween**, 26f asymmetric in-out (bezier(0.6,0,0.18,1): decisive start, very soft landing):
  scale 1 to 0.22 (220px title to ≈48px label) + position (960,540) to (216,196) on the same curve. Split into two segments (shrink first, then fly) it reads as two actions
- transform-origin left center; the centering offset translate(-50%) goes to zero in sync with the tween
  (`translate(${-(1-dem)*50}%, -50%)`). If it does not go to zero, the end point is off by half the width
- Entrance reveal: the title rises letter by letter from under a mask line (rise, 16f per letter, 1.6f stagger), and the vermilion period pops in 10f later with overshoot;
  the mono eyebrow "CHAPTER 01" tightens its letter spacing from wide. After the reveal it must hold ≥18f before demoting (demo 20f, with a very slow 1.5% push-in during the hold).
  If it shrinks before settling, the announcement beat is lost. The eyebrow fades out over 6f as the title takes off, and before it lands the label prefix "01 /" wipes in from the left to take over
- Content grows in a stagger (the demo is video-shotcraft's storyboard workbench page; the two section titles use the brand lines "Frame." and "Craft.":
  A = 60px intro + three cards (shot recipe card / user review / beat-sync card); B = 58px storyboard script + an in-sentence selection, then a connecting line, then a side note matching a shot card): each block is revealed by a crop from the left (width 0.3 to 1, text not squashed) + a 30px rise and fade-in,
  staggered dense first, then sparse. Growth starts 12f into the demotion, so the content is growing while the title is still flying. That overlap is where the "no-gap handoff" comes from.
  The full-width divider is drawn a few frames later; do not let it grow in the same frame on the title's flight path
- Variant B selection highlight: the left edge and the width are tweened as two separate percentages. On sweep-in the width goes 0 to 100%
  (covering, 10f); on removal the left edge goes 0 to 100% (moving out of the way from the left, 8f). The demotion starts only after the highlight is fully gone
- The demotion flight adds directional motion blur from the frame-to-frame position difference (0 at rest); in variant B the selection uses the accent color at 20% transparency + an insertion cursor that follows the right edge
- Playing both variants back to back no longer uses a white flash: they share one stage. A's content exits with an ease-in rise over 12f, then B's big title reveals in place;
  before B demotes, A's label moves up one line, shrinks to 0.7, and turns gray as "the previous section", and B's label lands in the same slot (the way to chain several sections without stacking)
  (demo exports `TITLE_DEMOTE_TO_LABEL_DURATION` = 246f, look = paper)

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Demotion tween | 26f asymmetric in-out, scale to 0.22 (landing at ≈48px) | <14f reads as the title being knocked away; an end scale >0.45 makes the label too big and it crowds the content; a label <40px is unreadable |
| Hold beat | ≥18f at rest after the reveal | Skip this beat and the title leaves before the viewer finishes reading it, wasting the demotion |
| Content stagger | Dense first, then sparse; blocks 18-22f, width 0.3 to 1 | Everything growing at once reads as a page refresh, not "growing" |
| Growth start | Demotion start +12f | Waiting until the title fully lands leaves 8f of dead air |
| Selection highlight | Sweep-in 10f / hold 10f / remove 8f, accent color at 20% transparency | A highlight hold <5f reads as a flicker bug; demoting before it is fully removed makes the color block fly along, which looks messy |
| Two-section handoff | Old content exits with a 12f rise; old label moves up one line over 16f and turns gray | If the old label does not make room, the new label lands on top of it = a label graveyard |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- Division of labor with the scene-lock technique of "pinning the title into 3D space and letting it deform with camera perspective" (now retired)
  (spatial type): this card is a continuous 2D demotion in layout hierarchy (layout type). Use that card when you want "the title to
  live in the product's space", use this card when you want "the title to become the column name"; pick one per film
- Nothing else may move on the demotion path. The title's flight is the only focus on screen; the skeleton growing
  below its landing point does not compete (its start is offset), but pop-ups or cursors entering in the same frame will compete
- When chaining several sections (one demotion per section), the top-left labels must **move to a new line, not stack**: when the new label lands
  the old label moves up to make room, otherwise from the second section on the top-left corner becomes a label graveyard
- Variant B's selection highlight is a product hint that "this text can be selected". For products that are not editors or documents
  it carries no meaning; do not add it just for looks
- Title copy ≤3 words: after demoting to 0.3x it still has to work as a readable label, and a long sentence shrinks into a gray line

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/title-demote-to-label/
(TitleDemoteToLabel.tsx)
Original source: perplexity-promo 16-18.5s; variant B derived from framer text-selection-title
