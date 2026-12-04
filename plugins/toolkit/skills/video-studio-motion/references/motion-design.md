# Motion design for video-studio scenes

Ported from kstost/script-to-motion (MIT, Copyright (c) 2026 sandboxwork), adapted to HyperFrames.

Read this before writing the stage 5 storyboard and again before building stage 9 scenes. It decides what each beat shows and how it moves. HyperFrames' `runtimes.md`, `motion.md` and `motion-doctrine` decide how it is built; where they disagree with this file, they win, and each conflict is noted in one line where it comes up.

## Contents

1. Terms and where things live
2. Find the concept
3. Art direction
4. Storyboard: a shot list, one beat at a time
5. What goes on screen
6. Motion language
7. Transitions and continuity
8. Composition
9. Shot variety and the camera
10. Film grammar
11. Creative craft
12. What the strongest finished videos share
13. Calm defaults and the owner's quality floor
14. Visual devices
15. Determinism and code habits
16. Anti-patterns
17. Design critiques to check before handing over
18. Working with feedback
19. Looking at the render
20. Pre-delivery checklist

## 1. Terms and where things live

| Source term | Here |
|---|---|
| cue (one narration sentence, the unit of sync) | a narration beat: one row of `narration/<lang>/beats.json`, its wav and measured `duration` in `narration/<lang>/timing.json` |
| scene | a `storyboard.json` scene, built as one HyperFrames sub-composition with its own registered GSAP timeline |
| `cue(id).when('word')` | the word's start from `hf transcribe` on that beat's wav, shifted into scene time (see 6) |
| `tl.to(..., 'c05-=0.35')` | `tl.to(..., 4.65)`: a tween at absolute seconds on the scene timeline |
| `onFrame(t)`, canvas drawn from `t` | `renderAt(t)` called from an `hf-seek` listener with `e.detail.time` |
| `storyboard.md` | `storyboard.json` (schema in video-studio `handoff.md`) plus the shot-list table shown to the user at stage 5 |
| `gapAfter`, `tail` | air inside the scene `duration`; the final hold of the last scene |
| `render.py --screenshot` sheets | `hf snapshot` PNGs tiled into a contact sheet; `hf keyframes --shot` for one element's path |
| `check.mjs`, `smoke.mjs`, `errscan.mjs` | `hf check --json` |
| `snapshot.mjs` layout warnings | `hf check` layout checks (`data-layout-allow-overlap` and `-overflow` mark intended cases) |
| FXKit, TypeFX, RecKit, look.css, `ART` modules | no equivalent library; build the effect in the scene file from `type-and-fx.md` (TypeFX, FXKit) or `shader-and-3d.md` (shader FX, 3D, art modules), or find the technique in `<motion>/library` |
| cokacmotion technique library | `<motion>/library` (aimotion, the same 166 demos): `node <motion>/library/scripts/aimotion.mjs search <words>` |
| Fish Audio narration | video-studio-narrate (its own voice and timing) |

`<motion>` is the video-studio-motion skill directory.

## 2. Find the concept

The difference between text flying around and a video people remember is decided before any code: a concept, a consistent visual system, and one clear idea per beat. Read the whole script first and answer in one line each:

- Message: what the viewer should remember, in one sentence.
- Audience and tone: who is watching and how it should feel (trustworthy, playful, urgent, lyrical).
- Key words: the 3-6 words or numbers that carry the message. They become the biggest things on screen.
- Structure: hook, problem, idea, proof, close; or a list, a timeline, a comparison.
- Visual idea: one organising metaphor or system that runs through the piece. Examples:
  - a single line that travels through every scene and becomes a chart, a road, an underline;
  - a grid of cells that fills, reorganises and highlights as the story moves;
  - a document that is typed, redacted, annotated;
  - concentric circles or orbits for ecosystems, stacked blocks for layers of technology;
  - a camera flying over one giant canvas where each scene is a region of it.

A visual idea is what makes the piece feel designed instead of assembled. Pick one and let it recur.

## 3. Art direction

Choose once, write it at the top of the stage 5 storyboard table, put it in the scenes as CSS tokens, and do not drift. Brand colours, fonts and logo from the brief come first; the tables below are starting points when the brief leaves a choice open.

Tone to starting points (adapt, do not copy):

