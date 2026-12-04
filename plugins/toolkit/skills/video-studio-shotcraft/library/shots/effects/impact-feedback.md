---
id: effects/impact-feedback
name: Impact feedback
summary: 'Two hit-feedback moves: hit-counter combo counting (hit stop, damage numbers, combo counter pop) and anime-impact frames (negative image, speed lines, chromatic split).'
use: The "moment of impact" when an element lands or collides; adds game-level feel to slam-ins and hard stops; pick the move by intensity tier.
duration: "n/a (element-level technique riding on a landing action; see the parameter table for frames used by each move)"
energy: 5
tags: [effects, impact, hit-stop, combo, anime-impact, juice]
---
> Energy: high (instant impact)

## Intent
If an element slams into place without a moment of "it hit", the landing reads as a PPT fly-in. Game juice (Vlambeer screenshake theory) and anime impact frames give the same answer: the few frames of the hit bite down on time, and only then does the impulse reach the viewer. The two moves form an intensity ladder. B uses local hit stop with damage numbers and combo counter pops, cutting a feature list into a combo, with the strongest narrative feel. C is the heaviest punch: on a hard stop, 3 frames flip to a negative image and burst speed lines, the highest emphasis tier and the most stylized.

## Choosing between the two moves
| Move | How | When to use |
|----|------|------|
| B hit-counter combo counting | Three cards slam in one after another; each hit = 2f hit stop + floating damage number + ×N counter pop that escalates each time; the demo writes the "damage" as the production time video-shotcraft saves per feature, which floats away and lands in the card footer | Feature rapid-fire sections; "lots of features" told as a combo; heavy game language |
| C anime-impact frame | On a crash-zoom hard stop, 3f of full-frame negative inversion + radial speed lines + red/cyan chromatic split, all removed on the 4th f | The single climactic punch of the film; maximum emphasis tier |

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| B rhythm | Three cards 28f apart (animation time 30/58/86), ease-in(quad) slam over the 10f before the hit; each hit freezes everything globally for 2f (the background diagonal-stripe scroll freezes too) | Even spacing is what gives the "combo" beat |
| B damage number | Placed on the lower middle of the card face, scale 1.45 to 1 + floats up 150px past the card edge, fades over 12f after 4f; font size per hit 88/104/124px, yellow italic + hard drop shadow | Fade >16f drags and covers the next hit; starting above the card top collides with the corner counter |
| B counter | Pulse peaks 1.3/1.45/1.6, rotate −2/−4/−6°, font size 140/166/196px, falls back with `exp(−t/2.4)`; a three-cell heat bar lights one cell at a time | Escalating each time is the make-or-break point; three equal hits do not read as "hitting harder and harder" |
| C crash push and stop | First a 6f anticipation pull back to 0.985, then crash-zoom 6f ease-in(cubic) push to 2.25x (card height 454×2.25 ≈ 95% of frame height, so the outline is not cut in half by the frame), card center converges to frame center; flight frames use time-sampled motion blur + a sharp center copy | Crash push parameters follow the crash-zoom-punch card |
| C impact frame | 3f from the hard stop: `invert(1) grayscale(1) contrast(1.45)` + 34 thick wedges + 22 thin needle speed lines (new shapes each frame, inner ends eaten by a radial fade to leave a focal point) + red/cyan negative copies screen-blended with ±8px offset; all removed on the 4th f, and the page outside the card darkens for one beat | 3f is the sweet spot; from 4f viewers start to "see" the negative and the trick is exposed |
| C recovery shake | From the 4th f, 6px exponential decay (τ≈2.2f), gone in ~12f | Amplitude must clear the visible threshold (perceptibility ruling) |

## Known pitfalls
- The demo was tuned on grayscale/placeholder footage. The parameters are a tuning starting point, not production-final, and must be re-verified against real footage on first real use.
- B hit stop **must be global**: the background scroll must freeze too, otherwise it does not read as "time bitten down", only as that card dropping frames. Driving all layers from a single remapped frame df is the make-or-break point in the demo. Only effects that "must still happen during the freeze", such as the white flash, are driven by the real frame f.
- Frame remapping shares its technical root with speed-ramp-freeze. Do not stack both cards on the same shot; the two remaps fight each other and the rhythm reads as a glitch.
- C negative frames steal the scene in a paper-and-ink aesthetic film. Limit to one at the climax, and it must land on the same frame as the impact sound effect (foley goes through sound-design). A silent negative frame reads as a broken flash.
- B uses heavy game language (damage numbers / combo are obvious game references). Use with care when the product tone is serious.
- After several B hit stops, real frames run ahead of animation time by the accumulated frozen frames. When budgeting shots, convert with `real hit frame = animation hit frame + frames already frozen` (demo HITS_REAL).

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/impact-feedback/
(AnimeImpact.tsx / HitCounter.tsx)
