---
id: interaction/picker-carousel-feature-cycle
name: Picker carousel feature cycle
summary: A mobile-style vertical picker. The focus pill stays still and the content passes through it; each item snaps in with a clear outQuint deceleration and then comes to a full stop; opacity, font size, and gray level are layered by distance to the center, and the pill does a very light scaleY breath when an item lands.
use: List shots that call out feature or scenario names one by one; interaction demos of "pick one"; showcasing picker-type controls in mobile products.
duration: "about 3.6s (108f@30fps)"
energy: 3
tags: [interaction, picker, mobile, carousel, snap]
---

> Energy: Medium (each snap is a beat; 5 beats advancing at a steady pace)

## Intent
Make the physicality of "choosing" visible: the focus frame is fixed, and it is the content that scrolls and
gets caught. After each item stops it must **truly stay still for a few frames**: continuous scrolling reads as a
loading animation, and only the pause reads as "this item was selected". Distance falloff (opacity + font size +
gray level decaying across three channels at once) is the only means of keeping the viewer's gaze locked on the
middle row.

## Motion essentials
- Viewport 300×170px (5 rows × rowH 34), the focus pill fixed at the 3rd row position (`top: rowH*2`), white fill +
  1px `#E3E3E6` outline + `0 2px 8px rgba(0,0,0,.06)`.
- The whole run `t 0.05→0.95` is cut evenly into STEPS=5 steps; displacement within a step is
  `outQuint(min(1, local/(1−HOLD)))`, and the tail segment of HOLD=5/14 does not move at all
  (each step ≈0.65s = travel ≈0.42s + still ≈0.23s).
- The list as a whole uses `translateY(rowH*2 − pos*rowH)`: the content moves, the pill has zero displacement.
- Distance falloff (`d = |i − pos|`) in three segments: opacity 1 to 0.55 when `d≤1`, 0.55 to 0.18 when `1<d≤2`;
  fontSize 17 to 14px (by `d/2`); color INK when `d<0.5`, MID when `d<1.5`, `#B9B9BE` farther out.
- Inline icon opacity `max(0, 1 − d*1.6)`: only the focus row's icon is visible.
- After landing, the pill breathes once with `scaleY 1 + sin(min(1, land/0.6)·π)*0.06`
  (`land` is >0 only inside the HOLD segment, so it breathes only once the snap is complete).
- 26% alpha fade masks at the top and bottom of the viewport (`mask-image` transparent to opaque), so entering and
  leaving items fade out naturally.

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Row height / visible rows | rowH 34px × 5 rows, focus on row 3 | The visible row count must be odd, or the focus row is not at the visual center |
| Steps | STEPS=5, window t 0.05 to 0.95, even | 5 beats is the comfortable upper limit for 3.6s; 7 beats squeezes each beat to 0.46s, unreadable |
| HOLD | 5/14 ≈ 0.357 (tail of each step still ≈0.23s) | **The crux**: HOLD at zero becomes even scrolling and completely loses the "snap" meaning |
| Snap easing | outQuint (applied to local/(1−HOLD)) | outQuint's sharp deceleration is the feel of "caught by a magnet"; outCubic is too soft |
| opacity falloff | 1 to 0.55 (d≤1) to 0.18 (d≤2) | Keeping adjacent rows at 0.55 lets the viewer sense "there is more above and below"; drop to 0.3 and the row feels isolated |
| fontSize falloff | 17 to 14px, by min(1, d/2) | The size difference is the second layer of depth; opacity alone looks flat |
| Icon visibility | max(0, 1 − d·1.6) | Only the focus row carries an icon, as an extra marker for "current item" |
| Pill breath | scaleY 1 to 1.06 to 1, completed within 0.6·HOLD after landing | 0.06 is already the limit; any larger reads as the pill moving on its own and steals the content's scene |

## Known pitfalls
- The pill must be a **fixed layer with zero `translateY` displacement**, and the `scaleY` breath must not carry
  displacement either; otherwise the focus frame drifts and the meaning of "content passes through the focus" fails
  immediately.
- Writing the distance falloff on `fontSize` triggers a per-frame reflow (the row height is fixed so the layout does
  not jump); if the row height becomes auto it will jitter. rowH must be hard-coded.
- Do the fade with a `mask-image` alpha mask, not by layering paper-colored blocks: once the background is a gradient
  or has light blobs, a color-block mask exposes rectangular boundary bands.
- The 24×24 square app icon on the outer left (dark fill + reversed video-shotcraft logo) is positioned relative to
  the frame center with `margin:-12px 0 0 -186px`; if you change the viewport width you must change 186px too.
- ITEMS are 7 video-shotcraft feature names ("Shot recipe cards" and so on). When swapping in other feature names,
  length changes affect how centered it looks; if a single line exceeds 300px, reduce the font size instead of
  wrapping.

## Reference implementation
upstream: repos/video-shotcraft/demos/interaction/picker-carousel-feature-cycle/
(PickerCarouselFeatureCycle.tsx)
