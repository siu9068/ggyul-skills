---
name: video-studio-concept
description: >-
  Turns any topic into a video's pre-production decisions: sourced research, three concepts, the chosen angle and look.
  Web research in batches (existing videos, dated data, audience questions and myths, primary sources) into research.json, every fact with an https URL and a date. concepts.md holds three concepts of different kinds, each with hook pattern, structure, signature device, grounding facts and a cover-the-topic-name test. Then fills brief.md (Angle, Structure, Taste dials, Signature device, Promise, beat buys) and adds url-sourced claims.
  Use when a video needs its own idea and look before the script: "이 주제로 영상 기획해줘", "블랙홀 설명 영상 컨셉 3개 뽑아줘", "research this topic for a video", "give me three video concepts about CRDTs".
  A whole video request goes through video-studio, which calls this before the script. Not for writing the script itself (technical-video-script), choosing shots per scene (video-studio-shotcraft), or capturing a brand from a URL (video-studio does that).
allowed-tools: WebSearch, WebFetch, Read, Write, Edit, Glob, Grep, Bash
---

# video-studio-concept

Each video gets its own idea before anyone writes a line of script. This worker researches the topic on
the web, keeps only facts it can point to, proposes three concepts that differ in kind, and writes the
chosen one into `brief.md` so the script, storyboard and shot stages build on a decision instead of a
template. The topic can be anything: a science question, a history, a technology, a law. It does not
have to be the user's repo.

`<skill>` is this SKILL.md's directory. Every other path is relative to `videos/<slug>/` in the user's
project. The only side effect is reading the web (WebSearch, WebFetch); nothing is installed, bought or
posted, so no confirmation is needed before searching.

Read [references/handoff.md of video-studio](../video-studio/references/handoff.md) for the `brief.md`,
`research.json` and `claims.json` contracts. This worker's own references:

| File | Read at |
|---|---|
| [references/research.md](references/research.md) | Step 1: query batches, fact rules, credibility |
| [references/concepts.md](references/concepts.md) | Step 2: hook patterns, structures, diversity gate, anti-default checklist, taste dials, concepts.md format |
| [references/direction.md](references/direction.md) | Steps 3-4: promise, signature device, beat buys, the brief.md block, claims |

## Inputs

From video-studio (stage 1, after the brief questions): the slug, `brief.md` with Subject, Purpose,
Audience, Length, Formats, Languages, Tone, Narration and Brand filled, and who picks the concept:
`user` (default: the orchestrator shows concepts.md and waits) or `worker` (the user said to skip the
question; this worker picks and the orchestrator still shows the pick). Also the last three rows of
`videos/ledger.md` when earlier videos exist (structure, hook, protagonist and situation, look).

- Subject `topic`: run every step.
- Subject `project` (the user wants a less standard promo): research the landscape, audience and
  category only. Facts about the product itself are claimed from code at video-studio stage 3, not
  here. Skip step 4 unless a beat states a web fact.

Standalone (the user asks only for concepts or research on a topic): write the brief.md headings this
worker needs from the request, ask in one message only for what it leaves out (audience, length,
language), or default to a general audience, 60 s, 16:9 and the user's language, and say so. Use
`videos/<slug>/` in the current directory.

The brand is not this worker's job: colours, fonts and logo come from `brief.md`. Do not fetch a brand
site.

## 1. Research

Follow [references/research.md](references/research.md): scope in one line each, then the query
batches, each batch as parallel WebSearch calls in one message, 10 to 25 searches in total. Open every
page a fact comes from with WebFetch, find the sentence that supports it and copy it verbatim into the
fact's `quote`. A fact with no https URL, no date or no quote is dropped.

Write `research.json` with 8 to 15 facts (at least 5) and 3 to 5 angles, then:

```bash
python3 <skill>/scripts/check_research.py videos/<slug>
```

Fix every `FAIL` line before going on. A topic too new or too niche for 5 sourced facts is a finding:
tell the orchestrator, and lean the concepts on audience questions and an analogy instead of numbers.

## 2. Three concepts

Follow [references/concepts.md](references/concepts.md): write the first idea, put it aside, write
three concepts from different angles, each a different structure with a different hook pattern, one
signature device in at most two beats, the facts it stands on, taste dials with reasons, a promise and
the cover-the-topic-name test. Run the diversity gate and the anti-default checklist; replace a concept
that fails rather than keeping it as filler. End with a Recommendation section.

Write `concepts.md` in the format at the end of that reference, in the user's language, and run the
checker again. It must print `check_research: OK (... 3 concepts)`.

## 3. Pick and write the brief

The user approves the concept before the script stage. With `user` picking, return concepts.md and
your recommendation to the orchestrator, which shows it and waits; then come back with the pick (one
concept, or a mix the user names). With `worker` picking, take the recommendation and say so in the
report; the orchestrator still shows it and the user may change it.

For the picked concept, write the block in [references/direction.md](references/direction.md) into
`brief.md`: Angle, Structure, Taste, Signature device, Promise, Beat buys. Edit only those headings.
Beat buys has one line per planned beat (one beat per 3 to 7 s of the brief's Length), each with role,
importance and "this beat buys: ..."; at most a quarter at importance 3; the signature device's beats
are among them; a beat that states a fact ends with its id.

When the user picks another concept later, rewrite the same headings and redo step 4. The research
stays.

## 4. Claims

Every fact a beat states becomes a claim in `claims.json` as
[references/direction.md](references/direction.md) "Claims from facts" says: id `c` plus the fact id,
`"source": "url:<the fact's url>"`, `evidence` a substring of the fact's `quote`, on-screen `text` per
language. Keep claims already in the file. Only high and medium facts become claims. Then check the
sources from `videos/<slug>/`:

```bash
python3 <skill>/../video-studio/scripts/claims.py .
```

## 5. Report

```
video-studio-concept: OK | FAIL <reason>
research: <n> facts (<high>/<medium>/<low>), <n> angles, <n> searches   check: <checker line>
concepts: C1 <structure>/<hook pattern>, C2 ..., C3 ...   recommended: C<n> <one line>
picked: C<n> | mix <what from where> | waiting for the user
brief.md: Angle, Structure, Taste <v>/<m>/<d>, Signature device (<beats>), Promise <type>, Beat buys <n>
claims: <n> url claims added (<ids>)   claims.py: <result>
```

`FAIL` names the step and the last error line. Before the pick, the report stops at `concepts:` and
`picked: waiting for the user`.

## Error recovery

| Symptom | Fix |
|---|---|
| WebFetch blocked or empty page | Try the page's primary source, an archived copy, or another source for the same statement; never keep the fact on the snippet alone |
| `all facts come from one site` | Run batch 3 and 5 again for independent sources |
| `two concepts share a structure` or `hook pattern` | Rebuild the weaker concept from a different angle; do not just rename its structure |
| `grounded only in facts the other concepts use` | The concept repeats another's insight; start it from an unused angle |
| `cover-the-topic-name test does not pass` | The concept is the category's video; find what only this topic has (research batch 4 and 6) |
| `claims.py`: url not in research.json | The claim's url differs from the fact's url by a character; copy it exactly |
| `quote missing` (a research.json from before quotes) | WebFetch each fact's url again and copy the sentence into `quote`; drop a fact whose page no longer says it |
| `text has <n> but the quote does not` | The paraphrase drifted from the page: fix `text` or widen `quote`; a real conversion gets a `derived` note |
| `claims.py`: evidence not in research fact quote | Make `evidence` a literal substring of the fact's `quote`, not of its `text` |
| `claims.py`: research fact has no quote | Add the quotes as above, then run `check_research.py` |
