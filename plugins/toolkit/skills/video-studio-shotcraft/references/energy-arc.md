# Energy arc for the whole video

Adapted from video-shotcraft `references/sequences/promo-energy-arc.md` and the rhythm rules in
`aesthetic-rules.md` (Apache-2.0). Upstream measured this shape on one template film (1085 frames) and two
independent remakes (900 frames each); all three settled on the same skeleton. It is the default, not a law:
leave it on purpose and say why in the report.

## Energy scale

`shot.energy` and each card's `energy` use the same 1 to 5 scale.

| Energy | Reads as | Categories with the most cards at this level |
|---|---|---|
| 1 | Still: a breath, a held title, a quiet reveal | `typography`, `opening`, `ui-entrance` |
| 2 | Low: calm reveal, reading time | `typography`, `effects`, `interaction`, `opening` |
| 3 | Medium: steady demo, the hero's slow full arc | `ui-entrance`, `transition`, `interaction`, `camera` |
| 4 | Medium-high: live data, a busy but readable scene | `ui-entrance`, `typography`, `effects`, `transition`, `data` |
| 5 | Peak: dealing, slams, crash zooms, the finale | `typography`, `effects`, `rhythm`, `camera` |

The table names no card on purpose: a card named here became the default at its level. Filter
`library/index.json` by energy for the full list each time.

A card's energy is the card at full strength. A scene may run it a notch lower (fewer elements, a softer
landing) and record that lower number in `shot.energy`.

## The four segments

| Segment | Share of running time | Energy | Job |
|---|---|---|---|
| 1 Open | 8-12% (open plus hero can reach 20%) | 1-2 | One wordmark or one idea lands, holds at least 1 s, hands over to the subject |
| 2 Hero | 12-15% | 3 (highest polish, slowest pace) | One protagonist, one complete action arc of 3 s or more; mark it `hero: true` |
| 3 Climb | 55-65% | alternate 4-5 with 2-3; the peak may be its last scene | One distinct feature or point per scene, one technique stars once; breathing title cards between |
| 4 Close | 13-16% | the peak, or one or two levels below it | Representatives of what was shown gather around the wordmark or the final line; sign-off holds at least 1 s |

The peak sits in the last 40% of the runtime. The close may sit one or two levels below it when it is a
logo or call-to-action card, and stays at the peak only when the close is the payoff itself. brief.md
`Beat buys` puts the strongest beat at 60-75% of the runtime with a quieter close, and this is the same shape.

Breathing title cards: one after every one or two climb scenes, about 1.8 s each (50 to 55 frames at 30 fps),
two to four per video. Use one as a lead-in before the most important point. The template film used four
in ten scenes; the remakes used two each, so scale them with the number of climb scenes. A breathing card
that repeats the closing line is cut.

Put the densest scene (a document, a report, a table) just before the close: the template and both
remakes placed it second or third from last.

## Filling the arc

1. List what the video must show (features in project mode, points from `research.json` angles in topic
   mode). That count is the number of climb scenes N.
2. Give segments 1, 2, 4 and the title cards their share of the running time first; split the rest over
   the N climb scenes. Inside every scene, reserve the hold first (1 s after a key line lands, 0.5 s after
   a batch entrance ends) and fit the motion into what is left.
3. Alternate the climb: a high scene (dealing, stacking, a camera move) next to a steady one (an
   interaction, reading a field). Back-to-back high scenes read as noise.
4. Pick cards per slot from `library/index.json` by energy and category, then read the chosen card in full.
5. Pick the cut between each pair of scenes last; transition cards take their frames from the two scenes
   they join.

## Short videos and other structures

A 15 s video or a one-point topic merges segments (open plus hero, one climb scene, close) but keeps both
ends: the hold after the open and the peak in the last 40%.

When brief.md `Structure` opens with a hook (a question, a cold open, a contrast), the first scene may
sit at energy 3 or 4. Drop to 1 or 2 right after it so the climb still has room, and keep the peak in the
last 40%. `storyboard_lint.py` reports a flat curve, a plateau of three equal scenes and a peak before the
last 40% as notes, never as failures: a held shot or a typographic essay keeps its level on purpose.

## Taste dials from brief.md

| Dial (1-10) | Low (1-3) | High (8-10) |
|---|---|---|
| motion_intensity | Peak at 4, climb alternates 3 and 2, more static cameras: lint with `--max-static 0.75` | Peak at 5, climb alternates 4 and 3, lint with `--max-static 0.4` |
| visual_variance | Two or three card categories carry the video on one layout system | More card categories and shot sizes across the video, still inside one look: one type treatment, one transition material, one layout grid |
| information_density | Fewer words on screen, longer holds, more picture scenes | More data and typography cards, still at most two text-only scenes in a row |

Middle values (4-7) use the defaults above.
