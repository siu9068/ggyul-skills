---
id: typography/word-relay-geometry
name: "Word Relay Geometry"
summary: "Three benefit words, each relayed with its own geometry: a large dashed circle spinning down plus a comet arc racing around, then three solid circles trim-growing in turn and closing in to interlock, then a chrome metal sheen sweeping across and resolving to pure white on the beat; the old word shrinks to 0.86 and fades out, the new word reveals outline first, then fill."
use: "Three-point benefit statements (faster/better/stronger); brand-values segments; mid-film progression that needs \"one word, one world\"."
duration: "About 6.0s (180f@30fps: three segments of ≈60f each, 6f overlap between segments)"
energy: 4
tags: [word-relay, geometry, benefit-statement, sheen, outline-fill]
---

> Energy: three-beat progression + continuous geometric motion + background particles, no still frames.

## Intent
Three-point benefit statements are the easiest to turn into three hard-cut word cards. The relay approach gives each word a set of
**geometry that belongs only to it**: the dashed circle is "spinning" (fast), three circles interlocking and closing in is "meshing together" (tight / better),
the metal sheen is "hard material" (strong). The geometry itself argues for the adjective. The third word
gets an elevated treatment (sheen sweep + resolve to white) because it is the conclusion. Background dust, shared stage light, and a three-segment progress bar at the bottom
stitch the three beats into one continuous space; otherwise it is still three cards.

## Motion essentials
(demo version: graphite dark-scene cinematic word card, word list Faster / Tighter / Stronger, 1920x1080 native coordinates)
- The three segments are laid out by frame: Faster 2 to 62, Tighter 56 to 122, Stronger 116 to 180; each segment enters over 14f (snappy,
  `scale 1.06→1` + 10px unblur) and exits over 10f (strong exit ease-in, `scale 1→0.86` + 12px defocus);
  the 6f handoff overlap is a baton pass, not a hard cut; the last segment has no exit and holds 22f after resolving to white
- Each word has three text layers (230px/800, static font Helvetica Neue): an `outline` layer with `-webkit-text-stroke:2px`
  + transparent fill, and a `fill` layer in pure white. **The outline arrives first, the fill is revealed after**; all three layers share `padding: 0.08em 0.1em 0.28em`,
  otherwise mask / background-clip only paints inside the box, cutting off the descender of g and the right edge of the last letter and exposing the outline layer underneath
- For the first two words the fill wipes in horizontally with a ±7% soft-edge `mask-image` (from 10f after entrance, 18f, swift), while the outline layer's opacity
  drops to 0.2 in sync to leave a slight ghost
- Faster's geometry: a large dashed circle (r=400, `dash 10 16`) + an outer ring of 120 tick marks (r=452, slowly turning the other way).
  On entrance it grows from 0.4 to 1 over 22f snappy, while spinning an extra 160° and braking to a stop (flywheel feel), then turns slowly at constant speed and never stops. A 16-segment
  fading white comet arc races along r=400 at 7.5° per frame. "Fast" reads from the relative speed of the two layers + the comet's speed difference
- Tighter's geometry: three solid circles (r=218) with `pathLength=1` + dashoffset trim growth, each stroke starting around its own center with
  `rotate(-90 cx 0)`, delays 0/6/12f, 22f each (out); a glowing dot at the pen tip goes out once the circle is complete. From 92f the circle spacing
  closes 340 to 300 over 14f (swift); on settling the circle lines brighten once and the four intersection points light up as diamond rivet dots (overshoot pop).
  "Tight" is a visible closing-in action
- Stronger has no geometry: from 120f outline, then a vertical chrome gradient (bright top, dark waist, bright bottom); 124 to 148f a narrow white band with a champagne warm tint
  (`100deg`, `background-size:300%`) sweeps from left to right; 146 to 158f it resolves to pure white + one bloom pulse,
  the horizontal light band underfoot expands snappy from 0.2 width, and the stage key light brightens on the same beat. This elevated treatment belongs to the conclusion word alone
