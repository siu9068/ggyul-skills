---
id: outro/ui-strip-away-outro
name: "UI strip-away outro"
summary: "A subtractive close. After Publish is clicked, the whole editor UI evaporates layer by layer from the edges to the center, staggered; on the black field only that button remains, sliding to screen center and scaling up, then it fades out and hands off to the wordmark end card."
use: "Outros with a \"publish/done\" meaning; product closes that want to say \"after one click all the complexity disappears\"."
duration: "about 4.8s (144f: cursor in place 34f, evaporate about 40f, button alone, wordmark takes over, wordmark hold >=1s)"
energy: 3
tags: [outro, ui, subtractive, evaporate, wordmark, button]
---

## Intent
Every close in the library is "additive": outro-group-photo-launch has elements fly in for a group photo, and the logo sting holds then adds an easter egg. This card is the only "subtractive" route. A click sets off the exit of the entire UI, and the black field keeps only the semantic focus (the button that was clicked), translating "publish = complexity goes to zero" into a motion narrative. There are two cruxes. **The evaporation must be orderly**: from edges to center, one layer every 4f, each layer with directional displacement (each scattering off-frame). Random order or everything vanishing on the same frame reads as a power-loss glitch. **The button is the only survivor and must move**: during the evaporation it slides from the toolbar corner to screen center and scales 1.5x, with a white halo strengthening as the field goes black. This completes its promotion from "UI control" to "ceremony lead". Finally it fades out and gives the black field to the wordmark.

## Motion essentials
- 6 evaporation layers: sidebar, properties panel, canvas cards, toolbar ends, canvas base, toolbar middle. Starting +4f after the click, one layer every 4f. Each layer STRIP_DUR 14f, Easing.in(quad) accelerating exit, fade + directional displacement + 0 to 7px evaporation blur (sidebar -140,0 / panel -90,20 / toolbar ends ∓80,-60 / canvas base 0,40 / toolbar middle 0,-50).
- The 4 cards on the canvas are each staggered a further 3f, with displacement alternating left and right (±70px). A large block vanishing as one piece reads as a layer being deleted; breaking apart is what reads as "evaporating".
- Background goes black: as the canvas base layer evaporates (20f starting at +20f), gray base to #111110.
- Button: on click, a spring(damping 12, stiffness 220) compression pulse. During evaporation, position/size interpolate toward screen center (18f, inOut cubic), scale x1.5, white halo 30 to 70px strengthening with the black field. From +52f, a 12f fade-out.
- Wordmark takes over: at +62f, spring(damping 14, stiffness 90) fade-in + 86% to 100% scale, end card on black.
- The cursor fades out within 10f after the click. The lead has changed, so the cursor must exit.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| layer stagger | 4f x 6 layers | All vanishing on the same frame reads as power loss; >8f drags into slow demolition and the ceremony falls apart |
| per-layer duration | 14f, ease-in accelerating | An ease-out exit reads as "floating away", not "evaporating"; >20f feels sticky |
| evaporation order | edges to center, the button's layer last | Center emptying first reads as a glitch; the button's layer leaving first collapses the whole card |
| displacement range | 50-140px, each in its own direction off-frame | No displacement, pure fade reads as adjusting opacity; same direction reads as the whole screen panning |
| button move | 18f slide to screen center + scale x1.5 + stronger halo | Without the move, a small button sits in a corner on black and reads as missed in the delete; move first, then vanish, never reversed |
| wordmark takeover | enters about 10f after the button fades, spring settle | On screen together with the button, they compete; an empty black gap >20f looks like the video ended |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. Parameters are a tuning starting point, not final production values; verify against real footage on first real use.
- Division of labor with outro-group-photo-launch: the group photo is the "additive" peak final shot (full-cast curtain call for a multi-feature product); this card is a "subtractive" close (one action's meaning, getting quieter as it goes). Pick one by product character; do not give one film two closes.
- Each evaporation layer must be a **semantically complete UI block** (sidebar / panel / toolbar). Slicing layers by pixel region exposes structurally broken partial states during the stagger.
- Keep the button at the top zIndex throughout its move. Any evaporating layer drifting in front of the button is a visible mistake.
- The trigger action must have "finishing" meaning (Publish/Ship/Done). Using Save or an ordinary confirm to trigger a full-UI evaporation is more ceremony than the meaning supports.
- In production use the brand highlight color for the button (the original was Framer blue); the demo uses an indigo accent placeholder. The contrast of button and halo on black is the lead's aura; if the color is weak, the promotion fails.

## Reference implementation
upstream: repos/video-shotcraft/demos/outro/ui-strip-away-outro/
(UiStripAwayOutro.tsx)
Original source: framer-ai 33-36.5s