| Tone | Background and palette | Type | Shapes | Motion |
|---|---|---|---|---|
| Tech, product launch | near-black, one electric accent (#3D7BFF, #7CFFB2, #FF5A36) | 800-900 display, tight tracking | grids, thin lines, glows | snappy `expo.out`, precise |
| Corporate, trust | off-white or deep navy, one accent plus neutrals | 600-700, generous spacing | rules, hairlines, data drawn as objects | calm `power2` or `power3`, no bounce |
| Education, friendly | warm light (#F6F1E7), 2-3 soft saturated colours | 700-800, rounded feel | circles, pills, icons | `back.out(1.4)` pops, playful stagger |
| Emotional, brand story | dark or photographic-feeling gradients, muted | light 200-300 huge plus 600 small | few, large, slow | long `sine.inOut`, slow push-ins |
| Urgent, news, warning | black and white plus red or yellow | 900 condensed-feeling, all caps Latin | bars, tickers, stamps | hard cuts, fast in, shakes |

Shakes come from a closed-form function of time or seeded noise, never `Math.random`. HyperFrames caps hard cuts at about a third of the seams between beats (`motion.md`), urgent tone included.

Palette: `--bg`, `--surface`, `--fg`, `--muted`, `--accent`, and at most one `--accent-2`. The accent marks what matters right now; if everything is accented nothing is. Keep text contrast at 4.5:1 or more.

Fonts: one workhorse family plus one or two character fonts matched to the tone. Every family that is not bundled with HyperFrames needs `@font-face` to a file in `assets/fonts/` (contract rule 9). Never a system font. The source allowed only SIL OFL 1.1 fonts; here the brief's brand fonts decide, so check that a font you add yourself may be embedded. Starting points from the source, for Korean pieces:

| Tone | Headline or accent font | Body |
|---|---|---|
| Tech, product launch, developer | Pretendard 800-900, D2Coding for code and ids only | Pretendard |
| Corporate, trust | Pretendard only | Pretendard |
| News, urgent, promo, sports | Black Han Sans for slams and flashes | Pretendard |
| Education, friendly, kids | Jua for titles and labels; a handwriting font for notes | Pretendard |
| Emotional, editorial, story, quotes | Gowun Batang for titles, quotes, and body where a quiet reading voice fits | Pretendard or Gowun Batang |

Handwriting font only for handwritten things (the source's owner used East Sea Dokdo; draw symbols it lacks as SVG). Mono font only for code; never set Hangul in D2Coding display. Numbers in the workhorse font with tabular digits (D2Coding's slashed zero made prices read like code).

Type sizes for a 1920x1080 stage, from the source:

| Role | Size | Weight | Tracking | Line height |
|---|---|---|---|---|
| Hero word or number | 180-320 px | 800-900 | -0.04em | 1.0 |
| Headline | 96-140 px | 700-850 | -0.03em | 1.1 |
| Subhead | 52-72 px | 500-650 | -0.02em | 1.25 |
| Body, list item | 40-48 px | 450-550 | -0.01em | 1.4 |
| Label, caption | 26-32 px | 500-600 | 0 (or +0.08em caps) | 1.3 |

The source owner's later review rounds tightened this: heroes 120-220 px and weights at most 800, readable at phone size. HyperFrames' `motion.md` sets titles at 4-9% of frame height (43-97 px at 1080) in one or two lines, quiet lines at 2.5-4%, against hero words that fill 60-90% of the width, with one highlighted word in the accent colour that carries meaning; where the source's headline sizes exceed that, follow `motion.md` unless the beat is a deliberate hero.

Nothing under 26 px: it will not survive video compression or a phone screen. Other ratios keep the same pixel sizes for body text, since the stage is 1080 px on its short side in every preset. In 1:1 and 4:5 scale headlines to about 80-90% of the 16:9 size; in 21:9 keep 16:9 sizes with shorter lines. In 9:16, HyperFrames' `types/vertical.md` wins over the source's 70-85% scaling: titles about 1.35 times the landscape size, nothing meant to be read under 28 px, and a fixed word limit per line (cut words, never shrink).

Korean specifics:
- `word-break: keep-all` so lines break between words.
- `text-wrap: balance` on headings so two-line titles split evenly.
- Never leave a single short word alone on the last line; adjust `max-width` or insert a `<br>` at a meaningful break.
- Mixed Hangul and Latin: Latin in Pretendard looks slightly smaller, so bump English-only display words about 5%.

Shape language: pick one family (sharp rectangles, pills, circles, hairlines, blobs) and use it everywhere: highlights, marks, masks, dividers, transitions. Shapes are marks and objects, never boxes that hold text (see 5).

Motion personality: one easing family and one speed for the whole piece (see 6).

## 4. Storyboard: a shot list, one beat at a time

A narration beat is the unit of sync. Every beat gets at least one meaningful visual change timed to it: a new element, an emphasis, a transformation, a camera move. A beat longer than 5 s gets 2-3 sub-beats, each timed to a word from `hf transcribe`.

Group beats into scenes: usually 1-3 beats per scene, one idea per scene. A 60-second script is typically 12-18 beats and 6-10 scenes.

`storyboard.json` keeps the schema in `handoff.md`; summarise each scene's shot in its `intent`. The plan itself is a shot list, the way a film is planned, shown to the user beside the stage 5 table:

```markdown
- Message: ...
- Visual idea: ...
- Structure: chapters and their worlds (10); where the cuts and the signature transition fall
- Colour script: the colour of each chapter along the story's arc
- Palette: bg #..., fg #..., accent #...; Type: ...; Shapes: ...; Motion: ...; Screen direction: progress runs right

| beat | narration (short) | shot size, angle | camera (and why) | blocking, light | in / out | colour |
|---|---|---|---|---|---|---|
| b04 | 회의 시간의 절반은 결론 없이 끝납니다 | close-up, eye level | push in: this is the point | the clock right third, key light on it | J-cut (line first); match cut dot to clock | warm to hot |
```

Every camera move names its reason. A row that cannot say why the camera moves keeps the camera still. Keep it short: it is the plan you implement and the thing the user skims.

Also decide here, per beat: the one primary effect that says what the line says (11), what each hero line's type does (11), whether a beat needs real 3D (the `blender` engine) or shader FX (most pieces need neither), and the sustained-motion route that owns the time between entry and exit (`motion-doctrine` Part 2). For each beat's primary effect, hero type, signature transition and impact beats, find the technique in `<motion>/library`: decide the content first, search for the technique, read the demo's NOTES.md and the `main.js` lines it points to until you understand the principle, then rebuild it for this video's subject. Take the technique, never the demo's scene, subject, colours or 9:16 frame; someone who knows the demo must not recognise it. Record it on the scene as `"technique": {"demo": "<id>", "how": "<one sentence>"}` (video-studio `handoff.md`).

## 5. What goes on screen

The narration already says the sentence; the screen adds to it.

Never a slide, never a document. This is absolute in every scene, ratio, tone and length:
- no title bar with content under it;
- no rounded cards or panels holding text, alone or in rows, 2x2 or 3-column grids;
- no icon plus heading plus description cards, KPI or stat tiles, callout boxes, text boxes, or any bordered or filled container whose job is to hold text;
- no bullet or numbered lists set as text, tables, box-and-arrow flowcharts, org charts, timelines made of boxes, agenda or table-of-contents frames;
- no scenes that behave like slides: a layout appears, its boxes fade or slide in one by one, then the next layout replaces it.

The content itself is the picture, on the open stage:

| Instead of | Show |
|---|---|
| a heading in a bar, text in a box | the key word or number set large, directly on the stage; hierarchy from scale, weight, colour, space and depth, never a border or a fill |
| a bullet list | items that arrive as they are spoken, as objects or acting type; earlier ones change state |
| two cards side by side | the two things themselves in space: sizes compared, a scale tipping, one turning into the other |
| boxes and arrows | one object travelling a path and changing state at each step |
| stat tiles, a table | the numbers as hero type or as material (stacks, fills, pours) with a one-line takeaway |
| slide after slide | one continuous world: camera moves, match cuts, the recurring visual idea |

The only boxes allowed are objects in the story: a browser window showing the recording, a phone, a monitor, a sheet of paper, a memo, a sign, a ticket. Each is drawn as a thing with material, light and shadow, sitting in the world, never as a container for laying out text. Test every frame: take the motion away; if the frame would pass as a slide or a document page, redesign the scene. Check this at stage 5 and again at stage 10.

- Key phrase, not transcript: 2-8 words from the beat, or the one number. Full sentences only for a quote or a thesis that deserves reading.
- Numbers become heroes: `1,280,000` huge with a count-up, the label small underneath. The final value must be a claim in `claims.json`.
- Lists become sequences, never a bullet list: each item is an object or acting word that enters as it is spoken, and earlier ones change state (dim, move aside, become part of the picture). A list can also be a montage (10).
- Comparisons become space: split screen, before and after, two columns of objects, a scale tipping.
- Processes become flows: nodes and connectors drawn in order, a dot travelling the path.
- Abstract ideas become metaphors: growth as rising bars or stairs; connection as lines between nodes; complexity as tangled lines straightening; speed as streaks and a motion-blur stretch (scaleX plus blur).
- Questions get a pause: let the question sit alone on screen before the answer appears. Give that scene extra air after the beat.
- Data beats carry an on-screen takeaway, not only the numbers.
- Captions are not the design. With narration on, captions come from `timing.json` text on their own captions track (`captions-overlay`); do not build subtitle bars into scenes, and keep key text out of the caption zone. The source owner's default was captions on, one line, bold.

Originality: every visual is drawn here from type, shape, colour, SVG, canvas and your own 3D. No stock photos, icon sets, clip art, downloaded models or textures, a look borrowed from another video, or characters and logos the user did not provide. HyperFrames adds one rule that wins over the source's absolute version: real things are shown from their source (the product's screens, the brand's logo, a real place's imagery), and only what has no source is drawn.

## 6. Motion language

Easing, by role (GSAP names):
- entrances: `expo.out`, `power4.out` (confident), `back.out(1.4)` (playful). HyperFrames calls these long-tailed arrivals: landing takes longer than leaving, and entrances that are too snappy read as glitches.
- exits: `power2.in`, `expo.in`, `power3.in`, faster than entrances, one smooth motion, never slide, stop, then leave.
- moves between states: `power3.inOut`, `expo.inOut`; camera moves and colour floods `power2.inOut`.
- ambient and camera drift: `sine.inOut`, or `none` for constant speed. Linear only for rotation, progress and constant speed that is the point; never on anything that starts and stops.
- Conflict: the source allowed `bounce` for childlike tones and `elastic` on physical objects; `motion-doctrine` forbids `bounce.out` and `elastic.out`. Use `back.out(1.4-1.7)` for overshoot, or a closed-form spring of `t` (damping 1.0 never bounces, 0.7-0.85 reads premium, 0.4-0.6 playful, under 0.3 a cartoon). Position and size may bounce; opacity and colour never do.
- The same `power2.out` at 0.5 s on everything is the flat default that makes a film feel generated. Similar elements share one ease and duration; never a unique pair per element.

Durations:

| Kind | Source | HyperFrames |
|---|---|---|
| Micro (highlight, colour) | 0.2-0.35 s | |
| Standard entrance | 0.6-0.9 s | single entry at most about 0.8 s; a longer build-up is a multi-element stagger, not one slow element |
| Big moves, transitions | 0.9-1.4 s | a fast move 0.3-0.6 s with motion blur peaking at its fastest frame (6-12 px on text, 15-20 px full frame); measured seam transitions 0.13-0.65 s (`motion.md` table) |
| Ambient | 6-20 s | background only; see "no idle wobble" below |
| Exit | about 60% of the entrance | about 75% of the entry (`motion-doctrine`); 40-50% shorter (`motion.md`). Use 60-75%. |

Where the columns differ, HyperFrames wins. If the person says it is too fast, slow every zoom and pan to 0.7 of its speed and nothing else; slowing the whole video by about a second often fixes snappy entrances.

Stagger: characters 0.02-0.04 s (a frame apart), words 0.06-0.1 s, list items and objects 0.1-0.18 s in the source. Conflict: HyperFrames sets list items at 40-80 ms and total stagger of a group at most 500 ms (the source allowed 0.8 s); with 8 or more elements, tighten the per-item delay or stagger only the first few.

Timing to speech: a visual lands with the words that describe it, or up to 0.2 s before. Visuals that arrive after the words feel laggy, and an impact that lands after its word is worse than none. Get word times from `hf transcribe <wav> --json --model small --language ko` (`--model small.en` for English; the default model translates non-English speech into English). A word's time on the scene timeline is the beat audio's start relative to the scene's start plus the word's `start`. Copy the times the scene needs into its script as literals; a composition may not fetch at render time. Then place the tween at absolute seconds: `tl.to(el, {...}, wordT - 0.15)`. With music on, an accent may also land on a beat of the stage 6 grid, but only on an element the viewer can already read (a pulse, a highlight, a tick). A new line, card or screen arrives on a bar (every 4 beats) and stays for its reading time below; the grid decides where a change lands, the reading time decides how often. Beat-locked content changes are the main reason a music video becomes unreadable. A `<name>.motion.json` assertion such as `appearsBy` lets `hf check` enforce that a key element is on screen by its word.

Overlap inside a scene, always: the next element starts before the previous finishes. HyperFrames' number is 30-50% done; fully sequential looks robotic, all at once looks cheap. "One thing, then wait, then the next" feels like PowerPoint. Conflict: the source also overlapped scene A's exit with scene B's entrance by 0.2-0.4 s; `motion-doctrine`'s seam gate requires zero overlap at moving seams (one side visible per frame, cut mid-motion on both sides), so that overlap is replaced by a mid-motion cut (7).

The picture follows the words. While the narrator talks, what is said moves: each phrase that names something gives that thing a reason to arrive, change or be pointed at. A still frame is right when the stillness means something: a line landing, a held beat before a reveal, the end hold. A frame frozen only because nothing was planned for those words is dead air. Motion with no reason, such as a habitual slow zoom or a drift on every scene, is not the cure; it is decoration. `motion-doctrine` makes this a rule: idle breathe, float, drift and glow-pulse loops are banned as sustained motion, and every stretch between entry and exit is owned by a named route (staged reveals, camera with intent, sequenced UI life, animated sequences, cursor-led action). Pause at any second: something meaningful must be mid-flight.

Titles land and hold dead still; the motion moves to the next element, the camera or the world behind. A line the viewer must read holds about 0.5 s plus 0.3 s a word (Korean: about 4 characters a second, plus 0.5 s); a one- or two-word chapter line may hold 0.4 s; the film's last line at least 2 s. Music never shortens a hold: when the next beat comes before the reading time is up, wait for the bar after it.

Stillness before climax: schedule 0.3-0.75 s between the major action and its result; the payoff then plays at normal speed.

Hierarchy in time: one focal element moves first and most; supporting elements follow, smaller and later. Never animate everything at once with the same tween.

## 7. Transitions and continuity

Pick 2-3 inter-scene transition types that fit the concept and reuse them; random variety reads as noise. This matches `motion-doctrine` (2-3 per film, default boundary cut-the-curve in the film's current direction; hand-written shared-element morphs do not count). `motion.md` allows 3-5 kinds, each caused by something on screen, and worlds never crossfade into each other.

- Mask wipe: the incoming state revealed by `clip-path: inset(0 100% 0 0)` to `inset(0 0% 0 0)`.
- Panel wipe: an accent panel sweeps across, the scene swaps underneath while it covers the frame, the panel exits.
- Push: the outgoing moves out (`xPercent: -30`), the incoming arrives from the other side. In the vector law this is one axis, one direction, matched speed, mirrored eases (`power4.in` out, `power4.out` in), entry at least 50% through its path.
- Zoom through: scale up into an element (a dot, a letter, a window) that becomes the next background. HyperFrames' measured version: the camera tracks to the element with blur in 0.6 s, then it scales from about 8% to about 250% of the frame in 0.35 s on a strong ease-in, its fill becoming the next frame.
- Match cut or morph: an element survives the cut and transforms (circle to chart dot, word to headline, shape to shape). The most designed-feeling joint; use it wherever two moments really connect. Declare it `match-cut` in the ledger with a DOM carrier.
- Hard cut on a beat: for energetic pieces, cut exactly at the beat start. A still hard cut has no vector; leave it out of the ledger and check it on the contact sheet.

Conflict: a mask wipe or an iris shows both sides at once, which fails the seam gate's zero-overlap check. Build it inside one sub-composition (both states in the same file) so it is not a seam, or use cut-the-curve at that seam.

Mask wipe between two states inside one scene:
```js
tl.fromTo('#root .state-b', { clipPath: 'inset(0% 100% 0% 0%)' },
  { clipPath: 'inset(0% 0% 0% 0%)', duration: 0.9, ease: 'expo.inOut', immediateRender: false }, 4.65);
```

Panel wipe (`.wipe` is a full-frame div with `background: var(--accent)`; it lives in an overlay sub-composition on the root, because a scene's timeline cannot reach elements outside its file):
```js
tl.fromTo('.wipe', { scaleX: 0, transformOrigin: 'left center' },
  { scaleX: 1, duration: 0.45, ease: 'expo.in', immediateRender: false }, cut - 0.45)
  .set('.wipe', { transformOrigin: 'right center' }, cut)
  .to('.wipe', { scaleX: 0, duration: 0.55, ease: 'expo.out' }, cut);
```
Put the scene boundary (`cut`, a scene's `start`) at the moment the panel fully covers the frame, and snapshot both sides of it. The origin change happens while the panel covers the whole frame, so it cannot jolt.

Persistent elements (a logo mark in a corner, a progress line, a background grid, the travelling line of the visual idea) tie the piece together. In HyperFrames they live in one overlay sub-composition that spans the video, with its own timeline; two timelines must never animate the same property of one element.

## 8. Composition

Safe area: background shapes can bleed; text cannot. Conflict: the source kept text 96 px in from the edge in 16:9 and 64 px in square and portrait formats; HyperFrames keeps content inside the 90% action-safe box and captions and key text inside the 80% title-safe box (Studio draws the guides; never add them). In 9:16, the platform UI rules in `types/vertical.md` win over the source's 240 px top, 480 px bottom and 180 px right: nothing in the top 168 px, every word and the product inside the band from 168 to 1330 px, only texture below 1330 px, no text under the right-hand action rail.

Composition by ratio (re-lay out each ratio; never crop one into another, `formats.md`):
- 16:9: grids, left and right splits, a visual beside its text, lateral camera moves.
- 9:16: stack vertically, one idea per screen, the headline in the upper middle, the visual below or behind it; few, very large words; side-by-side layouts do not fit. Vertical motion (rise, drop, scroll) reads naturally. HyperFrames adds faster pacing: shots of 1-2 s, a new beat every 2-4 s.
- 4:5 and 1:1: feed formats, often watched muted while scrolling: centred, bold compositions that read at thumbnail size, a frame that works as a still in the first second, key words on screen and not only in the voice.
- 21:9: cinematic: wide establishing shots, lateral pans, generous negative space; keep text near the centre so it survives if the sides are cropped.
- 4:3 and 3:4: the screens slides are shown on, but never slide design: one hero word or number with one picture, calm moves, no text boxes.

- Grid: 12 columns with 120 px margins; align text blocks to shared left edges across scenes.
- Scale contrast: one very large thing with small supporting labels beats several medium things.
- Asymmetry: left-aligned blocks with a large visual on the right read more editorial than everything centred. Centre only single hero words or numbers.
- Depth: background (colour, gradient) behind mid-ground (shapes, graphics) behind content (type) behind foreground accents (a line, particles). Parallax the layers at different speeds during camera moves.
- Density: at most about 12 readable words on screen at once, and at most 3 visual groups.
- Not top-heavy: centre the composition vertically; check every chapter's first frame.

Layout safety:
- Give every text container an explicit `width` or `max-width` and place it with flex or grid inside the safe area; never rely on text happening to fit. Prefer layouts that align by construction (flex, shared variables) so nothing needs measuring.
- Estimate widths: Hangul about 0.95em a syllable, Latin about 0.55em a character, tabular digits about 0.6em. A 120 px headline fits about 15 Hangul syllables on a 1728 px line, and about 13 inside the 1536 px title-safe width at 1920. If it does not fit, lower the size, shorten the phrase, or break into two balanced lines. `window.__hyperframes.fitTextFontSize(text, { fontFamily, fontWeight, maxWidth })` returns a size that fits, and `window.__hyperframes.pretext` measures without a reflow. Squeeze factor for layouts that must fit: `k = min(1, available / natural)`.
- Absolutely positioned elements in one scene must not overlap at any moment when both are visible. Mark intended overlap with `data-layout-allow-overlap` on the smallest wrapper.
- Longer languages overflow first: check every scene of every language from its rendered mp4 (stage 10).

## 9. Shot variety and the camera

A real failure from the source's first run: every scene used the same slot (title top centre, figures centred below), the camera never moved, the background never changed, and the gags, tiny gestures like a mouth corner rising, were drawn a few pixels big. The verdict was "too monotonous". Think in shots, like a film or a comic:

- Vary the framing beat to beat: long shot (place, both characters), medium (bust), close-up (one face), extreme close-up (eyes only, the mouth corner), insert (the phone, the notice board), split panel (two options), full-bleed type. Never reuse the same layout slot more than twice in a row.
- Make the small things big. If the script is about a gesture, give that gesture the whole screen at the moment it is spoken (the source used a 2x punch-in on an extreme close-up; see 13 for the owner's later calm taste).
- Give the camera a job. A world larger than the screen (a comic strip, a floor plan, a long corridor) plus camera moves between its regions gives continuous motion and natural transitions. Keep every region's coordinates in one layout table and compute camera frames from it.
- Let colour carry the arc. Tie the background colour to the story's tension (calm, warm, hot, dark at the climax) so the whole frame changes as the story escalates, not just the text.
- Characters must be able to act. Minimum face kit: whites of the eyes and pupils (gaze reads at any size), eyebrows (most of the emotion), mouth, blush, sweat. Parametric drawing functions keep every shot size consistent.
- Comic grammar is cheap richness: narration boxes, speech and thought balloons, onomatopoeia (흠칫, 휙!, 끄덕, 삐걱) with a thick outline, focus lines, screentone. Use sound-effect lettering sparingly; it is emphasis.
- Put persistent UI where the camera is not going. When the camera travels down, the bottom of the screen is the not-yet-revealed page, so a HUD in the bottom corners stays out of the way. Hide it during punch-ins and at the final frame.

Camera on a large world, with explicit coordinates so the framing can be reasoned about before rendering. HyperFrames moves a wrapper inside the clip, never the timed media element:
```js
// LAYOUT = { W: 1920, H: 11100, panels: { p3: [100, 1260, 1720, 520], ... } }, a literal in the scene script
function frame([x, y, w, h], maxS = 1) {           // fit a rect into the free area above a bottom HUD
  const s = Math.max(1, Math.min(maxS, 1800 / w, 860 / h));
  const tx = Math.min(0, Math.max(1920 - s * 1920, 960 - s * (x + w / 2)));   // never show past the edges
  const ty = Math.min(0, Math.max(1080 - s * LAYOUT.H, 470 - s * (y + h / 2)));
  return { x: tx, y: ty, scale: s };
}
tl.set('#world', { transformOrigin: '0 0' }, 0);
tl.to('#world', { ...frame(P.p13, 2), duration: 0.5, ease: 'power4.inOut' }, W['입꼬리를'] - 0.35);  // W: word times in scene seconds
```
Because every panel and frame is plain numbers, you can say what the camera shows at each beat, then confirm it with `hf snapshot --at <t,...>`. Interpolate zoom in log space so a 1x to 4x move feels even. Recording scenes get their camera from video-studio's `camera_plan.cjs` instead (stage 8).

## 10. Film grammar

The video is planned and shot like a film, not laid out like pages. The narrator plays the director: the words decide where the eye goes, and the picture follows them.

Structure: one world per chapter, cuts between chapters.
- Inside a chapter, the scenes live in one continuous world and the camera travels between its regions. Moving from A to B says A and B belong together: a cause and its effect, a step and the next, a part and the whole.
- Between chapters, and wherever the topic, time or place changes, cut. The cut itself says "now something else". The signature transition (11) carries the chapter changes.
- A contrast or a reversal can be a hard smash cut, inside a chapter too.

The camera moves only for a reason:
- push in: this is the point, look closer;
- pull out: here is the whole, the context, the reveal;
- pan or tilt: follow something that moves, or uncover what was off screen;
- track: travel alongside a moving thing;
- focus pull: the narration names one thing, so only it is sharp.

A move with no reason in that moment's words is decoration; the camera stays still instead. Late in a scene, a slow creeping scale or push on a title is one of HyperFrames' generated-looking defaults.

Making a camera in 2D: a move is a transform on the world, and depth comes from parallax: near layers move more than far ones, so a push-in feels like going closer rather than scaling a picture. A wide feel (strong perspective, energetic) or a long-lens feel (compressed, calm) follows the scene's character. Focus can guide the eye where a box or an arrow would have.

Shot size and angle carry meaning:
- sizes: long (context), medium (relations), close-up (the point, the feeling), extreme close-up (the detail), insert (an object);
- angles: looking up makes a thing big or imposing; looking down shows the whole and makes things small; top-down reads as a map or a plan;
- framing: leave lead room on the side a thing faces or moves towards.

Continuity:
- Keep one screen direction through the whole video: progress, the future and growth run the same way every time (right, and up for more). Crossing it on purpose means going back or turning around. `motion-doctrine` calls this the current (house default left) and reserves the other vectors for meaning: upward for a conclusion or reveal, Z forward for going deeper, Z backward for arrival, scale-burst for leaving a world. Never run consecutive seams in opposing directions; a direction change needs a visible cause or a chapter boundary. Pick one direction for the film and record it in the vector ledger.
- Connect shots by what survives the cut: a match cut by shape; a cut on an action, mid-movement (HyperFrames: cut at the fastest frame of a move, with matching direction and speed on both sides); an eyeline cut, to what someone looks at.
- Start each chapter by establishing the world wide, go in to the details, come back out at the end of the chapter.

Cuts and the voice:
- Cut at a phrase boundary of the narration, never inside a word.
- The J-cut is the default joint between scenes: the next line starts and the picture follows it. Narration is a separate `<audio>` per beat (`id="vo-<beat id>"`), so a J-cut starts that audio slightly before the next scene's start. An L-cut, where the picture changes while the last words finish, lets a feeling linger.
- Shot length follows information. Shots get shorter towards the climax, and a shot to breathe follows the peak. HyperFrames' rhythm numbers: montages cut every 0.13-0.8 s, a demo holds one framing for 7-10 s while the UI acts, shots average 1.8-3 s with motion inside them. A sub-second montage is only for plates that carry no text or UI to follow (a strobe of range, a texture run): at most one per film, at most 2 s long. Any shot with new information lasts at least 1 s and its reading time; video-studio-judge's G6 fails three sub-second shots in a row.

A list is a montage, not a column: several items become short shots with the same framing and the same move, cut to the rhythm of the words.

Withhold, then reveal:
- Keep the result off screen, covered or out of focus until the words name it.
- Plant early what pays off later: an object glimpsed at the start that means something at the end.
- A last shot that answers the first one closes the piece.

Mise-en-scene:
- Blocking: where each thing stands and moves in the frame.
- Staging in depth: foreground, middle and background.
- Light as attention: a key light on the hero, the rest in shadow.
- A colour script: the colour of each chapter along the arc, planned in the storyboard.

## 11. Creative craft

Correct timing and clean layout are the floor. Users expect the piece to look designed, whatever the subject. Plan these in the storyboard, not as decoration added at the end; each is chosen by reason, never by count.

- A signature transition that comes from the concept. Build chapter changes from the piece's own shapes: the brand's or logo's forms as staggered bars, the recurring line that sweeps and becomes the next layout, a number that grows to fill the frame. Pair it with a chapter card (big number and title) so every chapter change is a small title sequence rather than a flat panel. One flat wipe for every change is consistent but not designed.
- Match cuts and morphs as the default connective. Something survives each cut: a wordmark shrinks into a slot, a bar becomes a dial arc, a dot becomes the next scene's background, a word becomes a headline. Use one wherever two moments really connect; there is no quota. Continue the geometry rather than dissolving (a bar becomes a light cone).
- Kinetic typography with rhythm. Split to characters or words behind a mask, stagger to the speech, contrast scale and weight inside one line, and let a keyword swell, change colour or get struck through as it is spoken. Headlines rarely just fade in. HyperFrames' measured title entrances, varied within a film and never a fade and slide-up for each:
  - per word `blur(6px)` to 0 and opacity 0 to 1 in 0.13 s, 0.067 s apart, no translate;
  - per word from light grey to ink, 0.07-0.1 s apart, no position change;
  - the whole line blurring in, 8 px to 0 in 0.13-0.2 s;
  - per letter for a name, 0.1 s apart, opacity 0.3 to 1 with a slight blur;
  - one word rolling through options like a slot machine, about 0.1 s a roll.
  Exit with a blur-out and fade of 0.13-0.25 s, word by word, or with the scene's move. Transforms on a `<span>` need `display: inline-block`.
- Type as material. Let the type become what the line says: a record shatters like glass, a word sinks and sways, pressure crushes the letters, Hangul assembles from its jamo, a name dissolves into dust, the outline ripples like water or melts in heat, a sign flickers on, a title turns into a solid block. Build it from DOM units, copies, glyph outlines or pixel tiles; `<motion>/library` has the techniques (search "type", "글자"). Keep the reading moment: the line holds still and legible while it is spoken, and the effect happens around it. Pick the effect for what the line means; a glitch on a calm line, jelly on a tragedy, a word shattering before anyone could read it, or a different type effect on every line all fight the words. Save breaks for the peaks.
- Anticipation, overshoot, follow-through: a small pull-back before a big reveal, an overshoot on arrival (`back.out`, or a closed-form spring on physical objects, since `elastic.out` is forbidden here), settling secondary motion (a bell that rings, a scale that wobbles before it tips). A character's idle and overshoot are acting, not idle wobble.
- An impact kit for the moments that truly peak. Which moments those are comes from the story, not a count: a light-glint sweep across a hero number, a shockwave ring, a particle burst, a 2-4 px camera shake, a brief flash, an RGB-split slam for a warning word. Used everywhere it is noise; at the peaks it is the moment people remember. Anti-impact: the biggest moment can be the stillest (no flash, a held frame, sepia). See 13 for the calm limits.
- Data as motion: bars with a bright leading edge and a trail, counters whose digits roll or blur in, needles with ghost trails, lines drawn at the speed of the sentence, cells or particles that pour, fill or explode to show quantity. Drive chart libraries from a GSAP tween's `onUpdate`, never their own transitions.
- Depth: separate background, mid-ground and type layers that move at different speeds with the camera. Add light perspective (a tilted grid, `rotationX/Y` on objects) and soft glows behind heroes.
- Colour as story: shift the whole frame's temperature with the arc: calm, hot at the peak, red at the risk, resolved at the end. HyperFrames' colour flood: the hero stays while the whole ground changes colour in about 0.4 s `power2.inOut`.
- Light and focus on the GPU. When the meaning is light, energy, focus or emergence, go past CSS glows: a selectively blooming hero, light rays that carry the cut, a depth-of-field pull to the object the narration names, a lens flare on the hero shot, tens of thousands of particles gathering into a structure. Build it as canvas or WebGL drawn from `e.detail.time` in `hf-seek`. Conflict: the source's "dissolve shaped like the next scene" is a crossfade between worlds, which `motion-doctrine` bans at seams; use it only inside one scene.
- One primary effect per beat. Each beat gets one main effect, plus one or two supporting, chosen because it says what the line says; heavy GPU effects at most one per beat. A different effect on every beat is noise, and the same effect everywhere is wallpaper. Vary the treatment with the story's density: sparse, gather, peak, resolve, still.

All of these stay deterministic and seekable (15). Verify each on frame-by-frame snapshots across its span (19).

## 12. What the strongest finished videos share

From the source owner's finished videos and the review rounds of a 9-minute campaign video.

1. One object travels through the video and turns into the explanation (an apple's fall becomes the moon's orbit; a light cone becomes a "guess" bar). The signature transition is done by that object: a yawning mouth swallows the frame, a mosquito's compound eye becomes the iris.
2. More effects did not make a video do better. The most decorated pieces did worst with viewers; the plainest, built on one clear idea, did best. Depth and texture are the floor; rings, pings and bursts scattered without a budget are noise.
3. The first frame is already a moving question, and it is about the viewer ("참아 보세요", "왜 하필 너를"). Frame 0 is intentional; in 9:16 and 1:1 it is the thumbnail in most feeds, so open on the payoff or the question, never black and never a logo.
4. A progress device stays on screen the whole time (a holding-on timer, an island clock, a depth rail) and is pulled to the centre, large, at the punchline.

Showing:
- Charts made of the story's own material: stack or stretch the things the story is about (hair on a tape measure, 100 dots in a glass column, one taxi drawing standing for 100 taxis). Write the legend on screen.
- Tween one count and let N objects land one by one (coins, money bundles); what melts and what stays can differ.
- Fraction objects: 5.37x as five blocks and a sliver. A big number as one everyday object (1.9 cm is a coin).
- A/B setup: the two things themselves at the same size side by side (two pictures, two screens, two objects, never two text cards), the same scan line passing both, chips where they differ; or overlay and wipe. Dashed means hypothesis or plan, solid means confirmed or real.
- Typographic numbers can carry a scene: "1/10" as a heavy filled 1, a slash, an outlined 10, set diagonally.

Rhythm and transitions:
- Exits leave staggered 0.03-0.08 s with `power2.in` or `power3.in`; headlines leave per character upward.
- Entering scenes settle from 1.05-1.12 to 1 with `expo.out`; leaving scenes step back to 0.96 and darken. Both sides shrink, so this already satisfies `motion-doctrine`'s Z-sign rule; a grow-from-small entry after that exit would break it. Darkening the outgoing frame is HyperFrames' dip cut (about 40% darker for 3 frames before a hard cut).
- Three tiers: between chapters the signature transition (at each chapter change, never between every scene); chapter card to first scene an iris from a focus point in the picture (HyperFrames' iris opens in about 0.15 s; build it inside one composition, 7); within a chapter a staggered push.

Emphasis:
- Words move the way they mean: "세게" squashes, "바뀜" flips like a card, "사라졌어요" scatters, "그대로" drops and sticks.
- One effect per line, one emphasis per scene, big impacts only on the moments that truly peak.
- Numbers: odometer, then a glint 0.5-1.3 s later, then one pop, landing on the word that says it (measured word times). Never roll a labelled value: the in-between numbers read as false statements.
- Honesty tags in the frame: an "추정" stamp, "내 계정 기준", "개념도". In video-studio these must agree with `claims.json`.

Depth and material:
- Layer order: gradient, 2-3 wandering lights, the scene's own mid-ground picture, particles at three depths, content, vignette. Particles show only inside a light (masked by the light cone) and take the colour of the meaning in play. Full-screen linear gradients on dark grounds band under H.264; use a radial gradient, a solid fill, or a solid plus a local glow.
- Nothing on top of recordings or generated footage: atmosphere goes around the window, never over it.

The look that read as filmed without effects on the content:
- A studio set per backdrop: a soft key light from above, a floor that catches it and fades in from nothing (no edge, no horizon line: "가로로 만들어진 선은 무슨 의미야?"), one light wandering slowly as a closed-form function of `t`.
- A film finish above everything: a very light soft-light grade (warm highlights, cool shadows) and a vignette. On footage this is video-studio's one grade from `hf/grade.json` through `hf media-treatment` (`polish.md`), never CSS filters.
- Glass and rim on screens: monitors and browser windows get a reflection across a top corner, a lit rim, light spilling below them, a ground shadow. `box-shadow` is set once, never animated. For a 3D flip, the parent gets `perspective: 1400px` and you tween `rotationY`.
- Warm and cool sets per chapter carry the story's colours (amber for plan, cyan for footage) without painting the content.

Devices that worked:
- Spot and callout on recordings: a dimming spot whose hole glides between controls, a callout pinned beside it, the loop drawn once. Web recording scenes in video-studio also get the oversized cursor (`oversized-cursor`).
- Plan card (dashed amber) that becomes footage (solid cyan rim) when the output fills it; mint check and red mark grades.
- A price on a taped memo sheet: header in pencil, the number in ink, values rubbed out and rewritten when the button changes, a dated "촬영 시점, 바뀔 수 있음" note in small pencil. Analog, honest, readable.
- Chapter card: handwritten chapter number, the question with the keyword largest (the keyword filled with the chapter's picture), the other chapters receding on both sides.
- Money as material: banded bundles in an isometric heap that grows by count, notes tumbling with depth blur, a scan band converting one currency into another. Draw each note once as a sprite on an offscreen canvas and place it with `drawImage`, so hundreds of notes stay cheap per frame.
- A closing gag in the narrator's voice that comes back to the story's premise, with a polaroid of the shot and a handwritten question.
- Analog touches over flat UI: a callout pinned up slightly crooked, pen loops and lines.

## 13. Calm defaults and the owner's quality floor

These were the source owner's defaults. Use them unless the brief or the user says otherwise.

The floor, asked for again and again:
- never slide or document design (5);
- a scene of only text and simple shapes becomes an illustration, diagram or motion that shows the content;
- entrances, exits and transitions overlap with eased rhythm (inside scenes; seams cut mid-motion, 6);
- key words and numbers get one emphasis effect each;
- the background has depth and material (layers, light, particles), never an empty screen;
- colour and type are one system through the whole video;
- re-create, do not decorate (18).

Calm effects:
- no expanding rings or blinking circles (HyperFrames also lists click rings as generated-looking);
- soft flashes only;
- no punch zoom. Conflict: video-studio's recording scenes zoom with `camera_plan.cjs`, and `motion.md` allows punch-ins as hard cuts inside a scene; the orchestrator wins for recordings. The source's alternative, dim the rest and pin a callout, still applies wherever a zoom would crop the UI the viewer must read;
- no grain on the source's own graphics; it ruins the encode when it changes per frame. Conflict: video-studio's `polish.md` puts grain 0.05-0.1 on every footage clip through `hf media-treatment` so recordings and renders cut together; that wins for footage. Keep graphics grain off unless asked;
- no horizon line across the frame;
- depth from light and material, never noise;
- rich in ideas, calm in effects.

Narration gaps: the source treated a silence of 0.7 s or more in the narration as dead air. Conflict: video-studio's scene timing gives about 0.4 s of air at each end, so about 0.8 s between beats across a cut; keep the picture moving through that gap (the cut, a reveal) and let music fill it when music is on.

Script-side habits the owner kept: no "follow along" call to action, hide anything that could be personal data in recordings, never apologise at the end, and for a published video write five or more titles and pick the most curious one.

## 14. Visual devices

Grain (static, off by default, see 13). One persistent SVG layer in the overlay composition; footage grain goes through `hf media-treatment` instead:
```html
<svg class="grain" width="1920" height="1080" aria-hidden="true"><filter id="grainF"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="3" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.06 0"/></filter><rect width="100%" height="100%" filter="url(#grainF)"/></svg>
```
```css
.grain { position: absolute; inset: 0; pointer-events: none; mix-blend-mode: overlay; z-index: 50; }
```

Soft gradient blobs: the blur is static, only the transform animates. A one-way drift across the scene is background atmosphere, and it never counts as the scene's sustained-motion route:
```css
.blob { position: absolute; width: 900px; height: 900px; border-radius: 50%; filter: blur(140px); opacity: .45; }
```
```js
tl.fromTo('.blob.b1', { x: 0, y: 0 }, { x: 260, y: 120, duration: SCENE_DURATION, ease: 'sine.inOut' }, 0);
```

Dot or line grid background:
```css
.grid { position: absolute; inset: 0; background-image: radial-gradient(rgba(255,255,255,.12) 1.5px, transparent 1.5px); background-size: 48px 48px; }
```

Underline draw or strike-through: a child bar inside the word, scaled from its left edge, timed to the word. Underlines and highlights never break across lines, so keep the word on one line (`white-space: nowrap`):
```js
tl.fromTo('#root .kw .u', { scaleX: 0, transformOrigin: 'left center' },
  { scaleX: 1, duration: 0.3, ease: 'power3.out', immediateRender: false }, W['결론'] - 0.1);
```
For an SVG path, tween `strokeDashoffset` from the path length measured once at build time to 0.

Icons: draw simple stroke icons as inline SVG (24-48 viewBox, 2-3 px strokes, round caps) in the piece's shape language and draw them on with the dash offset. Never emoji (it renders differently per OS) or remote icon fonts.

Screens and UI mockups, only when the story shows a screen (the product, a phone, the user's browser): draw the device as an object with a rim, a reflection across a corner, light spilling below and a ground shadow. Never use card styling to box the video's own text. Real phone hero shots come from the `blender` engine.

Scramble and typing for tech tones. GSAP's ScrambleTextPlugin uses `Math.random`, so the letters change after every seek; derive the glyphs from progress with mulberry32 instead:
```js
function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const FINAL = '코드로 만드는 영상', CH = '01<>/{}', DUR = 1.2, st = { p: 0 };
tl.fromTo(st, { p: 0 }, { p: 1, duration: DUR, ease: 'none', onUpdate() {
  const n = Math.floor(st.p * FINAL.length), f = Math.floor(st.p * DUR * 30);   // f: frame index, so glyphs change once a frame
  el.textContent = FINAL.slice(0, n) + [...FINAL.slice(n)].map((_, i) => CH[Math.floor(mulberry32(f * 977 + n + i)() * CH.length)]).join('');
} }, 2.0);
```
A plain typed reveal is the same tween with `FINAL.slice(0, n)` only.

Speed and impact: a quick `scaleX: 1.15, skewX: -8` squash on arrival, then settle; a flash (a full-frame white div from opacity 0.6 to 0 in 0.25 s) on a big reveal. Use once or twice, not every scene.

Motion blur: for fast 2D movers, `data-motion-blur="on"` on the composition root smears them along their real path (`motion.md`); run `hf check` after adding it.

## 15. Determinism and code habits

HyperFrames seeks each frame on its own, so every frame is a function of time alone.

- GSAP: tweens at absolute seconds on the scene's one paused timeline, registered last (`window.__timelines["<id>"] = tl`), including when built inside `document.fonts.ready.then(...)`. Start states go in the tween with `fromTo`, not in CSS; add `immediateRender: false` to anything set before its tween so its start state does not show early.
- Canvas, WebGL, Three.js: draw from `e.detail.time` in an `hf-seek` listener (`renderAt(t)`), call `renderAt(0)` once, set `data-duration` on the root. Shader uniforms come from that `t`, never a library's own clock or TSL `time`. Heavy setup registers a `window.__hf.buildReady["<key>"]` promise.
- Never `requestAnimationFrame`, `Date.now()`, timers, unseeded `Math.random()` or `repeat: -1` as a clock. Seed randomness with mulberry32. Finite repeats only: `repeat: Math.max(0, Math.floor(duration / cycle) - 1)`.
- Simulations that accumulate state run at a fixed dt and are recomputed from checkpoints, or baked before the first frame and read by `t` (`<motion>/library/demos/_lib/stage.js` `replay` shows the pattern).
- Measure layout once before building tweens, never inside `onUpdate`.
- One source of truth per object. A glow, flare, label or rope that computes its own position drifts off its object when the camera moves; attach it to points the object exports.
- Illustration modules: build once, then expose `animate(t, state)`. The header comment lists the viewBox, anchors, classes safe to tween and state keys. The timeline tweens meaningful numbers (the state), the module only moves its own insides, and it exports points (a hand, a stage position) for effects to attach to.
- Keyframes for a hand-driven value go through an interpolator inside `renderAt(t)` or `onUpdate`; zoom interpolates in log space.
- One mover per property: segments for one value never overlap, and two timelines never animate the same property of one element (a value shown and hidden by two overlapping schedules flickers).
- One `transform-origin` for every scale tween on an element; changing it while the element is scaled jumps for a frame.
- Cache DOM writes (compare with the last value) and skip work outside a scene's window.
- Glow on masked kinetic type or rolling digits: a `text-shadow` is clipped at each character's box and leaves faint rectangles; put `filter: drop-shadow()` on the parent.
- Scope styles by scene (`#root .tag` inside the scene's `<template>`); generic class names reused across scenes inherit the other scene's layout.
- Never tween `display`, `visibility` or `autoAlpha` on a `.clip`; animate a child. A clip whose `data-start` precedes its entry tween shows at its initial opacity: set initial `autoAlpha: 0` on the child and `data-start` at the cut time.
- Every element makes one clean move from a start state set at build time. An element that shows its CSS default (a full bar), resets to 0, grows, then shrinks is a double move.

## 16. Anti-patterns

- Slide or document design, the worst one: a title bar with content, rounded cards or panels of text, icon-heading-description tiles, bullet lists, tables, boxes with arrows, grids of tiles, scenes that swap like slides. However neat, it is rejected outright. Rebuild the scene so the content is the picture.
- Transcribing the narration onto the screen, sentence after sentence.
- Every element fading in the same way; every scene centred at the same size; the same layout slot scene after scene with a static camera and an unchanging background. Every scene entering the same way, every element fading and sliding up.
- Drawing the punch line small: a gesture the script is about, rendered as a few pixels in a wide shot.
- Rainbow palettes, gradients on text everywhere, drop shadows on everything.
- Tiny text, text touching edges, orphaned one-syllable last lines.
- Dead air: a frozen layout while the narrator speaks for 4 seconds.
- Motion that ignores the words: the number appears after it was said.
- Random transitions: six different wipes in a 40-second piece.
- Anything not made here or taken from its real source (5).
- Ending abruptly: the last narration word followed by an instant stop. End on a resolved final frame (title, logo or key line) that holds at least 2 s.
- Emphasis without a reason. Groups that dim and brighten by a rule the viewer cannot see, such as a table of contents half-lit by an arbitrary split, read as a mess ("기준이 뭐야?"). Every state change must be explainable in one sentence; otherwise items arrive in order at one brightness.
- Double moves, jolts from a changed `transform-origin`, style collisions, detached companions, clipped glows (15).
- Wrong-world effects: a lens flare under water, bubbles that sink, a shadow towards the light. Effects belong to the world the shot is in.
- Type effects that fight the words (11).
- One flat wipe for every chapter change (11).
- Idle breathing, floating or pulsing loops standing in for motion; titles that keep sliding or scaling after they land; bounce on UI (`motion.md`).
- A crossfade between scenes (`motion-doctrine`).

## 17. Design critiques to check before handing over

Each was a fix request in the source's review rounds:
- Looks like a slide or a document (boxes, cards, bullets, tables, a title bar): rebuild the scene as a picture. This is never a polish note.
- Nothing overlaps: bars, labels, tags, arrows over a selection box, a leader line over a loop.
- One line per mark: no duplicated outlines, no loop redrawn on every state change.
- No flicker: an element shown and hidden by two overlapping schedules blinks; show it once for its whole span.
- No jumps: a background fade starts before the element hides, not after.
- Balance after motion: when things move away (photos flying into a frame), the space they left must not go empty; keep or refill it.
- Not top-heavy: centre the composition vertically; check every chapter's first frame.
- Underlines and highlights do not break across lines; labels do not intrude into pictures.
- Readable at phone size: nothing under 26 px (28 px in 9:16), heroes 120-220 px, weights at most 800.
- Handwriting font only for handwritten things; mono font only for code; Hangul never in a code font.
- Remove what means nothing: a line across the frame, a source chip nobody asked for, a stray badge.

## 18. Working with feedback

- A question gets an answer, not a work session. If something should change, say in one line what you would do and wait.
- Feedback arrives with its moment: the user names a time. Find the scene and beat at that time, fix that, and answer with the same time, scene id and beat id.
- A fix the user asks for: write it and run the cheap gates (`hf check --json`, `claims.py` when on-screen text changed), say what changed and where (time, scene id, beat id), and stop. Use layouts that align by construction so the fix needs no measuring.
- Work you do on your own (the first build, an improvement you decide on, a redesign) is different: look at it (19) and keep improving until a pass finds nothing.
- Re-create, do not decorate. "Improve the expression" or "make the design better" means rebuilding the scene or chapter from a concept (one object, numbers and words as its states, a match cut out), not adding effects to the old frame. If it is too big for one pass, say so and go chapter by chapter, reporting after each. Never shrink the scope silently.
- The user's words are final. When they dictate a line, use it as given; when they reject a phrase or a treatment, find the same pattern everywhere.
- Report every factor that changed a result and every item not done.

## 19. Looking at the render

What the viewer gets is what `hf render` seeks frame by frame, so look at seeked frames. Stage 10 of video-studio sets the minimum: every scene midpoint and both sides of every cut, tiled into one contact sheet. For your own work go further:

| Look at | Command |
|---|---|
| The whole video, a tile every 2 s | `hf snapshot --at 0,2,4,...` |
| One beat: enter, hold, leave | `hf snapshot --range <a>,<b> --frames 8`, or `--composition <id>` |
| A transition or camera move frame by frame (the source's 1-3 frame gap) | `hf snapshot --range <cut-0.2>,<cut+0.2> --frames 13` at 30 fps |
| One element's path and keyframes | `hf keyframes --json --selector '#id'`, `hf keyframes --shot motion.png --selector '#id'` |
| Depth and overlap | `hf snapshot --at <t> --angle iso` |
| Intent as assertions | `<name>.motion.json` (`appearsBy`, `before`, `staysInFrame`, `keepsMoving`), checked by `hf check` |
| Seams | `seam-gate.mjs verify` (1920x1080 only; other ratios on the contact sheet) |
| Other languages | one frame per scene from the rendered mp4 with `ffmpeg -ss <t>` |

Read every sheet properly: the story, the shot, focus, text, acting, composition, and no frame that would pass as a slide. Start with the whole video, then each chapter, then every key moment, and check that each happens on screen while it is said. Shoot every transition and camera move frame by frame to catch one-frame jolts, default-state flashes and unexplained dim or bright states. Look for stretches where nothing follows the words and fix them, unless the stillness is a deliberate beat. Re-shoot the same stretch after each fix. Name fixes by time, scene id and beat id.

Determinism: the source compared every shot reached again in reverse and shuffled order. There is no single HyperFrames command for that; snapshot the same `--at` instants in two different orders and compare the PNGs when a scene has canvas, shader or simulation code. Stutter or drift between renders means layout measured in `onUpdate`, rAF or clock time, or two timelines on one property.

Headless capture cannot judge smoothness without a GPU or audio by ear; say so at hand-off.

## 20. Pre-delivery checklist

- [ ] No frame would pass as a slide or a document page: no boxes, cards, panels, bullet lists, tables or box-and-arrow diagrams holding text. Boxes appear only as story objects drawn with material and light.
- [ ] The visual idea recurs across the piece; palette and type follow the tokens and the brief.
- [ ] Shot sizes vary (long, medium, close-up, extreme close-up, insert); no layout slot three times in a row; each beat's key gesture gets a close-up; colour or camera changes as the story escalates.
- [ ] Every beat has a meaningful visual change, landing with or just before its words, never after.
- [ ] Key words and numbers are the largest elements on screen when spoken; every on-screen number is a claim.
- [ ] No text under 26 px (28 px in 9:16); key text inside title-safe and, in 9:16, inside the platform band; widths estimated or fitted for the longest phrase in every language.
- [ ] Elements overlap inside scenes; seams cut mid-motion with zero overlap and pass the seam gate; no stretch is frozen for lack of a plan while the narrator talks, and every stretch has a named sustained-motion route.
- [ ] `hf check --json` passes and `claims.py` passes.
- [ ] Every glyph on screen, captions included, comes from a bundled font or an `@font-face` file in `assets/fonts/`; no fallback glyphs on the sheets.
- [ ] You looked at snapshot sheets (the whole video, each chapter, every key moment) and re-shot what you fixed.
- [ ] Frame 0 is intentional, and the last frame is a clean, resolved composition that holds at least 2 s.
- [ ] Every emphasis or dim state has a one-sentence reason; no element flashes its default state before its entrance; no one-frame jumps across any transition.
- [ ] Data beats carry an on-screen takeaway, not only the numbers.
- [ ] Every camera move, cut, match cut and impact has a reason in that moment's words or story; a signature transition carries the chapter changes; no effect is there to fill a count; one primary effect per beat.
- [ ] Hero lines have typography that does something meaningful: each treatment says what the line says, stays readable while spoken, and leaves a clean frame behind.
- [ ] Every frame looks the same when reached again by seeking (no accumulated state, no unseeded randomness, no clock).