- A 40px subline under the word gives product evidence (rise, word by word; the demo uses three video-shotcraft promo lines), a mono counter "01 / 03" at top left,
  an etched logo + the lowercase video-shotcraft wordmark at top right, and a three-segment progress bar at the bottom (label-level texture);
  the camera pushes in very slowly 1 to 1.025 smooth throughout (no shake)

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Three segment timing | ≈60f each, 6f overlap | About 2s per word is the minimum for "read the word + watch the geometry"; overlap <3f reads as a hard cut, >12f and the two words fight on screen |
| Enter/exit windows | Enter 14f snappy / exit 10f exit | Exit shorter than entrance is right (the exit should be decisive); an out curve on the exit reads as "reluctant to leave" |
| outline to fill | 18f swift, ±7% soft edge, outline kept at 0.2 | Keeping a little outline as a ghost is where the texture comes from; drop it to 0 and the letters flatten; a window >30f makes the wipe as slow as a loading bar |
| Dashed circle | r=400, `dash 10 16`, scale 0.4 to 1, extra 160° spin on entrance then brake | The brake is the first evidence of "fast"; a scale start >0.7 loses the "growing out" |
| Comet arc | 7.5° per frame, 16 fading segments | It must be at least 8x faster than the ring for the "speed difference" to read; <8 segments and the tail breaks into a dashed line |
| Trim growth | 6f delay per circle, 22f each | The phase offset is the point of "interlocking in turn"; growing simultaneously reads as three independent circles |
| Close-in | Spacing 340 to 300 (14f swift) + intersection rivets | Closing by <20px shows no action; >60px and the three circles crush into a lump |
| Sheen sweep | `100deg`, `background-size:300%`, 24f smooth | 300% makes the white band cover only a small part of the word width (= a metal highlight); the chrome base layer cannot be skipped, or before the sweep it is a block of gray text |
| Resolve to white | 12f + bloom pulse + light band underfoot | This is the only "conclusion" treatment in the film; remove it and the three words are at the same level, with no landing for the third point |
| Type size and colors | Word 230px/800, subline 40px, geometry `rgba(236,238,244,.42)`, graphite dark scene | Geometry one step darker than the text is the hierarchy; geometry brighter than the text steals the lead |

## Known pitfalls
- The demo was tuned on grayscale/placeholder material. Parameters are a tuning starting point, not production-final;
  the first real use must re-verify them against real material
- **The three words must be three points with the same syntax (in the demo all are comparative single words, 6-8 letters)**:
  the segments are equal length, and the geometry (circle radius, spacing) uses hard-coded coordinates, so with large length differences
  long words push out of the dashed circle or press onto the interlocking circles. When changing the word list, adjust r and the close-in spacing to match
- `-webkit-text-stroke` is a prefixed property: only Chromium/WebKit have it, and in Firefox the outline layer
  is simply transparent (the word disappears). Remotion renders through Chromium so it is fine, but watch out in preview environments
- The `pathLength=1` normalization used by the SVG trim is not fully supported on `<circle>` in some older browsers;
  the degraded behavior is the circle drawing all at once (losing the growth). When porting, verify one frame on the target
  renderer first
- The exit trim is computed directly as "entrance trim minus exit seg": if the two windows are too close
  (segment length <40f), it starts retracting before it finishes growing, and only a small part of the circle is drawn
- The sheen layer and the fill layer are two stacked DOM elements switched by crossing opacity; if the `white` window
  and the `sh` window do not overlap enough, there are 1-2 frames where both layers are half transparent (the text looks gray)
- The third word's elevated treatment can be given only once: if all three words in the film get the sheen there is no sense of conclusion
  (the P4 spirit of not repeating techniques). For sound, the three entrances are three rhythm points, and the third word's resolve to white deserves
  its own accent; see sound-design.md for the rules

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/word-relay-geometry/
(WordRelayGeometry.tsx)
