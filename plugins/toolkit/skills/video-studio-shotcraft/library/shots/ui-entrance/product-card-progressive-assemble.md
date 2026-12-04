---
id: ui-entrance/product-card-progressive-assemble
name: "Product Card Progressive Assemble"
summary: "A detail card builds itself as if being scraped field by field: a \"fill cursor\" jumps ahead slot by slot, image, title, and category pills pop in turn, the original price appears and is struck through and demoted while an accent-color new price springs out, body lines reveal one by one with a highlight block brushing left to right, color swatches light up, the button fills, and the whole card pushes forward with a very slow scale throughout."
use: "Capability demos for product or item detail pages; the main shot for \"structured extraction\", \"autofill\", or \"data grows by itself\" stories."
duration: "about 5.7s (172f@30fps)"
energy: 3
tags: [card, autofill, cursor, form, price, stagger]
---

> Energy: a dense run of continuous small events with no single burst; the forward push keeps the sense of progress.

## Intent
If a detail card simply fades in, the viewer only sees "there is a card." Placing it field by field turns the card into **a form being filled in**: each field arrives on its own, and the viewer's attention is led through the card's information structure: where the image is, where the title is, where the price is, where the key body text is. The price strike-through demotion is the only semantic event in the whole film (not an "appearance" but a "change"), so it is placed in the most visible spot in the middle section.

## Motion essentials
(demo: porcelain-white look, native 1920 coordinates; a 1520×840 detail card fills 79% of the frame width. The product is video-shotcraft itself: the logo sits in a studio shot, and the title Shotcraft, the selling points, and the color swatches are all its own)
- The field schedule uses 30fps frame numbers directly: cursor arrives at image 8 / title 20 / pill 30 / price 42 / body 76 / swatches 96 / button 114. Each field starts placing 2f after the cursor arrives. Within a group the spacing is 3f (pills, body lines, swatches); across groups it is 10-20f. The density of the spacing is the information grouping.
- Fill cursor: a cobalt 2.5px stroke box + 6px soft outer glow + a small AUTOFILL tag. Between two adjacent field boxes it interpolates position and width/height at the same time with an asymmetric in-out (`cubic-bezier(.4,0,.2,1)`, 6f). At the end it tucks into the button (ease-in 8f fade-out). This is the only light effect in the whole film.
- Skeleton slots: before a field is placed, its slot holds a light gray skeleton bar, which fades out with the field's progress as it lands. It reads as "the form is being filled," not "elements are appearing."
- Two placement styles: `rise` (move up 10-26px + defocus 6px to 0 fade-in, expo-out 14f) for image/title/price/body; `pop` (physical spring damping 13, scale 0.4 to 1 with one visible overshoot) for pills and swatches. Small pieces pop, large pieces rise.
- Price demotion at f62 ($449 fully placed, then hold 18f): within the same 6f window, "scale 1 to 0.46 + turn gray + 9px strike-through drawn from the left." From f63 the cobalt new price Free (Apache-2.0 open source) springs (damping 14) from 1.18 down to 1, and an OPEN SOURCE chip slides in at f69.
- Marker highlight: a cobalt 16% fill block with `scaleX 0→1` (origin left), starting at f86 / f90, 6f each. It is faster than field placement and reads as "one stroke of the pen."
- Button: the ink-black fill starts at f116 and fills left to right over 12f; the label fades in at f122.
- Whole-card breathing: `scale 1→1.035` (asymmetric in-out) spread over 0-132f; entrance 0-14f scale .96 to 1 + move up 30px; the last 40f is a still freeze.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Field schedule | Cursor 8/20/30/42/76/96/114, placement +2f | 3 frames between same-kind fields, 10-20 frames across kinds; making everything evenly spaced reads as a mechanical roll call |
| Cursor jump | 6f, swift in-out, box shape morphing in sync | <4f reads as a flash; >10f the cursor trails behind the fields and "scraping ahead" becomes "selecting after the fact" |
| Single-field travel | 14f expo-out | Travel much longer than the in-group spacing means several fields in a group move at once, so the frame "surges" instead of "ticks" |
| rise offset | 10-26px (by font size) | Large titles move more, small text less; >40px fights the direction of the whole-card push |
| pop | spring damping 13, 0.4 to 1 | Pills and swatches are small, so the overshoot does not hit neighbors; using pop on large pieces looks cheap |
| Price demotion point | f62 (hold 18f after the price lands) | You must leave time to "see the original price clearly first"; right after placement it reads as always having been a sale price |
| New price spring | damping 14, 1.18 to 1 | The only scale-up rebound event in the film; lower damping wobbles twice and competes with the strike-through beside it |
| Highlight brush | 6f, `scaleX` from the left | 5-6f is marker-pen speed; >12f reads as a background color gradient, not a stroke |
| Whole-card push | `scale 1→1.035`, 0-132f | Spread over 4.4s it is pure breathing; >8% and the card hits the frame edge |

## Known pitfalls
- The field boxes (cursor landing points) are hard-coded absolute coordinates. After changing font size or copy, update the boxes in the `F` table to match, or the cursor will not frame the fields.
- The last field settles at ~f128, followed by ~1.3s of only a very slow push. That is time for the viewer to read through the whole card; do not cut it as a bug.
- The three body lines are hard-coded `white-space: nowrap` (34px, line width ≤ 700px). Longer copy or Chinese text will overflow the card edge; in production, re-fit font size and line length.
- The new price and discount chip are absolutely positioned (x estimated from the width of 112px bold digits). If the number of price digits changes, re-layout, or the chip covers the text.
- The content is a video-shotcraft sample fill ($449 struck to Free, selling-point copy, four brand swatches; $449 is only an illustrative original price). The field structure itself is the reusable part. With real product data the number of fields often changes, so re-space the schedule by the new field grouping.
- The highlight starts (f86/90) 8-9f after its line starts placing (f78/81). If you change line placement timing, change the highlight to match, or you get "highlight first, text later."
- `BLUE` (cobalt) is the only hue source on the card (cursor + new price + chip + highlight). To switch brand color, change the look's accent; everything else is neutral.

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/product-card-progressive-assemble/
(ProductCardProgressiveAssemble.tsx)
