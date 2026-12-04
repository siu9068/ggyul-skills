# Aspect ratio versions

The brief's `Formats` lists them, primary first (`16:9`, `9:16`, `1:1`). A version in another ratio is
recomposed, not cropped: cropping 16:9 to 9:16 throws away three quarters of the frame. Timing,
scenes, variables and claims are shared; layout is per ratio.

| Ratio | Size | Project | Output |
|---|---|---|---|
| 16:9 | 1920x1080 | `hf/` | `out/<slug>-<lang>.mp4` |
| 9:16 | 1080x1920 | `hf-9x16/` | `out/<slug>-<lang>-9x16.mp4` |
| 1:1 | 1080x1080 | `hf-1x1/` | `out/<slug>-<lang>-1x1.mp4` |

## Building a second ratio

1. Finish and check the primary project first. Then copy it to `hf-<ratio>/` (without `node_modules`
   and render output), set the root and every sub-composition's `data-width` and `data-height`, and
   re-lay out each scene for the new canvas. HyperFrames' `types/vertical.md` holds the rules for 9:16:
   the platform UI safe band, larger type, a stacked single subject, faster pacing within the shared
   scene durations.
2. Share media: point `assets/` of the new project at the same files (a relative symlink
   `ln -s ../hf/assets assets`) so a fix to a clip lands in every ratio.
3. Copy `variables/` too, then point its media keys at the ratio's own clips (`s02-phone-9x16.ko.webm`).
   Text keys stay identical across ratios; when a string changes, change it in every ratio's file.
4. Run `hf check --json` on each project; each ratio passes its own gate.

## Footage per ratio

- Portrait app footage (iOS, Android) in 9:16: a screen card whose box has the clip's own aspect
  ratio, so the whole screen shows. Current phones record taller than 9:16 (1320x2868 is 0.46, the
  canvas 0.5625), so full-bleed footage with `object-fit: cover` loses about 9 % at the top and 9 % at
  the bottom: the title bar and the bottom buttons, often what the scene is about. Size the card by
  height and take its width from the clip (`width = height * clip_w / clip_h`): top edge at 168 px and
  about 1100 to 1180 px tall (about 505 to 545 px wide at 0.46) ends the screen's content above
  1330 px (at 1180 only the home indicator, the last 3.5 % of the screen, crosses it); take the low
  end for ads, which reserve more at the bottom. Copy goes in the side space when it fits, else as a
  sticker on the card's left or right edge where the screen shows nothing the scene is about, never
  over the top bar or bottom buttons; below 1330 px stays texture or the scene background
  (`vertical.md`). A detail too small at that size gets a camera push inside the card (`--max-zoom`),
  never a card that overflows the canvas. The push may crop the card while it holds on the detail, but the scene starts
  and ends on the whole screen.
- Any footage box whose aspect ratio differs from its clip's by more than 2 % crops under
  `object-fit: cover`. Check each `<video>` box against its clip (`ffprobe` width and height) before
  rendering a ratio; a take from another device (Android 1080x2400 is 0.45) can need its own box.
- Portrait app footage in 16:9: a rounded screen card (or a flat device frame) at about 80 to 90 % of
  frame height on one side, the copy on the other side. Never stretch it or fill the sides with a
  blurred copy of itself.
- Landscape web footage in 9:16: keep it full width in the middle band and add a zoomed inset driven by
  the camera plan's focus (`camera_plan.cjs` keys), or cut to a crop that follows the focus only when
  the zoom stays at or below the camera plan's `max_zoom`. Never centre-crop.
- Blender shots render once per ratio (`--res 1080x1920`). In 9:16 the phone and every word must sit in
  the 168 to 1330 px band: with a headline above it, `--end-fill` about 0.45 to 0.5; alone, about 0.6.
  Leave the space below 1330 px to texture or decoration, never to the subject.
- Remotion clips render once per ratio with the composition size changed.

## The first frame

In 9:16 and 1:1, frame 0 is the thumbnail in most feeds and the sound is often off: open on the payoff
or the hook line already on screen, never on a logo or black.
