---
id: camera/crash-zoom-punch
name: Crash zoom punch
summary: A one-beat crash push from the wide shot to a close-up of the target (6f), with a choice of landing. Either overshoot and bounce back (elastic) or hard stop with screen shake (weight).
use: The "call it out" shot in a feature section, pinning the viewer's eye onto a target card or module in one beat; use the hard stop for the stronger emphasis level.
duration: "about 0.5s of action plus holds before and after (action 6-11f, front hold >=30f to establish the wide shot, back hold >=45f to read the close-up)"
energy: 5
tags: [camera, effects, crash-zoom, screen-shake, emphasis]
---

> Energy: High (instant impact, not sustained high energy)

## Intent
A slow push-in (spotlight-hero-card) says "please look"; a crash zoom says "look at THIS!". In one beat it slams from the wide shot to the close-up, leaving the eye no choice. There are two landing textures: the bounce is elastic ("look at this"), the hard stop with shake is weight ("this is the one"). Pick by emphasis level.

## Motion essentials
- zoom accelerates with a 6f ease-in (e.g. 1 to 2.6), and cx/cy converge to the target center on the same ease-in.
- Bounce variant: after overshooting, zoom recovers 3-6% over 5f (2.6 to 2.45).
- Hard-stop variant: from the arrival frame, high-frequency camera shake with exponential decay (amp 14px, τ≈1.8f, dies out in 6f), no bounce.
- Motion blur **only covers the crash push** (the shake segment stays sharp): the demo uses hand-written time sampling (shutter ≈200°, subframes layered with equal-weight opacity 1/(i+1), subframe count adapts to this frame's displacement, capped at 40). Sampling is set so that "echo spacing <= text height" (round A ruling). `<CameraMotionBlur>` also works, but its semi-transparent stacked layers turn the base color gray-yellow on near-still frames. In CrashZoomReal the small page text is only ~14px, so echo spacing is pushed to <=6px (capped at 44 layers), and on high-speed frames each layer gets <=4px of extra micro-blur according to spacing, smearing discrete echoes into a continuous trail.
- 6-8f before the crash push, an anticipatory pull-back of ~3-4% (back off, then charge); the wide hold gets a very slow ~2-3% creep.
- Staging of the bounce demo (CrashZoomReal): a browser window on a warm black ember stage (tilted back 11°, orange backlight + floor reflection). Before the push, four orange corner brackets contract from 150px outside and lock onto the target card (calling it out within the wide shot first); the push straightens the tilt on the same curve. On the arrival frame there is one warm exposure flash (exponential decay ~8f), the surroundings darken 86%, and the target card gets a rim light. After the bounce settles, the camera smoothly moves 320px left to shift the card to the left side, and a set of large readouts lands in the right column (232px number + caption). The last frame is a complete poster.
- Staging of the hard-stop demo (CrashImpactReal): a lime dark-field "tactical HUD". The real page is cropped into a front-on monitor screen, and the stage has a faint grid. A fluorescent viewfinder scans and jumps between cells in the wide shot (card1 to card5 to card4, 8f snappy each), tightens and locks over 28f and shows a LOCK tag, and only then crash-pushes (0.76 to 2.35, subframe spacing <=8px, capped at 36). The arrival frame is the "impact frame": outside the card 1f fluorescent, then 1f afterglow, then near black (the only full-frame impact in the whole film), with two fluorescent shockwave rings expanding from the card edge. The card does not lift or glow (it lands solid). After the shake dies out, one scanline sweeps across the card face once, and HUD readouts in the left and right columns (TARGET / OWNER / STATE and a 250px monospace "P0") land staggered. The 126f tail holds 42f.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Crash push duration | 6f (4-8f) | >10f reads as an ordinary push-in, the impact disappears |
| Target zoom | 2.4-2.8 | Frame the end so the target card fills 60-75% of the frame |
| Bounce amount | 3-6% of zoom | Too much reads as a spring toy |
| Shake envelope | 14px·e^(−t/1.8) | Amplitude must clear the visible threshold (perceptibility ruling); >20px reads as a glitch |

## Known pitfalls
- The end point must be a high-res texture slot (card4-hires level): after the push you stay on its close-up the whole time, and a low-res screenshot blurs the text (Q2). Process the end point first with Q2's high-resolution rasterization technique.
- Do not mix the two variants: a shake after a bounce reads as a mistake. At most 2 crash zooms per film (in the spirit of P4 technique deduplication).
- Parameters were tuned and promoted on placeholder assets and are not production-final; re-verify after the first real use.

## Reference implementation
upstream: repos/video-shotcraft/demos/camera/crash-zoom-punch/
(CrashImpactReal.tsx / CrashZoomReal.tsx)
