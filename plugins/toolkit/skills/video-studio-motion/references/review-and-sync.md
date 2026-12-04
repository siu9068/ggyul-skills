# Review and sync

Ported from kstost/script-to-motion (MIT, Copyright (c) 2026 sandboxwork), adapted to HyperFrames and video-studio.

Commands are written `hf <command>` as video-studio's SKILL.md defines it, run from inside `hf/` (or a ratio
project). Other paths are relative to `videos/<slug>/`. Where a rule here conflicts with video-studio or
HyperFrames, theirs wins, and the conflict is noted in one line.

## Contents

1. Syncing motion accents to spoken words
2. Determinism and capture checks
3. Visual review on contact sheets
4. Sound craft beyond polish.md

## 1. Syncing motion accents to spoken words

A visual lands with the word that says it, or slightly before (an offset of about -0.1 s). A number lands on the
word that says the number; a highlighter sweeps under the spoken word. Anchor every accent to a beat and a phrase,
never to absolute seconds: when a beat is re-synthesized its times move, and everything anchored to it moves too.

### Where the times come from

| Value | Source |
|---|---|
| Beat start in the composite | `data-start` of `<audio id="vo-<beat id>">` in `hf/index.html`. A variable cannot move `data-start`, so it is the same in every language |
| Scene start | `start` of the scene in `storyboard.json`; a scene's timeline runs in local time from it |
| Beat text and length | `narration/<lang>/timing.json`: `beats[].text`, `duration`, `sig` |
| Word times inside a beat | `hf transcribe` on `hf/assets/narration/<lang>/<id>.wav`, aligned to the beat text (below) |

A word's time on a scene timeline is `vo data-start - scene start + word start in the wav`.

### Bake word times once per beat

1. Transcribe each wav: `hf transcribe assets/narration/<lang>/<id>.wav --json --model small --language <code>`
   (`--model small.en` for English). The default `small.en` translates non-English speech into English. Every run
   overwrites `assets/transcript.json`, whose path the JSON names: copy it before the next beat. Words come as
   `[{ "id": "w0", "text": "...", "start": 0.0, "end": 0.5 }, ...]`.
2. Clean it. More than 20% `♪` or `�` tokens, or nonsense words, means it failed: retry with a larger model or use the
   envelope fallback. Drop non-word tokens. Drop words that start inside the final silence
   (`ffmpeg -i <wav> -af silencedetect=noise=-35dB:d=0.6 -f null -`): Whisper invents "Thank you." over silence. For
   Chinese, Japanese and other unspaced scripts a whole sentence comes back as one word: use the envelope fallback,
   or split it and spread its time by character count.
3. Align the transcript to the beat text from `timing.json`, word by word. Normalise both sides to their units
   (characters other than whitespace and `. , ! ? · … " ' “ ” ‘ ’ ( ) [ ] -`), lowercase, and pair words by a
   longest common subsequence on that key. Paired words anchor; the unpaired run between two anchors is shared out
   in proportion to its units. This is what makes "천억" in the text and "1000억" in the transcript land on the same
   moment.
4. Write `narration/<lang>/words.json`, times in seconds from the start of each wav:

```json
{"source": "transcribe",
 "beats": {"b03": {"sig": "<sig from timing.json>", "words": [["웹은", 0.08, 0.36], ["이제", 0.41, 0.70]]}}}
```

`source` is `transcribe`, `envelope` or `estimate`. Re-bake a beat whenever its `sig` in `timing.json` differs from
the one stored here: stale word times put accents a phrase off without any error.

### The `when()` helper in a scene

Compositions may not fetch, so inline the baked words of this scene's beats, every language, into the scene's
script, and pick the language from the hidden `lang` span video-studio already binds.

