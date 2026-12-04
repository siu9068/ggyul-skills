# Direction: promise, signature device, beat buys, the brief.md block

The beat-buys method and the importance budget below are adapted from motionmaxxing by Tejas Makwana
(Apache-2.0, see `../licenses/motionmaxxing-LICENSE` and `../UPSTREAM`).

## Promise

The promise names what kind of video this is, so a later stage that runs short on time cannot quietly
turn it into something cheaper. It is locked when the user approves the concept. A stage that cannot
keep it stops and asks the user; it never swaps in stills or text cards on its own.

| Promise | The video is | Later stages may not |
|---|---|---|
| `motion-led` | Built from moving picture: animation, 3D, simulation, kinetic type. A still with a slow zoom does not count as motion | Replace a planned motion scene with a still image, a Ken Burns pan or a text card |
| `footage-led` | Carried by real footage: recordings, stock or archive clips. Graphics fill gaps and label | Replace footage with illustration or a description of the footage |
| `explainer with diagrams` | Carried by diagrams and data that build on screen in step with the narration. Clarity before spectacle | Replace a building diagram with a static chart or a bullet list; drop the diagram for a talking line |

Write it as one line: the type, then the one sentence of what that means for this video.
`Promise: motion-led: the orbit and ring-collision scenes are simulated, never stills.`

Pick the promise from the concept and from what this set can make: video-studio-motion and HyperFrames
for motion, video-studio-blender and the 3D and isometric engines for objects and places, Manim for
maths, stock for real-world footage. A topic with no footage available cannot promise footage-led.

## Signature device

One visual idea that belongs to this topic and to no other, used in one or at most two beats, usually
the peak (about 60-75% of the way in). Examples of the form: the rings drawn as a vinyl groove that
the needle reads as a timeline of their age; a vote shown as bees physically crowding a doorway until
it overflows.

Rules:
- It is an idea, not a style: "warm palette" or "glassmorphism" is not a device.
- It is scarce. A device in every scene becomes the template of the video, and every scene turns into
  the same composition with new text. Other beats get their own primary subject.
- Remove-test: take the device out of a beat that uses it. If the beat still works, the device was
  filler there; move it or drop it.
- It passes the cover-the-topic-name test on its own.
- It names the beat ids it lives in, so the storyboard and video-studio-shotcraft can find it.

## Beat buys

Every planned beat gets one sentence: what the viewer believes, feels or can do after it that they
could not before. This goes to the script stage as the job of each beat; the script writer fills the
words, the beat keeps its job.

Format, one line per beat, ids `b01`, `b02`, ... in order (the script's beat sheet uses the same ids):

```
- b01 hook, 3: this beat buys: the viewer doubts that the rings are as old as Saturn.
- b02 context, 1: this beat buys: the viewer knows the rings are ice, and ice darkens with dust over time.
- b03 proof, 2: this beat buys: the viewer sees Cassini weigh the rings, so the age is measured, not guessed.
```

Fields: beat id, role (`hook`, `context`, `turn`, `proof`, `peak`, `close`), importance 1-3, then
the sentence.

Rules:
- Name a change in the viewer, never an effect. "Buys visual interest" and "buys a smooth transition"
  are rejected. "Buys the moment the viewer realises ..." is the form.
- One belief per beat. A sentence that needs "and" is two beats, or one half goes.
- Delete-test: if removing the beat loses no belief, remove it.
- Two beats with the same purchase are merged, or the second escalates (a closer look, a bigger
  number, the consequence).
- Importance: 1 connective, quick and small; 2 supporting; 3 the point, given scale, time and sound.
  At most a quarter of the beats are 3, and the signature device sits in one of them.
- One beat per 3 to 7 s of runtime: about 6 beats for 30 s, 12 for 60 s, 20 to 30 for 2 to 4 min.
  Longer videos add beats, never longer beats.
- The strongest beat sits at about 60-75% of the runtime; the close is shorter and quieter than it.
- A beat that states a fact names the fact id at the end: `(f03)`. Those facts become claims.

## The brief.md block

Edit only these headings in `brief.md`; every other heading belongs to video-studio. Add a heading that
is missing, replace one that holds `(default)` or an older pick.

```markdown
## Angle
<the concept title>: <the insight, one sentence>. (concepts.md C2, angle a2)

## Structure
<structure id>, hook pattern <id>. Hook: "<the hook line>"

## Taste
- visual_variance: 4 (<reason>)
- motion_intensity: 5 (<reason>)
- information_density: 3 (<reason>)

## Signature device
<the device, one sentence> (b05, b07)

## Promise
<type>: <one sentence for this video>

## Beat buys
- b01 hook, 3: this beat buys: ...
- b02 ...
```

A user mix ("C1's hook with C3's look") is written the same way, with the sources named in Angle:
`(hook from C1, structure and device from C3)`. Run the cover-the-topic-name test and the importance
budget again on the mix.

## Claims from facts

Every fact a beat states on screen or in narration becomes a claim in `claims.json` (create it when
missing; keep every claim already there):

```json
{"id": "cf03", "text": {"ko": "1천만~1억 년", "en": "10 to 100 million years"},
 "source": "url:https://example.org/cassini-ring-mass", "evidence": "10 to 100 million years old",
 "note": "f03, high, 2023-12-14"}
```

- `id` is `c` plus the fact id, so a re-run replaces its own claims and never collides with claims the
  script stage writes from code (`c01`, ...).
- `source` is `url:` plus the fact's `url` exactly.
- `evidence` is a substring of the fact's `quote`, the sentence copied from the page, never of its
  `text`; video-studio's `claims.py` checks offline that a research.json fact with that url has a
  quote that contains it.
- `text` holds the on-screen wording per language in the brief's Languages. Rounding or rewording
  may not change the meaning: "about 100 million" for "10 to 100 million" is a different claim.
- Only high and medium facts become claims. A beat that needs a low fact is rewritten or loses the
  statement.
