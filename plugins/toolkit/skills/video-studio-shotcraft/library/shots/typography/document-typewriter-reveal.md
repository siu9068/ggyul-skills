---
id: typography/document-typewriter-reveal
name: "Document Typewriter Reveal"
summary: "A full page of real typeset document in a window floating in a dark field \"writes\" itself behind a cursor, the sidebar follows, history entries drop into a track one by one, and the camera pulls back from an angled title close-up to the full window."
use: "Feature shots for documents, reports or notes; the beat with the highest information density."
duration: "150f (about 5s, including the history-list-stack tail and the tagline hold)"
energy: 2
tags: [document, typewriter, ui-entrance, camera-pullback, sidebar]
---

> Energy: the highest information density, so the rhythm stays steady to let viewers read.

## Intent
Viewers will read every word on screen, so the whole persuasive force of this shot is "the document is real". Typewriter-style writing turns a static page into "a document being written", and the sidebar history entries dropping in add the time depth of "continuous output".

## Motion essentials
- Content blocks are written in pairs on a beat: a page-colored mask anchored right narrows left to right, and an accent-color caret rides the reveal edge
- Person @-mentions grow an accent-color background after the wipe finishes
- The left and right columns enter as background-color patches are pulled away top to bottom; an accent-color thin line on the inner edge grows with the reveal and then fades
- Tail (history-list-stack): 6 history entries drop one by one from above into the sidebar track, each landing with one pop
- The camera pulls from an angled title close-up to the full window (both columns must be in frame), then tilts slightly down and moves up to leave room at the bottom for a tagline line, with only a very slow push-in; the page is an app window floating in a dark field (rounded corners, bright edge, backlight, long drop shadow) and does not fill the screen

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Writing beat | 20 blocks in pairs, pair g cue = 8 + g·4.4, each block wipes 9f, last pair finishes ~57f (before the full-window settle at 64f) | Writing block by block blows the budget. "Blocks × beat must fit the budget first" is the core arithmetic of this card; calculate before writing |
| Writing technique | background mask width 100% to 0, bezier(0.4,0,0.6,1), mask color sampled from the textured paper, extra coverage on the right (title 120px: measured block width is shorter than the actual bold glyph width, otherwise trailing words leak); accent caret 3px (aurora violet one shade darker + same-color soft glow) follows only the newest block, rides only within the actual text width, fades out 2f after writing; 8f before the first block starts, the pen tip blinks on standby at the start of the title | Multiple carets at once give the trick away immediately; there is always only one "pen tip" |
| li bullet | mask covers an extra 28px to the left (::marker sits ~22px left of the text) | Without the extra coverage the bullet shows early; every typographic detail baked into the screenshot texture needs this kind of check |
| @-mention | from 4f after the wipe finishes, accent background grows over 8f (aurora violet 0.4), `mix-blend-mode: multiply` (the background sits above the textured text, and normal blending would wash out the name); skip non-person headings | Highlighting after writing reads as "the key point gets marked"; same-frame appearance reads as a decal |
| Column entrance | left column cue 54 / right column cue 62, background patch pulled away top to bottom over 10f + inner-edge 2px accent line grows with the reveal, fades over 24f | Columns are offset from the body's beat; entering together they fight for attention |
| History entries drop | 6 entries, cue = 66 + i·5 (after the sidebar wipe completes at 64f), each drops in 9f; start −48px, bezier(0.2,1.15,0.3,1) light bounce, airborne shadow `0 12·air px 24·air px` | Entry geometry sits right below the entries already baked into the texture, with line height aligned; DOM-redrawn entries must align strictly with the live entries in the texture |
| Stage | aurora dark field: an accent-color backlight ring behind the window (page space translateZ −40, follows the window perspective), 0 0 0 1.5px bright edge around + 70px long drop shadow, a highlight along the top edge; closing tagline 84px in two parts (second part in accent color), left-aligned to the window's left edge | Warm white paper in a cool dark field looks like a lamp; stage and window must share one light direction, and the backlight must not overpower the paper |
| Camera | custom 3D window camera (layout-level CSS zoom, Q2), unfolded per frame by a monotone cubic Hermite spline: f0 zoom 1.42 / rotY −18° / rotX 8° (window top-left corner and stage light enter frame together), f26 1.24, f64 full window 0.86, f104 0.74 + rotX 9° + move up 78px (bottom given to the tagline), f150 0.746 | Opening too close (>1.6x) leaves only paper on screen, with neither the dark field nor the window edge visible, so it reads as a flat full-screen page; at full window both columns must be in frame (Q10) |

## Sound
Pin keyboard.mp3 over the writing section, trimmed to ~50f (8 to 57f) to cover it (foley exactly as long as the action, S4); the 6 history entries get 6 pops, one every 5f, volume stepping down 0.40 to 0.25 as distance falloff (S2).

## Known pitfalls
- Mock content must be publication grade: the product's native typesetting, text filling the page, sidebar fully in frame (Q10). A "decal + tagline" level lazy document forces a full reshoot
- Data compliance: real names of customers or members must never appear in mock content (Q1)
- When the source page is a live data source (collaborative docs), a full re-capture wipes out finalized textures; use an incremental script that refreshes only a single page and key
- The accent color examples (caret, @-mention, inner-edge line) are amber in the template film; when adapting to a new brand switch them all to the target brand's accent color

## Reference implementation
upstream: repos/video-shotcraft/demos/ui-entrance/document-typewriter-reveal/DocumentTypewriterReveal.tsx (originally template/src/aifl/live/SceneWbr.tsx; the typing sound effect is in the SFX table in template/src/aifl/Main.tsx; in the template film this shot carries a weekly report document scene)