```html
<span id="s03-lang" data-var-text="lang" hidden></span>
<script>
  // Pasted from narration/<lang>/words.json for this scene's beats; re-paste after a re-bake.
  const WORDS = { ko: { b03: [["웹은", 0.08, 0.36], ["이제", 0.41, 0.7], ["영상", 0.77, 1.08], ["그", 1.12, 1.2], ["자체입니다", 1.25, 1.9]] },
                  en: { b03: [/* ... */] } };
  const VO = { b03: 0.4 };   // vo-b03 data-start minus this scene's start
  const lang = document.getElementById("s03-lang").textContent.trim();
  const key = (w) => w.toLowerCase().replace(/[\s.,!?·…"'“”‘’()\[\]-]/g, "");
  function when(beat, phrase, offset = 0) {
    const ws = WORDS[lang][beat];
    let s = "", own = [];   // own[i]: [word index, unit inside the word] for each UTF-16 index of s
    ws.forEach(([w], n) => { let u = 0; for (const ch of key(w)) { s += ch; for (let q = 0; q < ch.length; q++) own.push([n, u]); u++; } });
    const i = s.indexOf(key(phrase));
    if (i < 0) throw new Error(`when("${beat}", "${phrase}"): not spoken in ${lang}`);
    const [n, u] = own[i], [w, a, b] = ws[n];
    return VO[beat] + a + ((b - a) * u) / [...key(w)].length + offset;
  }
  tl.fromTo("#s03-hl", { "--hl": 0 }, { "--hl": 1, duration: 0.5, ease: "power3.inOut" }, when("b03", "영상 그 자체", -0.1));
</script>
```

- The phrase is the spoken text of `timing.json`, not the on-screen text: if the screen shows "1,000억" and the beat
  says "천억", pass "천억".
- It returns the first occurrence. For a repeated word, pass a longer phrase.
- A miss throws, so `hf check` reports a runtime error instead of an accent silently at 0.
- Two phrase-anchored tweens on one element in the same beat can land out of order: a dim at `VO + 0.5` lands after a
  highlight at `when(beat, first words)` and undoes it. Compute both times and check their order, or make the first
  state part of the entrance.

### Fallback without a transcript: the loudness envelope

Use it when transcription fails or the script is unspaced. It needs only the wav and the beat text, and every step
is deterministic. Source: `scripts/sync.mjs`.

1. Read the wav (16-bit PCM, channels averaged). Cut it into 10 ms frames and take each frame's RMS in dB.
2. Peak below -70 dB means digital silence: there is no voice, keep the estimate (below).
3. A frame is voiced above `peak - 38 dB`. Merge voiced stretches separated by less than 90 ms (a dip shorter than
   that is not a pause). Drop stretches shorter than 30 ms, except the first.
4. Count the units of the beat text (as in the bake step). The voice runs from T0 (start of the first stretch) to T1
   (end of the last). The pauses are the gaps between stretches. VT is the total voiced time.
5. Punctuation boundaries: every unit index k (0 < k < N) after which `, . ! ? …` comes. Predict each at an even
   syllable rate over voiced time only: the moment when `VT * k / N` seconds of voice have passed since T0.
6. Snap boundaries to pauses with a monotonic dynamic-programming match. Matching boundary i to pause j costs
   `|predicted - pause midpoint|`, allowed only under 0.6 s. A boundary with no pause costs 0.6. A spare pause (a TTS
   breath with no punctuation) costs 0.
7. Knots: `(0, T0)`, then for each snapped boundary `(k, pause start)` and `(k, pause end)`, then `(N, T1)`. Any unit
   index maps to seconds by interpolating between its two knots in voiced time, skipping silence. At a pause (two
   knots with the same k), take the far side: a clause starts where the voice really resumes.
8. A word's start is the time of its first unit, its end the time after its last. Write them to `words.json` with
   `"source": "envelope"`.

The last resort, `"source": "estimate"`: spread `duration` from `timing.json` over the units at an even rate. It is
accurate to a few hundred ms; say in the hand-off which beats use it.

### The silence rule

No silence of 0.7 s or longer anywhere in the finished sound. Room tone too quiet to hear counts as silence. Check the
rendered mix the way `scripts/silence.mjs` does (20 ms windows under -42 dBFS):

```bash
ffmpeg -i out/<slug>-<lang>.mp4 -af silencedetect=noise=-42dB:d=0.7 -f null -
```

