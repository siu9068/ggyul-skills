---
id: typography/glitch-cycle
name: "Glitch Cycle"
summary: "One line of fixed-width slots cycles through 4 status phrases; each phrase is fully scrambled at head and tail by the probability keyframes [1,0,0,0.1,0,0,1] with occasional single-character jitter in the middle, RGB split and whole-line offset stack on each switch, and the last phrase's probability goes to 0 so the ending is clean."
use: "Status readouts for loading, build or deploy processes; the \"system talking about itself\" in a technical opener; a base segment that advances time in a machine voice."
duration: "about 5.6s (168f@30fps; demo 38f per phrase, the last phrase extends to the end as the closing hold)"
energy: 4
tags: [glitch, scramble, status, monospace, rgb-split, cycle]
---

> Energy: a continuous high-frequency noise pulse, with the switch points as peaks.

## Intent
The dumbest way to show status is four lines fading in one by one. The cycle squeezes them into **a single slot**:
each phrase "melts down" and "solidifies" with scramble at its head and tail, and the middle is nearly clean with only an occasional twitch. What viewers read
is "the system advancing step by step", not four separate pieces of copy. Scramble density is this card's grammar:
dense = switching, light = inside this state. The progress bar at the bottom strings the four beats into one timeline,
and the last phrase takes the probability to 0 so landing means the end.

## Motion essentials
- Pre-build `MAXCH` spans for the longest phrase (`min-width:0.66em` fixed slot width),
  shorter phrases are padded with spaces symmetrically on both sides (line centered). **Characters are never added or removed, only their content changes**, so the line never reflows
- Time split evenly: `slot = floor(frame / SLOT)`, progress within a phrase `p = (frame - slot·SLOT)/SLOT` (demo SLOT=38f;
  the last phrase runs `KF_LAST` on the same 38f, then stays clean until the end, leaving ~28f to close)
- Glitch probability keyframes `KF=[1,0,0,0.1,0,0,1]` interpolated linearly by p: **1.0 fully scrambled at the start,
  0 in the middle, bouncing back to 0.1 around p=0.5 (occasional character twitch), and back to 1.0 at the end to melt into the next phrase**
- The last phrase uses its own `KF_LAST=[1,0,0,0.1,0,0,0]`; the probability returns to zero at the end, so the frame is clean at t=1
- Per-character check: only when `rand(i·31 + bucket·17 + slot·97) < g` is it replaced by a character from the pool,
  and hit characters randomly get an accent color or a dark color (demo aurora: pink / dark purple); `bucket = floor(frame/2)`,
  so it rerolls every 2 frames
- Whole-line jitter and RGB split strength are all multiplied by g (values in 480 design coordinates; demo native 1920, phrase 104px): `jx = ±g·10`px
  (demo ±g·36), `jy = ±g·4`px (demo ±g·10), `text-shadow` offset left and right by `g·3`px each (demo pink / ice blue g·10 each,
  only on when g>0.04). **One noise density variable drives character swap, displacement and color split together**, so the three never clash; when g>0.25 the same g
  also drives a horizontal tear band (line cut into three, middle section shifted sideways, band height rerolled every 2 frames), and when g>0.45 three pixel-block afterimages stack on top
- Demo layout: a status line above (pulse dot + RENDERING · project name · render number), thin brackets at the slot's four corners, a 1100px progress track below
  filling linearly (laid underneath independent of the four beats, three four-beat ticks + a glowing head) + `STEP n/4` / percentage (tabular-nums);
  when the last phrase cleans up it gets one soft bloom (only the lead gets it, once), after the progress fills the status changes to RENDERED and the dot goes solid, then an accent-color signature line rises (video-shotcraft logo + brand name)

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Phrase list | 4 phrases, longest 17 characters (demo `LOCKING BEAT GRID`) | 42f per phrase is the minimum for "you can read one state"; with 5+ phrases each gets under 34f and viewers only see a flash |
| Probability keyframes | `[1,0,0,0.1,0,0,1]` (6 segments) | The 0.1 in the middle is proof of "alive"; delete it and the middle of each phrase is dead; raise the 0 segments to 0.3+ and the whole clip smears into malfunction |
| Reroll rate | every 2 frames (`floor(frame/2)`) | Changing every frame smears into a gray band; at 4+ frames the scramble is legible as "another word" and does not read as noise |
| Jitter amplitude | `x ±g·10` / `y ±g·4`px (480 coordinates; about ×3.6 at native 1920) | x larger than y is the key to horizontal tearing (proportional jitter reads as an earthquake); beyond ~2 character widths the whole line jumps out of its slots |
| RGB split | red left, cyan right, `g·3`px each, threshold g>0.04 | This is the identity of "electronic glitch"; with no threshold the 0.1 probability in the middle leaves the text permanently fuzzy |
| Slot font | SF Mono 26px (480 coordinates; demo native 104px), slot `0.64-0.66em` | Monospace + fixed slot width is mandatory; 3px letter-spacing gives the scramble some breathing room, packed tight it reads as a block of garbage |
| Progress bar | 150×2px (demo native 1100×4px), accent-color gradient fill, linear + four-beat ticks | The only linear element, giving the four beats of noise a stable reference; without it the cycle does not read as "advancing" |

## Known pitfalls
- The demo was tuned on grayscale or placeholder material. Parameters are a tuning starting point, not a production final;
  validate against real material on first real use
- **When swapping in project copy keep the four phrases close in character count (demo 12-17 characters)**: slots are built once for the longest
  phrase, and short phrases are padded with spaces. If one phrase has 4 characters and another 30,
  the short one sits alone on the left in 30 slots, the line width is held open by the longest phrase the whole time, and the rhythm reads as drifting
- The probability keyframes are 6 equal segments mapped to progress within a phrase: change the phrase count and each phrase's duration changes,
  but the keyframe shape does not. So the more phrases, the shorter the absolute duration of the two "fully scrambled" segments
  and the weaker the switch; beyond 5 phrases widen the 1.0 segments at head and tail
- The last phrase must use `KF_LAST` (ends at 0): with the normal KF, t=1 stops on full scramble
  and reads as unfinished rendering when cutting to the next shot
- Dark ground only: a dark ground + cool or vivid noise is the foundation of the whole palette (demo uses aurora deep purple-black + pink / ice blue split); on a light ground the RGB split
  is nearly invisible. It also depends heavily on sound: the four switch points are naturally four rhythm points, and in production they must be scored with
  electronic glitch or switch sounds;
  for scoring discipline see sound-design.md (same sound for the same kind of element, alternate two samples on rapid repeats to avoid a machine-gun feel)

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/glitch-cycle/
(GlitchCycle.tsx)
