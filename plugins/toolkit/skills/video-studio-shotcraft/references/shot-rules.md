# Shot and rhythm rules

Condensed from video-shotcraft `references/aesthetic-rules.md` (Apache-2.0). Upstream wrote each rule from a
real rework with a user. Ids are kept so a report can cite them (R rhythm, Q camera and framing, S sound,
C copy, P process). A rule may be broken on purpose; name the rule and the reason in the report.

The full review of a rendered video belongs to video-studio-judge. This file covers what can be decided in
the storyboard.

## Shot fields

| Field | Values and meaning |
|---|---|
| `shot_size` | `wide` the whole layout or scene; `medium` one region or component; `close` one element with readable text; `macro` a detail (a glyph, a texture, a single number) |
| `camera` | `static`; `push` in; `pull` out; `pan` sideways; `orbit` around the subject; `track` follows a moving subject; `handheld` only per Q3 |
| `hero` | The one scene with the protagonist and its full arc (Q5). One per video, two at most in a long one |
| `purpose` | One sentence: what the viewer learns or feels here that no other scene gives (P4) |
| `subject` | The one thing the eye lands on. Neighbours never share it |
| `signature` | true on the scenes that carry brief.md's Signature device, two at most |

## Rhythm (R)

- R1 Let key information breathe. After a line, number or full grid lands, hold it still for at least 1 s
  before the cut. Spend that hold on the brand moment (the wordmark at open and close), not on ordinary
  content cards.
- R2 Speed comes from acceleration, not from a fast constant speed. Fly-ins and scrolls use non-linear
  easing and uneven stagger; linear motion reads as a cheap slide deck. A batch of similar elements enters
  faster and faster, ideally on a physical metaphor (dealing cards), and the full board rests 0.5 s.
- R3 Slower beats faster. The opening subject's arc (focus, push in, lift, return) takes at least 3 s;
  simulated typing, filtering and clicking run at human speed so a viewer could follow along. Budget the
  hold frames first. Upstream got six separate "slow it down" notes and never one "too slow".
- R4 Beat sync controls timing, not size. Hits on the whole frame or the camera (a scale pump, shake,
  flash or negative frame) count as big slams: at most three per video, each on one of the strongest hits,
  at least 16 beats apart. A beat pump runs at most 4 beats, once. Every other beat moves only the
  protagonist element. One card used once counts as one slam even if it flashes three times inside.
- R5 Music never outruns reading. A content change (a new line, card, screen or list item) lands on a bar
  and only after the viewer has had the reading time of what is on screen (video-studio `handoff.md`
  "storyboard.json"); a shot that carries new information lasts at least 1 s. A per-beat card (a `rhythm/`
  card that steps on every beat) steps every second beat or every bar when its items are more than one
  word, and runs once per film. A textless sub-second montage is the one exception: at most 2 s, once.

## Camera, framing and texture (Q)

- Q2 UI textures inside 3D are rasterized at 2 to 4 times their display size and scaled down. Blurry text
  in 3D is a resolution problem first, never a depth-of-field one.
- Q3 Keep the camera steady. No handheld shake on bright UI videos; a tiny amount only on dark,
  documentary-feel scenes, checked on rendered frames.
- Q4 Glints and light sweeps: never on every element. One per scene at most, given to the protagonist,
  clipped to its corner radius.
- Q5 Open on one protagonist with a complete arc (start, carry, land). A group of elements dancing cannot
  carry a first impression.
- Q6 The camera serves reading. Information-dense scenes (lists, stacks, tables) face the camera; a card
  with text is shot from the side at eye level, not from steeply above or below. Decide tilt per scene
  with a reason, never as a global style.
- Q7 Object close-ups get the full treatment: a side angle, a visible height or thickness, an orbit, and a
  dark material background that contrasts with the main scene, then a pull-back into the main scene.
- Q8 When the close is the payoff of a multi-point video, make it a "launch group photo": one
  representative of each point flies in around the wordmark, at the energy peak. First drafts of that close
  are almost always too timid. A logo or call-to-action close sits below the peak (energy-arc.md).
- Q9 A fly-in ends in a real slot of the layout, never floating above it.
- Q11 Text meant to be read has a minimum effective height on the final frame: captions at least 5.2% of
  frame height (56 px at 1080p, 60 px preferred), supporting text at least 3% (32 px). Effective height is
  font size times every ancestor scale times perspective (cos of the y rotation). Text is either texture
  (visibly blurred or dimmed) or meant to be read; nothing in between. The closing URL or call to action is
  the last line that should be small.

## Copy (C)

- C1 Rewrite on-screen copy once the picture is locked. With narration off, no animation runs longer than
  3 s without a caption, except the clean brand close.
- C2 Lines name the concrete thing and its gain, not a metaphor. Put a lead-in title card before the most
  important point.

## Process (P)

- P4 List every point the video must make and map each to a scene before choosing cards. One technique
  (fly-in, stack, page flip) stars once per video. Cut any scene that gives no new information and any
  repeated line.

## Card fidelity

When a scene uses a card, keep its action grammar, its key timings, its easing relations and its mask
timing; adapt the subject, copy, colours and layout to this video. Parameters a card marks as a known pitfall
or a hard limit are never lowered.