- Pauses inside footage shown whole (a clip's own beats between lines) are allowed. Never cut inside it. Where a clip
  ends on a silent hold, start the next beat over the hold while the picture plays out.
- The end hold, from the last sound to the end of the video, is not dead air. The stretch before the first beat is.
- Fix by moving a `vo-<id>` `data-start`, laying a beat over a clip's silent tail, or tightening the scene. Never fill
  a gap with a sound effect.
- The silence you hear is longer than the gap between two `vo` elements: each wav keeps silence at its edges. Measured
  on the source's Fish takes (about 0.04 s before and 0.12 s after the voice, worst case with test tones): gap 0.40 s
  gives 0.56 s of silence, 0.45 gives 0.60, 0.50 gives 0.64, 0.54 gives 0.68, 0.55 gives 0.70 (fails), 0.60 gives
  0.76 (fails). Measure the edges of the Qwen3-TTS wavs the same way before reusing these numbers. Keep a breath at a
  scene change or after a question at 0.4 to 0.5 s and never above 0.54 s unless something sounds in it.
- Conflict: video-studio's storyboard gives each scene about 0.4 s of air at both ends, which exceeds 0.7 s across a
  cut when music is off. The storyboard wins; with music on the bed fills it, with music off list each gap of 0.7 s
  or more in the hand-off.

## 2. Determinism and capture checks

HyperFrames seeks a paused timeline frame by frame, and the same frame must come out whatever was shown before it.
A difference between two captures of one time means accumulated state, unseeded randomness, wall-clock time, a cache
that skips a needed write, or a timeline callback. Never ship with one.

### What breaks seeking

HyperFrames' own rules come first (`hyperframes` SKILL.md and `references/format.md`): no `Date.now()`, unseeded
`Math.random()`, fetches, timers or `repeat: -1`; `fromTo`, not `from`, inside a scene; never `add()` a scene timeline
to the root's; never play, pause or seek media. These come on top:

| Don't | Because | Do instead |
|---|---|---|
| `tl.call()`, `onComplete`, `onStart` | skipped or doubled when seeking | tween properties; derive the rest in the `hf-seek` listener |
| CSS `transition`, toggling classes or `display:none` during playback | wall-clock; `display:none` restarts CSS animations | tween the property or `autoAlpha` on `tl` |
| relative tweens (`x: '+=10'`) or `to` tweens on an element another tween keeps moving | the start is read when first rendered, which depends on the seek path: a few px off after a seek | explicit `fromTo` values, an independent channel (CSS `translate`, `scale`, `rotate`), or a wrapper |
| `fromTo(..., { immediateRender: false })` on a visible element | it shows its CSS default (a full bar, a visible label) before snapping to `from` | `gsap.set(el, startState)` at build time, then `tl.to` or `fromTo` |
| a `transform` start position in CSS, then `xPercent` or `x` tweens | GSAP parses the matrix into `x` pixels and adds `xPercent`: the element moves twice as far | no CSS `transform` on GSAP-driven elements; `gsap.set(el, { xPercent: -100 })` |
| `autoAlpha: 1` at `duration: 0.01`, then a `from` with `immediateRender: false` at the same time | the `from` reads its end before the first tween rendered and can end invisible | one `fromTo(x, { autoAlpha: 0 }, { autoAlpha: 1 })` |
| a second scale tween with another `transformOrigin` | changing the origin of a scaled element moves it: a one-frame jolt | `gsap.set(el, { transformOrigin })` once |
| `scale` or `rotation` on an SVG `<g>`, `<path>`, `<circle>` with no origin | GSAP's SVG origin is the bounding box's top-left: a weight scaled 1.25 slid about 4 px off its rope | bake static scale into the markup with the anchor at 0,0, or set `svgOrigin` once |
| parts that belong together (a light, its halo and flare; a label and its leader) each computing their position | they agree at rest and drift apart when a camera or parent moves | one group that moves, or every part derived from one tweened value |
| shake with absolute values on an element whose `x`/`y` is tweened | the shake overwrites the position: the frame jumps | shake on CSS `translate` as a closed-form offset of t, or on a wrapper nothing else moves |
| particles or counters that accumulate per frame | the frame depends on how many frames were drawn | compute position from t alone: `x = (x0 + cos(a) * v * t + W) % W` |
| something that finishes drawing after a seek (`new Image()`, a decode, a worker, a GPU submit) | the capture catches it half-drawn or shows the previous picture | `e.detail.waitUntil(promise)`, called synchronously in the `hf-seek` listener |

Seeded randomness at build time:

```js
const rand = (a) => () => { let t = (a += 0x6d2b79f5); t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const r = rand(42);   // call r() while building, never inside a seek
```

### Seek forward, backward, shuffled

`hf snapshot --at` seeks one page through the times in the order given, so three orders of the same list test the
seek path. Use every scene midpoint and both sides of every cut.

```bash
T="2.0,3.8,4.2,8.5,13.3,13.7"
R=$(echo "$T" | tr , '\n' | sort -rn | paste -sd, -)
S=$(python3 -c "import random,sys;t=sys.argv[1].split(',');random.Random(1).shuffle(t);print(','.join(t))" "$T")
hf snapshot --at "$T" --no-end --keep --output ../review/seek/fwd
hf snapshot --at "$R" --no-end --keep --output ../review/seek/rev
hf snapshot --at "$S" --no-end --keep --output ../review/seek/shuf
for d in rev shuf; do for f in ../review/seek/fwd/*.png; do
  cmp -s "$f" "../review/seek/$d/${f##*/}" || echo "$d differs: ${f##*/}"; done; done
```

`--keep` names each still `at-<seconds>s.png`, so the same time has the same name in every folder. PNGs are
lossless: identical pictures are identical bytes. Keep the shuffle seed fixed so a failure repeats. To find what
changed:

```bash
ffmpeg -v error -i fwd/at-4.2s.png -i rev/at-4.2s.png -lavfi "blend=all_mode=difference,format=gray" -frames:v 1 diff.png
```

Bright pixels in `diff.png` are the element to look at. A few px offset is usually a relative or `to` tween.

### Double capture

The source renderer captured every frame until two shots agreed. Do the same check on one page:

```bash
hf snapshot --at 4.2,4.2 --no-end --output ../review/seek/twice
cmp ../review/seek/twice/frame-00-at-4.2s.png ../review/seek/twice/frame-01-at-4.2s.png
```

A difference means something kept drawing after the seek: register it with `e.detail.waitUntil(promise)`. Read the
warnings `snapshot` prints too: missing video frames and unsettled images show up there. Run it on every scene with
canvas, WebGL, images that change with t, or footage.

### Renders

HyperFrames states that every render is identical. Two renders with the same flags should give the same decoded
frames: compare `ffmpeg -i <mp4> -f framemd5 -` of both. When the snapshots pass and the renders differ, suspect the
encode or the split across `--workers`, not the composition. An mp4 is lossy, so compare it to a snapshot by eye,
never by bytes (`ffmpeg -ss <t> -i <mp4> -frames:v 1 <png>`).

### Frame stepping

The source stepped by frames at 60 fps. Here the step is seconds: `--range START,END --frames N` with
`N = (END - START) / step + 1`. `snapshot` captures the exact instant, not a frame, so a step below `1 / fps` of the
storyboard shows frames the render never has.

| To see | Step | Example at 30 fps |
|---|---|---|
| a transition, a flash, a one-frame jump, text colliding | 1/fps to 0.1 s over 1 to 3 s | `--range 7,8.4 --frames 43` |
| how one beat enters, holds and leaves | 0.25 to 0.5 s over the beat | `--composition s02 --frames 20` for a 9.5 s scene |
| the build of a long stretch | 1 to 2 s | `--range 0,30 --frames 16` |
| the whole video at a glance | 2 to 5 s | `--range 0,<total> --frames <total / 2>` |

## 3. Visual review on contact sheets

`hf snapshot` writes a `contact-sheet.jpg` beside the stills (not with `--keep`); `--review` writes
`review-beats.jpg`, `review-seam-NN.jpg` (-0.2 to +0.2 s around every cut) and `review-phone.jpg` (360 px wide).
Name a moment by its time and scene id, as the tiles are labelled. Managed snapshot storage keeps only the newest 10
runs: save evidence you want to keep with `--output`.

### When to look

- Work you do on your own (the first build, an improvement you decide on, a redesign): look, and keep improving until
  a pass finds nothing. Never hand off what you have not seen.
- A fix the user asks for: implement it in code, run the cheap gates (`hf check --json`, `claims.py`), say what
  changed at which time and scene id. Conflict: the source said not to shoot it; HyperFrames' `review.md` says
  snapshot only what you changed, once. Do that.
- When the user asks you to look: snapshot the range around their note and open the sheets.

### The loop

1. Whole video, a tile every 2 s. Is there variety of framing, scale and colour, or the same layout over and over?
   Do colour and camera escalate with the story? Find frozen stretches: where the narrator keeps talking and nothing
   on screen follows the words, fix it. Stillness that means something (a line landing, a held beat) stays.
   `hf check` flags more than 3 s with nothing changing as `dead_stretch`.
2. Scene by scene, `--composition <id>` at 0.5 s. Read the tiles against the scene's `intent` and beats in
   `storyboard.json`.
3. Key moments: for every beat the story depends on (a reveal, a push-in, the payoff), 0.1 s steps from 0.5 s before
   to 0.5 s after. The moment happens on screen while it is said.
4. Transitions frame by frame: the seam strips, then 1/fps across every cut, camera move and scale change. Look for
   one-frame jumps (a changed `transform-origin`), elements flashing their default state before their entrance, two
   scenes muddily overlapping, and dim or highlight states you could not explain in a sentence. The user scrubs the
   Studio preview and will see all of these.
5. Fix, then shoot the same stretch again into a second folder (`--output ../review/after`) and open both sheets side
   by side. Repeat until a pass finds nothing.
6. The checks: `hf check --json` and section 2.
7. Hand off with the paths of the latest sheets, so the user looks at the same frames.

### What to look at in every frame

| Check | Look for |
|---|---|
| Not a slide | With the motion stripped away, would it pass as a slide or a document page (title bar, text panels, bullets, a table, boxes with arrows)? Then rebuild the scene. Conflict: a storyboard `intent` that asks for cards wins |
| Story | The frame shows what the storyboard promises for this beat; the key word or number is the biggest thing on screen now |
| The shot | The planned shot size, angle and camera move; screen direction kept; the camera moves only where the words give it a reason |
| Focus | One clear focal point; nothing important off the edge, under platform UI or behind another element |
| Text | Large enough, readable contrast, not overlapping, not cut, sensible breaks: Korean words not split, no orphaned single syllable |
| Attached things | Through every camera or parent move a glow stays on its light, a weight on its rope, a label on its object (0.1 s steps across the move) |
| Physical effects | Lens flares only on lights a camera would see (under water a light is a soft diffuse glow); bubbles rise, dust settles, shadows fall away from the light |
| Procedural shapes | Clouds, rocks, smoke, splashes look natural. Uniform domes, flat cut-off bases, outline strokes on soft things and detached blobs read as mistakes (a pressure bulge beside a finger read as ears) |
| Decorative type | Giant outline or ghost words behind labels are text: a label on their strokes needs its own backing or another place |
| Clipped glows | Faint coloured rectangles behind single characters or digits: a `text-shadow` cut by a SplitText mask or an `overflow: hidden` digit box. Set `text-shadow: none` there and glow with `filter: drop-shadow()` on an ancestor outside the clip. Check with `hf snapshot --zoom <selector>` |
| Expressive type | The line is readable and still while spoken; the break, melt or dissolve lands on the stressed word, not after; the swap from text to its copies is invisible at 1/fps; debris leaves the frame or fades before the next shot |
| Acting | Gaze, brows and mouth read at this size; characters face the right way |
| Composition | Balanced, safe margins, empty space that is intended |
| Continuity | Persistent elements (counters, colours, a HUD) show the right state for this point |
| Transitions | No ugly mid-state, no flash of the wrong layout, nothing popping in late or lingering after its exit |
| First and last frame | Both intended: the first is the thumbnail on social players (`first_frame_empty`), the last holds |

### Layout findings

`hf check` measures what is visible. Treat each finding as a defect unless a snapshot proves it intended, then mark it.

| Finding | Usually means | Intended when | Mark |
|---|---|---|---|
| text overlaps text | two labels collide | a caption deliberately over a balloon (rare) | `data-layout-allow-overlap` |
| text clipped by its container | box too small | never at rest | none: fix it |
| text past the frame edge | layout outside the safe area | the previous shot moving away, a cropped close-up, mid-transition | `data-layout-allow-overflow` |
| text in the caption band or platform UI zone | text under Shorts, Reels or TikTok UI in 9:16 | a full-bleed background word that is decoration | `data-layout-allow-caption-zone` |

### Checking sync

Take the word's composite time (scene start plus `when()`), snapshot from 0.5 s before to 0.5 s after at 0.05 s
(`--range t-0.5,t+0.5 --frames 21`), and find the first tile where the element is readable. It is at or before the
word. An effect that is still rising after the word reads as late: it lands on the word, then settles.

### Footage scenes

- Spotlight a control in a recording: a hole over the target, everything around it dimmed to about 66%, one
  hand-drawn loop round it, drawn on once. When the subject moves to the next control the hole glides there; the loop
  is not redrawn on every switch (it read as nervous). One line only: never two loops, or a loop and a box.
- Text goes in a callout in the dimmed area: a kicker, a large value (58 px or more), a small line. Readability comes
  from the callout's type size. The leader ends just outside the loop, never on it or across the hole.
- Measure target rectangles on the source clip's pixels; apply the clip's offset and scale when it moves.
- Keep particles, light leaks and breathing scale off recordings and clips; atmosphere goes around the window.
- Conflict: the source forbade zooming into recordings and grain on clips. video-studio's auto-zoom camera and
  `polish.md` grain win.

### What a sheet cannot show

- Fine detail: tiles are scaled down. Judge small type on the full PNG or with `--zoom`, phone legibility on
  `review-phone.jpg`.
- Smoothness: headless machines usually have no GPU. Name the heavy beats in the hand-off.
- Sound: you cannot hear takes or sync. Before the bake, word times are estimates.

Say these limits in the hand-off and ask the user to watch the moments that depend on them.

## 4. Sound craft beyond polish.md

`polish.md` holds effect placement, music ducking, the -14 LUFS target and the bed limiter. Read it first; this
section adds what it does not cover.

### Placement

- A transition between chapters or scene groups plays under the end of the last sentence: it starts no more than
  0.25 s before the previous beat ends, never in a silent gap.
- A hook that plays an output (a demo, a generated clip) starts it 0.15 s after the beat that introduces it, and the
  next beat starts as soon as the clip's sound ends.
- The voice, and every clip with sound, plays exactly as recorded: no speed change, no time-stretch, no playback rate.
  Only silent footage may run at a `speed` above 1, as video-studio's segments allow.

### Clip sound

- Generators deliver audio about 10 dB hotter than narration. Level-match each clip with sound
  (`data-has-audio="true"`) to the narration's integrated loudness before any envelope (Fish takes sat around
  -22 LUFS; measure the Qwen3-TTS wavs with `ffmpeg -i <wav> -af ebur128 -f null -`).
