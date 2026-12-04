---
id: ui-entrance/avatar-bracket-carousel
name: "Avatar bracket carousel"
summary: "A \"Your ___ agent\" fill-in-the-blank layout: four corner focus brackets stay pinned mid-sentence while an avatar queue spring-rotates vertically through them three times; the avatar in the frame grows and sharpens, avatars outside shrink, fade, and blur by distance, the role label swaps in sync, and the brackets breathe 7% at each switch"
use: "Enumerating capabilities as \"one slot, many roles\"; the core one-sentence shot for team, identity, preset, or persona products"
duration: "About 5.2s (156f@30fps)"
energy: 3
tags: [carousel, avatar, focus-bracket, fill-in-the-blank, spring, rotation]
---

> Energy: three evenly spaced switches form a steady metronome; the focus-bracket pulse is the only decorative motion.

## Intent
"Our agent can be a director, editor, animator, sound designer" listed on four lines is just a checklist. Put into one slot inside one sentence,
it becomes a promise plus four proofs: the sentence stays still, only the person in the slot changes. The four corner focus brackets are what make this work.
They do not take part in the rotation, but they pin the viewer's eye to that 92×92 box, so the four swaps read as
"the same position" and not as "four avatars drifting past".

## Motion essentials
- The position value `pos` is the sum of three spring segments: `[0.24, 0.46, 0.68].forEach(s0 => pos +=
  seg(t, s0, s0+0.14, k => E.spring(k, 0.25)))`. It is a continuous value, not an index jump, so at any
  moment you can compute how far each avatar is from the slot
- Distance drives everything: `d = |k - pos|`, then `scale = max(0.5, 1-d*0.38)`,
  `opacity = max(0, 1-d*0.62)`, `blur = min(3, d*2.4)`, `translateY = (k-pos)*76`.
  All four properties come from one distance value, so entering and leaving the frame stay in sync without separate timing
- The queue is absolutely positioned and stacked on a 0×0 anchor at `slot` (`left:-29px, top:-29px` self-centers);
  vertical offset comes entirely from `(k-pos)*STEP`. Avatars outside the frame still render; opacity and blur hide them
- The entrance is a separate layer on top of the rotation: `el.style.opacity = op * seg(t, 0.02+k*0.03, 0.12+k*0.03)`.
  The four avatars build the queue within the first 0.15, staggered by 0.03; after that this term stays at 1 and the rotation takes over
- The role label has its own setup but shares `pos`: `opacity = max(0, 1-|k-pos|*2.2)`. The falloff slope 2.2 is much
  steeper than the avatar's 0.62, so a label is gone completely beyond 0.45 slot distance and two labels never share the screen
- Bracket breathing: `breath = Σ sin(seg(t, s0, s0+0.1) * π)`, take `min(1, breath)`, multiply by 0.07,
  and add it to scale. The sine envelope peaks at the middle of the switch and returns to zero when it ends

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Switch points | 0.24 / 0.46 / 0.68, interval 0.22 (≈34f / 1.14s) | The interval is the time needed to read one role; <0.12 viewers cannot read the label, >0.3 the metronome feel falls apart |
| Switch travel | window 0.14 (≈22f), `E.spring(k, 0.25)` | Travel takes 64% of the interval, leaving about 12f of rest; damping 0.25 gives one clear rebound, lower values wobble twice and interfere with the neighboring switch |
| Step | STEP=76px (frame 92px, avatar 58px) | Step must exceed the avatar diameter or neighbors overlap; 76/92 means an exiting avatar still shows a corner, hinting at the queue |
| Scale falloff | `1 - d*0.38`, floor 0.5 | One slot away shrinks to 0.62; a steeper slope makes exits more decisive, but the 0.5 floor is hit sooner and the queue becomes "two sizes" |
| Opacity falloff | `1 - d*0.62` | Fully gone beyond 1.6 slots, so about 3 avatars are always visible; dropping the slope to 0.3 shows all four, which weakens the "locked" meaning of the viewfinder |
| Blur falloff | `d*2.4`, cap 3px | Blur hints at depth of field; slope 2.4 gives the neighbor about 2.4px; >4px the neighbor turns into a color blob and no longer reads as an avatar |
| Label falloff | `1 - d*2.2` | The slope must be much larger than the avatar's 0.62: labels are text, and two half-transparent overlapping lines are the hardest thing to read |
| Bracket pulse | window 0.1, `sin(·π)` × 0.07 | 7% reads as "clicked into place"; >15% the bracket becomes the subject and steals attention from the avatar swap |

## Known pitfalls
- Four avatars for three switches: `pos` ends at 3, exactly the last one. Adding a fifth avatar needs a fourth switch (and the
  last switch must finish before 0.86 to leave rest time); otherwise the end of the queue never enters the frame
- The switch points are a hardcoded array that appears in two places (the `pos` sum and the `breath` sum). Changing the beat means changing both;
  missing one makes the bracket pulse drift out of step with the avatar swap
- The gap between the entrance stagger and the first switch is only 0.09 (entrance ends 0.15, switch at 0.24). More avatars push back
  the entrance end point (`0.12+k*0.03`); with 5 or more, move the first switch later
- Avatars are white line icons on neutral gray gradient circles (the gray steps only separate queue items); the accent color is used only on the four
  SVG corner marks of the focus bracket (and one dot on the label chip). Keep this split when you swap in real avatars; the avatars should not grab the color
- The four paths of the focus-bracket SVG and the 92×92 viewBox use hardcoded coordinates (`M4,26 L4,4 L26,4` and so on). Changing
  the frame size means re-marking the whole set; changing only the container width and height distorts the corner marks
- The sentence "Your ___ agent" (demo: the video-shotcraft agent crew Director / Editor / Animator / Sound) is centered with flex + gap:22px, and the slot width is fixed at 92px so the sentence does not
  reflow when avatars change. When switching to a Chinese sentence, check that character width on both sides of the slot does not pull the slot off the frame center

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/avatar-bracket-carousel/
(AvatarBracketCarousel.tsx)
