---
id: effects/slam-entrance-moves
name: Slam entrance moves
summary: Three high-energy slam-in styles. kanada-perspective-snap is a Kanada-style perspective snap stop, score-slam is a score slam drop, and impact-burst-kit is a landing impact kit that reaches the neighboring cards.
use: Heavy-hitting entrances for a hero card or KPI card; impact-feedback handles the feedback after landing, while this card covers entrances that are the impact themselves.
duration: "action 6-22f per style + impact aftermath ~16f + hold ≥45f (demo: A 120f / B 135f / C 140f)"
energy: 5
tags: [ui-entrance, slam, impact, kpi, screen-shake]
---

> Energy: High

## Intent
The top of the library's entrance vocabulary in force has always been deck-deal-flyin's "card deal": fast but not heavy.
This card adds the "slam" tier in three flavors. A is direction: the card whips in past the lens with exaggerated, fisheye-level
perspective and "snaps" flat, with the flair of the anime Kanada style. B is weight: a KPI card slams down from
2.6 times its size in front of the lens, with the ring + dust + screen shake trio detonating on the same frame, the heft of a sports
score popup. C is transmission: on top of B's trio, the shockwave front sweeps past the left and right neighbor cards and visibly pushes
them away and lets them spring back, "this hit shook the neighbors", which shows the force in one move.
Choose by narrative need: to tell the viewer "it is here" use A, "it is heavy" use B, "it shook the whole
room" use C.

## Choosing among the three styles
| Style | How | Use |
|----|------|------|
| A kanada-perspective-snap | perspective 260 to 1800px + rotate3d 62° to 0 + scale 1.8 to 1 whip in over 18f (pose settles later than position), last 5f overshoot +6° and spring flat + speed lines, long diagonal shadow straightens | A single card's stylish debut; anime/light tone |
| B score-slam | Card slams down from in front of the lens at scale 2.6/rotate 5° over six frames ease-in(quad); on the landing frame impact ring + shard sparks + screen shake + white flash on the same frame; the score digits land a second time 3/6f later | Heavyweight KPI/score number entrances |
| C impact-burst-kit | Main card slams from in front of the lens into an empty slot on the page + B's trio + the shockwave front reaches each neighbor card at a frame computed precisely from radius and distance; neighbor cards pushed out 34px + rotate ±3.5° with damped spring-back | "The whole room shakes" when the page already has neighbors |

## Parameter table
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| A whip-in | 18f: translateX −1350 to 0 on EASE.snappy (hard stop), perspective/twist/scale on a late-settling curve bezier(.62,0,.3,1) over 16f, so the card "twists" into place and only flattens in the last few frames; horizontal SpeedBlur by x velocity (0.2×velocity, ≤26px) + 7 speed lines behind it | Faster than 12f and the fisheye distortion does not read; slower than 24f and it loses force; with pose and position on the same curve settling together, it is already flat a few frames before arriving and the fisheye feel survives only in the first frame |
| A landing | rotateY overshoots to +6° at 15-20f, from 20f spring(damping 16) back to 0 + 8px screen shake for 2f + 48 speed lines retreating outward over 9f + diagonal long shadow straightens; text inside the card settles 3f later (title's −10° skew straightens) | The "snap" is in the overshoot-and-rebound, not at the end of the translation; speed lines over 10f read as an effects sticker |
| B slam drop | 0-9f hovering in front of the lens (2.75 to 2.6, 10px defocus, semi-transparent so the background shows) then 9-15f ease-in(quad) slams to 0.965 then spring(damping 14) back to 1 | Ease-out landing is "setting it down"; only ease-in is "slamming" |
| B trio | impact ring diameter 120 to 1500px/16f (white core 9 to 1.5px + gold soft glow) + 14 polygonal glass/gold-foil shards flying 280-580px (+16 sparks) + screen shake 18px exponential decay over 5f (biased vertical) + 2f white flash | The original spec (720px/10px dust/8px shake) was imperceptible at every level, so the actual render was scaled ×1.5-2; solid black thick rings/black square dust read as "stickers" |
| B decoupling crux | The ring/dust "spread" uses out-cubic, the "fade" uses linear frame time | Using out-cubic for both makes the front part run too fast, and it fades out just as it spreads |
| C reach frame | Solved back from when the front reaches each neighbor's center distance (ring radius 100 to 1100/16f, 514px distance ≈ 3f after landing); envelope cos(t/2)·e^(−t/8), hard-clamped to 0 at 40f; horizontal trail by velocity at the push instant | Neighbors moving on the same frame as the main card reads as the whole layout shaking; only 3f late reads as "caught by the wave" |
| C hover wind-up | 0-16f main card hovers above the empty slot: lifted 20px, scale 1.55 to 1.6 (smooth), the contact shadow in the slot firms up with height, then 16-22f ease-in(cubic) slams into the slot | A dead-still hover reads as "stuck"; a wind-up larger than 30px becomes a different action |
| Depth of field | When B/C are close to the lens (large scale), defocus by height (B ≤10px, C ≤7px), sharp on landing | A sharp element close to the lens fails to read as "slamming down from in front of the lens" |
| Ending | True stillness ≥45f after all aftermath returns to zero | Give a heavy hit twice the usual hold (same as the beat-cut A ruling) |

## Known pitfalls
- The demo was tuned with video-shotcraft promo content (A launch-film premiere card / B "Shotcraft vs Keyframes" final score / C finished-film spec page Launch film card). Parameters are a tuning starting point, not a production-final value;
  on first real use, re-verify against real assets
- On a light scene (C) the impact ring needs a white pressure disc underneath and the ring itself in a saturated accent color; on dark scenes (A/B) use a white core + colored glow;
  a white ring on a light background or a black ring on a dark background is nearly invisible
- All three styles include screen shake, and the screen-shake family (impact-feedback) allows only one shake source
  per shot; among the three styles, pick only one per shot as well
- Strong dependence on sound: A's "snap" and the sonic boom of B/C must be pinned to the same frame (sound-design §4.5);
  in a silent version, the B/C trio reads as "the card is twitching"
- In style C the neighbor cards must sit stable on screen for ≥15f before being hit;
  if a neighbor is pushed away while it is still entering, the chain of cause and effect does not read
- At most 2 slam-ins per film; three or more, and every one landing loud means none of them do (P4)

## Reference implementation
upstream: repos/video-shotcraft/demos/effects/slam-entrance-moves/
(ImpactBurstKit.tsx / KanadaPerspectiveSnap.tsx / ScoreSlam.tsx)