- Under narration, duck a clip to 0.18 while a beat is spoken and bring it back to 0.85 in the gaps.
- The footage's own sound stays in its language (a drama's Korean dialogue in the English version); the subtitles
  carry it.

### Exported mix

The source mastered speech with `acompressor=threshold=0.1:ratio=3:attack=5:release=150:knee=4`, make-up gain to
-16 LUFS and `alimiter=limit=0.79` (-2 dBFS). Conflict: `polish.md` targets about -14 LUFS with a -1.5 dB limiter, and
HyperFrames -1 dBTP. Those win; keep the compressor settings when the narration's level swings.

### Other languages

- English runs about 15 to 30% longer than Korean for the same meaning. Write the other language's beat for the room
  the scene gives it, not as a copy of the subtitle; `localize.md` allows shorter, never longer. Claims stay exact.
- A beat that leaves 0.66 s or more of air before the next is dead air (section 1): lengthen its wording naturally.
- Takes vary by about 10% between syntheses of the same text, so a re-take can fit where the first did not. Each
  re-take is a paid call: ask the user first, as `video-studio-narrate` requires.
- The source let a dubbed line start up to 0.3 s early. A variable cannot move `data-start`, so that does not apply
  here.
- Subtitles: translate meaning, not words (an idiom becomes its natural English); keep names spelled as on screen.
  `srt.py` writes narration beats only: dialogue inside a clip needs its own lines.

### Reporting

When you hand over sound, report every factor that changed it: moved beats, level changes, re-takes and why. There
is never a speed factor to report. Say what the user should listen to first: the beats with the largest change,
numbers and names. Say that the sound was measured, not heard.
