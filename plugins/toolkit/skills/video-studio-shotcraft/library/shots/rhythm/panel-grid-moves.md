---
id: rhythm/panel-grid-moves
name: "Panel grid moves"
summary: "Panel rhythm. comic-panel-split cuts slanted comic panels showing three camera angles of the same subject; click, click, click, three panels freeze, then the last panel's slanted edge eats the screen and becomes a poster."
use: "Using \"panels\" as a rhythm device: multiple frozen angles of the same subject side by side, cut out panel by panel on the beat; hitting beat points."
duration: "156f, about 5.2s (full-screen side shot 20f + three-cut panel freeze + screen takeover + poster hold)"
energy: 4
tags: [ui-entrance, comic, split-screen, freeze-frame, rhythm, beat-sync]
---

## Intent
What sets this card apart from wall-reveal-moves is its anchor: that one is "how a whole wall enters" (a one-time reveal), this one is "how panels work as a rhythm device". The panel split happens on the beat, and each panel change is a drum hit. A is parallel: the frame is split open by three slanted seams, click click click, three angles of the same product freeze at once, and after one beat the last panel's slanted edge sweeps across and eats the full screen. This is Scott Pilgrim's split-screen language. It suits multiple views of a single product (demo: a prime lens engraved with video-shotcraft, the three caption boxes numbered "Shot 01 / 02 / 03", landing on a "Craft the shot." poster after the takeover).

## Style options
| Style | How | When to use |
|----|------|------|
| A comic-panel-split | Full-screen 3/4 side shot 20f, then three 12 degree slanted seams cut from top to bottom one every 4f, each corresponding panel hard-cuts and pops in (5f scale 1.07 to 1 + white flash); three panels = full body / detail close-up / macro of the same subject; freeze 29f kept alive by the subject's own motion; last panel pulls back 2f then sweeps over 14f to eat the full screen as a poster | Multiple views of the same subject side by side; comic-style sections |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A slanted seam | SVG double line: ink edge + cream paper core (18px total), 12 degree slant, each cut drawn top to bottom over 3f | The paper-core slanted seam is the crux of the comic feel; straight seams read as a split-screen tool |
| A keep alive | during the freeze the subject moves on its own: focus ring turns 26 degrees, aperture blades close, full-body panel pushes in very slowly | Three fully still panels read as a screenshot collage; "the lens is working" carries more content than a slow push |
| A caption box | cream fill + 4px ink stroke + 7px hard drop shadow, tilted -2 degrees, stamp-pops in, lives inside its panel and is covered along with it | The second anchor of comic language; floating above the panels is a visible mistake |
| close | about 50f poster hold after the last line of text is revealed (only a very slow 1.5% push-in) | R1; align the unmask frame and the takeover end value pixel for pixel to avoid a jump |

## Known pitfalls
- The demo was tuned on fictional content (a vector lens). Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- The three panels must be **different camera angles of the same subject**. Filling the three panels with different content reads as a bento layout, not comic panels, and the meaning falls apart.
- Beat-hitting and strongly sound-dependent: three clicks, one per panel (sound-design §4.5). Panels that do not hit the beat are just a layout animation.
- Draw the subject as SVG vectors (or use high-resolution footage): the panel angles zoom up to 2.45x, and bitmap screenshots blur when enlarged (Q2).
- At most one panel-style section per film. The panel language is too recognizable; two sections collide.

## Reference implementation
upstream: repos/video-shotcraft/demos/rhythm/panel-grid-moves/
(ComicPanelSplit.tsx)
