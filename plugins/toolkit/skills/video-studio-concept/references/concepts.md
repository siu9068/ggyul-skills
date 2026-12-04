# Concepts: hooks, structures, the diversity gate, taste dials

Parts of this file (the film shapes, the "first idea, then two of other kinds" method, the default
reaches and their questions) are adapted from motionmaxxing by Tejas Makwana (Apache-2.0, see
`../licenses/motionmaxxing-LICENSE` and `../UPSTREAM`), rewritten for topic videos rather than brand
films.

A concept is one idea about the topic that predicts what happens on screen. "Premium, clear and
engaging" predicts nothing. "Every planet's day length shown as one spinning top beside the next, until
Venus barely moves" predicts the picture. Write the concept as that sentence before choosing any
pattern.

## Method

1. Write the first concept that comes to mind. It is usually the topic's first association (space:
   stars and a nebula; AI: a glowing brain; money: falling coins; security: a shield) or a list of
   facts. Keep it on the page as the thing to beat, and only promote it if it survives the tests below
   better than the others.
2. Write at least two more, each from a different angle in research.json and each a different kind of
   video (structure table below). Do not write three phrasings of one insight.
3. For each, fill the concept block (format at the end), then run the cover-the-topic-name test and
   the diversity gate. Replace any concept that fails; do not ship a failing one as the "safe" third.
4. Recommend one with a one-line reason tied to the audience, the facts and what the engines in this
   set can make well. A concept is chosen, never averaged: mixing parts is the user's call.

## Hook patterns

Write the hook in your own words from the research first; then see which pattern it is and whether the
pattern sharpens it. Starting from the pattern gives pattern-shaped hooks. Spoken hooks stay under 20
words (Korean: under about 40 characters). Never open with "In this video", "Hi everyone", "Let me
explain", "오늘은 ~에 대해 알아보겠습니다".

| id | Shape | Needs from research | Fails when |
|---|---|---|---|
| `surprising-number` | One number whose size or direction the viewer would guess wrong | A high or medium data fact with a clear owner | The number is not surprising to this audience, or needs two sentences of context |
| `myth-flip` | State the belief, then break it | An audience fact showing the belief is common, and a high fact that corrects it | The "myth" is a strawman nobody holds |
| `recency` | Something just changed; here is what it means | A dated news fact from the last few months | The event is stale by publish date, or the change is minor |
| `question` | A why or how the viewer has had without asking | A sourced audience question | The answer is one Google search away and the video has nothing beyond it |
| `contrast` | Two things side by side whose gap is the story | Two comparable facts from sources measuring the same way | The units or methods differ, so the gap is fake |
| `insider-gap` | The part everyone skips | A landscape fact showing existing videos skip it | The skipped part is skipped because it is dull |
| `in-medias-res` | Open in the middle of the event, explain after | A concrete moment: a date, a place, an action | The moment cannot be shown, only told |
| `one-case` | One person, object or day that stands for the whole | A real, specific case with a source | The case is invented or generic ("imagine a user") |
| `prediction` | Ask the viewer to guess, then show | A fact with a clear right answer | Nothing changes for the viewer after the reveal |
| `stakes` | What it costs, or what breaks, if nobody understands this | A sourced consequence (money, time, harm) | The stakes are inflated beyond the source |

Use `custom: <name>` when the research gives a hook none of these fits (a quote, an event that is
itself the hook). That is a good sign, not a gap.

## Structures

The structure is the kind of video. Three concepts use three different structures.

| id | What the video does | Fits when | Watch out |
|---|---|---|---|
| `myth-busting` | Belief, evidence against it, the corrected picture | 2+ sourced misconceptions | Sneering at the viewer; one myth stretched over the whole runtime |
| `problem-solution` | A pain the viewer has, its cause, the fix | Rich audience pain points | Becomes an ad when the fix is a product |
| `data-narrative` | A sequence of numbers that builds one argument | Several surprising data facts that connect | A stat wall; numbers with no picture of their size |
| `comparison` | Two approaches or things measured the same way | Comparable facts | Fake symmetry when one side is clearly worse |
| `timeline` | How it changed, and what turned it | Dated events across time | A list of years with no turn |
| `journey` | Follow one thing through a process from start to end (a packet, a raindrop, a law) | A process with distinct stages | Every stage gets equal weight; pick the stage that surprises |
| `analogy` | Explain through one familiar system, then show where the analogy breaks | A non-specialist audience and an abstract topic | The analogy carries the whole video and becomes wrong |
| `debate` | Two sourced positions, the evidence for each, what decides | A real, sourced disagreement | False balance against a settled consensus |
| `how-to` | Steps the viewer will do | Audience questions are how-to | Steps that need the screen to be paused |
| `story` | One real case with a beginning, a turn and an end | A sourced human or historical case | Invented detail to fill the drama |
| `held-shot` | One continuous picture that slowly changes; no cuts | The topic is one object or place with a lot to see | Needs a world worth looking at for the whole length |
| `typographic-essay` | The words are the picture and act out their meaning | The idea is one strong sentence; quotes; a voice-led piece | A centred line on a flat field is the failure |
| `montage` | Many real examples cut to a rhythm | Varied real material exists (footage, archive, data points) | Invented thumbnails; no rhythm |
| `stillness-break` | Calm, one cause breaks it, calm again but changed | The topic is a sudden event or tipping point | The break must have a visible cause |
| `transformation-chain` | A becomes B becomes C | Rarely: the topic is itself a chain of transformations | The most over-used shape; do not pick it out of habit |

