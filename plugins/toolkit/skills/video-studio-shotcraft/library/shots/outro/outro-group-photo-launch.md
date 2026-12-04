---
id: outro/outro-group-photo-launch
name: "Outro group photo launch"
summary: "Elements from the whole film fly in from every direction to surround the wordmark for a group photo; a crane-down camera, stage light, and gold dust turn it into a launch-event close."
use: "Outro or brand close; a \"family photo\" final shot for a multi-feature product."
duration: "about 4.8s (145f)"
energy: 5
tags: [outro, logo, wordmark, group-shot, crane, particles, launch]
---

## Intent
Call back one representative element from each feature the viewer has seen for a group photo, with the wordmark making the final entrance. The last thing the viewer remembers before leaving is "these things belong to the same product". The spec must be launch-event grade: push energy to the highest point of the film.

## Motion essentials
- 9 page elements (nav / cards / content bars / search box / stats bar / doc header) fly in from all four sides with rotation. During flight they get directional motion blur by speed; on landing they press down (contact shadow tightens + 1.5% light squash, no per-element glow, Q4).
- Wordmark (demo: video-shotcraft mark + wordmark, eyebrow is the brand short line) enters letter by letter with letterpress; all the elements "step back" to give the lead room; a rule grows and extension lines shoot out.
- Crane move: the whole group-photo layer rotateX 4 to 0 degrees + scale drops down, then a slow push-in.
- Launch-event atmosphere set: a light band sweeps at the start, stage light behind the wordmark, gold dust drifting up.
- Background pages blur into depth of field.

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| element fly-in | 9 element cues, one every 3f starting at 4, each flies 12f; start offset ±360-500px; render order = cue order, later arrivals stack on top | Every feature already shown needs a representative element (Q8 self-check item); viewers notice whichever is missing |
| fly-in easing | bezier(0.34,1.4,0.44,1) | A code comment names the lesson: the old bezier(0.25,0.9,0.3,1) "never crossed 1" and had no real overshoot. For a bounce on landing, y1 must be >1 |
| flight pose | in flight rot x2 to settled rot (within ±5 degrees), scale x1.12 to 1; directional motion blur by screen speed (0.3 x px/frame, capped at 22); on landing at cue+9 to 16f contact shadow tightens + 1.5% light squash | Keep settled angles within ±5 degrees: the group photo should be tidy but not rigid |
| step back | when the wordmark enters at 42-50f, all elements opacity -12%, saturate -8% | When the lead enters, the supporting cast must give way; otherwise the wordmark cannot hold its own against 9 elements |
| crane move | `perspective(1400px) rotateX(4°→0) scale(1.06→1)` drops over the first 40f, then a slow push +0.035 (in-out from zero velocity starting at 36f, so it joins the crane without a jolt) | This small crane amplitude (4 degrees) already reads as "camera settling"; larger may cause dizziness (inferred) |
| atmosphere set | light band 2-14f (600px wide overlay, peak opacity 0.12); stage light 42 to 50 to 58f, 0 to 0.5 to 0.25; gold dust 20 specks 2.4-4.2px with warm halo, opacity 0.35-0.7 with slight twinkle + 6 out-of-focus foreground bokeh spots, all parameters derived deterministically from index | Particle and light parameters must be derived deterministically (hard rule: renders must be reproducible); more than 30 gold dust specks starts to look like snow (inferred) |
| wordmark | demo is the video-shotcraft mark + all-lowercase wordmark (brand font 118px): mark presses first at 38f, letters delay=42+i*1.8, 8f, same letterpress; rule grows 58 to 70f, 190px extension lines at both ends shoot out over 8f and fade over 6f; tracking breathes at 62-66f; background pages blur 0 to 14 within 24f; after settling, sign-off hold 30f | Wordmark settled hold is a full 1 second (R1 decision); no explanatory caption in the outro to keep it clean (C1 exception) |

## Sound
Fixed three-beat pattern: riser-cine leads into the assembly (pinned at f945 in the template film), then impact-deep-whoosh pinned on the wordmark stamp (f980, vol 0.55, the film's peak), then sparkle on the rule (f1005). This is the only section pattern never changed after the template film was finalized (S2; see sound-design 4.3).

## Known pitfalls
- The first draft of the close is almost always too conservative (Q8: quiet signature, then group photo, then launch event, three levels of escalation). Start from the "feels like a product launch" spec with full crane / stage light / particles.
- Structure before effects: get the "fly in from all sides for a group photo" structure first, then escalate the atmosphere. Piling on effects directly leaves no skeleton.
- Dedupe the outro tagline against the copy under the wordmark (P4 dedupe ruling): a given line appears only once in the whole film.

## Reference implementation
upstream: repos/video-shotcraft/demos/outro/outro-group-photo-launch/OutroGroupPhotoLaunch.tsx (originally template/src/aifl/live/SceneOutroLive.tsx; for the 30f sign-off hold duration see the template/src/aifl/Main.tsx timeline)
