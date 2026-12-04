---
id: transition/shot-transitions
name: Shot transitions
summary: Three shot handoff styles (push-in white flash, whip-pan with hard brake, mask-wipe portal with depth), chosen by energy gap and seam semantics.
use: Any join between two shots (technique card; after the storyboard lays out the shots, pick one style per seam).
duration: "n/a (technique card; frames per style are in the parameter table, taken from adjacent shot budgets)"
energy: 3
tags: [transition, technique, flash-cut, whip-pan, mask-wipe, portal]
---

## Intent
Each shot card in the library only handles its own entry and ending; there was never a vocabulary for "how to join" shot to shot. A bare cut at a seam leaks out, all at once, the cinematic feel built up shot by shot. Widely praised launch videos (Linear Releases/Agent, frame-extracted and reverse-engineered on 2026-07-11) never have a single bare cut: scene changes rely on depth travel, focus relay, or a black title card building up energy. This card collects three styles: a white flash covering the cut, a whip-pan that swaps scenes inside the blur frames, and a portal that clicks into the detail world.

## Three style selection

| Style | How | Seam it fits |
|----|------|----------|
| A push-in white flash flash-cut | The previous shot's camera pushes in, and a white flash layer straddles the cut point to cover the page change | Interaction passing through, page to page with similar energy (already in the library, absorbed here) |
| B whip-pan (hard brake) | The camera whips sideways to the next scene in one beat; the middle section is motion-blurred beyond recognition and the scene changes inside the blur frames; hard brake before the landing, long tail sliding in | Fast back-to-back feature sections (the brisk high-energy to high-energy option); the landing is a shot where "content needs reading" |
| C mask-wipe portal (depth) | A real element in the page (a card) scales up into a full-screen window, and the new scene grows out from inside the window to take over | Semantic seams: feature overview to that feature's details ("click this card to enter its world") |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A flash-cut | `assets/lib/FlashCut.tsx`, from = cut point − 5, 5f on each side | Usage is detailed in the type-and-filter card; the white flash only covers hard cuts, never as decorative light (Q4) |
| B whip-pan hard brake | Start hold >=20f, then the first 70% of the distance in 30% of the time (blur section, peak ~300px/f), then the last 30% of the distance as an ease-out long tail ~48f sliding into place. Integrate displacement from one continuous velocity curve (3f start + exponential decay); do not apply separate ease-outs per segment (velocity jumps a second time at the joins). Apply directional motion blur by instantaneous velocity (`SpeedBlur` from `_fixtures/Polish`, sd ≈ 0.085 x velocity, capped at 64px), active only during the whip. The reference implementation connects the same displacement curve to a mechanical rolling index counter (Nº 02 to 09) and to a ruler moving with the gallery + a fixed playhead; after landing the target card lifts to 1.2x for readability | Fits landings where "content needs reading": the long tail gives the viewer's eye a slope to catch up. A tail >60f steals the next shot's entry, so err short. Size the span for "peak speed >=300px/f"; below that the blur is not thick enough and the scene change shows through. Join the two scenes on the same horizontal line (same y in page space). CameraMotionBlur subframe accumulation turns the whole frame yellowish at 8-bit and smears show as frame-by-frame echoes; do not use it for whip-pans over bright UI |
| C portal-wipe (depth) | The target card first floats up as anticipation (−10px, 1.03x, neighbor cards dim), then the window scales up over 40f with bezier(0.7,0,0.3,1), slow then fast. The new scene inside the window grows from ~0.42 to 1 with inverse scale compensation (same t as the window geometry). The card face fades out within the first ~28% of travel (opacity 1−t·3.6; any slower and it gets stretched into a full-screen giant-type ghost). **Only 2 layers** of parallax inside the window (far panel factor 0.08 + near 2 cards 0.3, no blur). After passing through, 8f ease to a stop, then still >=30f to read the new scene clearly. The world inside the window is ideally the clicked card's cover "growing up" (reference implementation: the cobalt waveform cover of the "Premiere Forecast" project card in the video-shotcraft Workspace, becoming a view-count forecast world with the same waveform terrain + glass panels + 2 floating metric cards, with the curve drawing to completion with t) | Window geometry and the scene inside must be driven in sync; out of sync reads as a giveaway. Layer count and spread are the readability vital point: a 3-layer + 0.85 spread + blur version was rejected, and passed after being reined in. It must truly stop after passing through; parallax drifting on steals the reading of the next shot |

## Known pitfalls
- Mark the transition style per seam at the storyboard stage (write it into the "key motion" column). Adding it only at the per-shot stage means shifting frames along the whole timeline. Transition frames come out of adjacent shot budgets, same rule as hold budgets (R3).
- Transitions do not stack: one style per seam. Adding a flash on top of the whip-pan blur section or mid-portal reads as a giveaway.
- Style B/C parameters were tuned on placeholder assets and confirmed on real assets; they are not from user production rulings. These are single cases; when they conflict with a ruling, the ruling wins.
- In style C, the new scene inside the window should semantically be the "detail world" of the clicked element (in production, use real detail page screenshots). Stuffing an unrelated scene into the window breaks the semantics and reduces it to a fancy wipe. Use high-resolution textures for the scaled-up element (Q2, it is in close-up the whole time).
- Style C depth parameters are a tuning starting point from handmade placeholder UI (video-shotcraft Workspace / view-count forecast world), not verified on real screenshots. Reference implementation upstream: repos/video-shotcraft/demos/transition/shot-transitions/PortalWipeV2.tsx

## Reference implementation
Style A: upstream: repos/video-shotcraft/template/src/aifl/Main.tsx flash-cut layer (component upstream: repos/video-shotcraft/assets/lib/FlashCut.tsx);
Style B (whip-pan hard brake): upstream: repos/video-shotcraft/demos/transition/shot-transitions/WhipBrakeReal.tsx;
Style C (mask-wipe portal depth): upstream: repos/video-shotcraft/demos/transition/shot-transitions/PortalWipeV2.tsx.