`custom: <name>` is allowed here too.

## The cover-the-topic-name test

Replace the topic's name in the concept with a neighbouring subject from the same category (Saturn
with Jupiter, bees with ants, CRDTs with Raft). Read the concept again. If it still works unchanged,
it is the category's video, not this topic's: it fails. "Five surprising facts about X" fails for
every X. A pass names what only this topic has, in one line: `pass: <what only this topic has>`.

## Diversity gate

Structural (the checker enforces these):
- No two concepts share a hook pattern.
- No two concepts share a structure.
- Each concept stands on at least one fact the others do not use.

Conceptual (answer each in one line in your head before writing concepts.md):
- Each concept teaches a different insight, not the same insight under a new title.
- Strip the titles and hooks: the three are still told apart by what happens on screen.
- Swap the hooks between concepts: if nothing breaks, they are one concept.
- At least one concept takes a real risk (an unusual structure, a framing the audience will argue
  with, a held shot, a typographic essay).
- They are not "dark, light and colourful" versions of the same beat sheet.

Across videos (when the caller passed ledger rows):
- The recommended concept does not repeat the structure and hook pattern pair of any of the last three
  videos, and its signature device is not one of theirs.
- A topic the ledger already has: every concept starts from an angle those videos did not take, and the
  opening picture differs. Name in Risk what the earlier video did, so the difference is deliberate.
- Do not answer this by making the three concepts stranger; pick a different true thing about the topic.

When the gate fails, go back to research.json and start from a different angle; varying the surface
of one angle never passes.

## Anti-default checklist (run on each concept)

Any of these is fine when it is chosen for a reason you can say in one sentence about this topic. It
is a failure when it arrived by default.

- The topic's first association as the main picture (stars for space, a brain for AI, a rocket for a
  launch, coins for money, a lock for privacy).
- Near-black ground with a glow and a gold accent because dark looks expensive, not because the topic
  is dark.
- Every beat the same frame with new text in it: headline left, picture right; title then content.
- Showing everything: every fact from research gets a beat of equal weight. Pick the one true thing;
  leave the rest out on purpose.
- States instead of events: the plan says what is shown, not what happens and what it causes.
- Invented proof: numbers, quotes, charts or UI that research does not back.
- A script with illustrations: a picture under each noun, so the picture has no job of its own.
- Effects as effort: a new technique every beat.
- Text-only scenes, unless the concept is a typographic essay.
- Labels, counters and chapter numbers on screen ("01 / 05", "FACT #3").
- Minimalism as a hiding place: a small thing on an empty field for most of the runtime.
- The over-correction: a giant cropped word, a colour wipe between every beat, a dot that becomes
  the logo, everything moving all the time.

## Taste dials

Three integers from 1 to 10, each with a one-line reason tied to the audience, platform and concept.
They constrain later stages: storyboard and shot choice vary layouts by `visual_variance`, on-screen
text stays within `information_density`, and transitions and camera follow `motion_intensity`.

| Dial | 1-3 | 4-6 | 7-10 |
|---|---|---|---|
| `visual_variance` | One tight visual system; scenes share framing and grammar | Two or three scene families with a clear pattern | Beats may each take a distinct look; needs strong anchors (type, palette, sound) |
| `motion_intensity` | Calm holds, slow moves, few transitions | Clear accents and reveals on key words | Fast kinetic cutting, frequent direction changes |
| `information_density` | One idea per frame, few words | A main idea plus one supporting detail | Layered diagrams and data, longer holds to read |

Combinations that hold together:
- High motion with low density: short punchy beats, few words on screen (social, 9:16).
- Low motion with high density: stable frames, diagrams that build, long readable holds (teaching).
- High variance needs one constant: the same type family, one accent colour, or a recurring sound.

Combinations to question: high motion with high density (nothing can be read); variance under 3 for a
video over 90 s (it turns into slides); density over 6 for a muted mobile feed.

Starting points, to move with a reason: a 30-60 s social short 6 / 7 / 3; a 2-4 min explainer for a
general audience 5 / 5 / 5; a technical deep dive 3 / 3 / 7; a calm essay 3 / 2 / 3.

## concepts.md format

`<skill>/scripts/check_research.py` parses this. Keep the field names; values are free text.

```markdown
# Concepts: <topic>

## C1: <title, 3-8 words>
- Angle: a2
- Insight: <the one thing the viewer will know afterwards, one sentence>
- Hook pattern: myth-flip
- Hook: <the opening line, in the video's primary language>
- Structure: myth-busting
- Beats: <one line: the order of beats, e.g. b01 myth, b02 why people believe it, b03 the evidence, ...>
- Signature device: <one visual idea that belongs to this topic> (b03, b05)
- Grounded in: f04, f02, f07
- Cover-the-topic-name test: pass: <what only this topic has>
- Taste: visual_variance 4, motion_intensity 5, information_density 3 (<one-line reason>)
- Promise: <motion-led | footage-led | explainer with diagrams>
- Risk: <what could go wrong, and which fact is weakest>

## C2: ...
## C3: ...

## Recommendation
C2: <one line why>. First idea set aside: <the first association, one line>.
```

Exactly three `## C<n>:` sections. The signature device names one or two beat ids. Grounded ids must
exist in research.json.
