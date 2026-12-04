---
id: opening/dataviz-landscape-open
name: Dataviz landscape open
summary: Dark-field landscape of tributary line bundles flowing into a main trunk, with fictional ID labels floating on the lines and a slow camera flyover with heavy depth of field.
use: 'Brand-level abstract opener (a "data universe" metaphor) that hands off to a bright product section or wordmark. Split with glow-flyline-moves: that card tells a connecting-line story between cards inside a section; this card is a full-frame landscape for openers only.'
duration: "5-8s (opening atmosphere section, at most once per film; demo 180f)"
energy: 2
tags: [data, camera]
---

## Intent
A brand-level opener category proven by the opening of the Linear Releases launch film: shoot the data world behind the product as a **dark-field landscape**. Tributary line bundles flow from deep in the frame into one main trunk (the metaphor "countless workflows merge into one product"). The realism comes from three things:
1. Fictional issue/task ID labels float on the lines. The demo uses video-shotcraft shot numbers + camera move names: each tributary is one shot, and they merge into one finished film. The viewer recognizes "this is the kind of thing I see every day".
2. Heavy depth of field: large out-of-focus lines pass in the foreground, labels in the midground are sharp and readable, and the background fades out. Three depth layers make flat SVG read as space.
3. A slow, steady camera flyover. This is an atmosphere section, not a show-off section; leave the sense of speed to the shots that follow.

Compliance basis for the hand-built UI: it is not a recreated scene (this image does not exist on any page), so it goes through the quality + clarity-of-expression bar in the revised core principle 1.

## Action phases
| Phase | Frame range (@30fps reference, demo 180f) | Content |
|------|------|------|
| 1 Growth | f0-70 | The main trunk draws on from near to far toward the vanishing point (36f out-cubic, with a glowing pen tip). Tributaries grow in from off-screen on both sides, staggered 4-6f, and join tangentially |
| 2 Flyover | f0-180 | The camera flies forward low along the river course + drifts sideways (overlapping the growth phase). Labels stand up with uneven stagger from f44-96; finished lines carry bright pulses flowing toward the junction |
| 3 Handoff | f104-180 | No new labels. A ball of accent-color light comes up at the vanishing point and a large title line drops in from the sky. The camera eases to a stop on a bezier, hold >=30f |

## Parameters
| Parameter | Typical value | Tuning feel |
|------|--------|----------|
| Bundle size | 8-14 tributaries into 1 trunk (demo 11, including 1 near tributary that skims past the lens) | Above ~16 lines it reads as a screensaver or tech template; the trunk must be unique (the landscape version of the single-hero principle) |
| Landscape projection | Lines are drawn on a true perspective ground plane: pinhole projection `sx = 960 + F·(X-camX)/Z'`, `sy = horizon + F·camH/Z'`, F 1100, camera height 220, horizon at 0.39 frame height | With flat SVG sideways moves you have to fake three parallax layers by hand; true projection gives near-large/far-small, parallax and convergence for free |
| Junction topology | Tributaries join the trunk tangentially on a bezier (tangent at the join = trunk tangent); the trunk's course puts the vanishing point in the right third of the frame | Perpendicular joins read as a circuit diagram instead of a river system; a centered vanishing point makes a dead composition |
| Depth of field | Layered per segment by projected depth: Z' <~1000 goes to the blur layer (blur 11px, line width x1.3), midground sharp, Z' >2600 starts fogging and fading; line width = world line width·F/Z' | Without foreground defocus it reads as a wireframe; without background fog it bunches into a bright clump on the horizon |
| Camera flyover | 950 world units forward / 180f, bezier(0.3,0.3,0.55,1): already flying at the start, decelerates to a stop at the end; plus a sideways drift -140 to 110 | Faster and it becomes a chase shot (that is crash-zoom's job); pushing forward with no sideways drift weakens the near/far shift |
| Line drawing | Each line is sampled at equal arc-length intervals and drawn segment by segment (per-segment width/opacity), **butt line caps** | Round caps on a semi-transparent line stack a ring at every joint, so the whole line reads as a string of beads |
| Sense of flow | After growth finishes, narrow bright pulses drift slowly toward the junction along the lines, visible only in mid and far depth (a near segment is very long on screen, and per-segment brightness steps read as stairs) | With no flowing element after the growth phase, the second half degrades into "route map flyover" instead of "data flow" |
| Labels | 5-9 in the midground (demo 6): accent square pin on the line + short post + monospace ID pill, perspective-scaled by 1500/Z' (clamped 0.7-1.7); draw far ones first, near ones last | **The post's world height must be far lower than the camera height.** When post height is close to camera height, every label projects onto the horizon and they crowd into one row. Check positions by projecting every frame and confirm they do not overlap at either end |
| Growth rhythm | Trunk leads at 30-40f out-cubic, each tributary staggered 3-6f | Everything growing on the same frame reads as a loading animation |
| Ending | New labels stop >=15f before the handoff frame; the camera decelerates without a hard brake; the title (kicker + two lines at 108px) rises word by word | A hard brake in an atmosphere section is a visible jolt (same origin as the glow-orb convergence ruling) |

## Known pitfalls
- Borrowed from the Linear Releases opener (evolution round #3 breakdown #7), a single sample. The parameters give ranges, not dogma; verify against real footage on first real use.
- Do not use it next to glow-flyline-moves in adjacent sections. Both cards are "glowing lines on a dark field", and back to back they read as the film only knowing one trick. When the same film needs both, put >=2 bright-field shots between them.
- Entering and leaving a dark field costs the same as the glow cards: to hand off to a bright product section, pad it with the hidden-cut family in shot-transitions. Do not hard cut between dark and bright.
- Pure white, full-brightness lines blur into a spider web. Spread brightness by layer (see the parameter table); the midground is the hero layer. Give the trunk and tributaries a 1-2px soft glow to get the "glowing line" mood; with no glow it reads as a wireframe (within the Q4 single-point light effect allowance).
- Label text must be >=18px equivalent at the target frame size, otherwise "readable" turns into decorative noise (same origin as Q6).
- Sound: lay a riser / low-frequency pad bed. Do not hit a sound for each label as it appears (batches do not sound one by one, same origin as S2). Leave the single whoosh/impact on the handoff frame to the next shot.

## Reference implementation
upstream: repos/video-shotcraft/demos/opening/dataviz-landscape-open/
(DatavizLandscapeOpen.tsx)
