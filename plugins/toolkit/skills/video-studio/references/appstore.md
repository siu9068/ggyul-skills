# App Store app preview

A separate cut made for the App Store product page, where it autoplays muted in search results and
before the screenshots. It has its own HyperFrames project, `hf-appstore/`, because Apple's rules
remove most of what the promo uses. Specs from Apple's
[app preview specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications)
and [app preview guidelines](https://developer.apple.com/app-store/app-previews/).

## Spec

| Item | Value |
|---|---|
| Size | 886x1920 portrait (1920x886 landscape) covers every current iPhone class; 1080x1920 only for 5.5" Home Button phones |
| Length | 15 to 30 s |
| Frame rate | 30 fps at most |
| Video | H.264 High profile up to level 4.0, progressive, 10 to 12 Mbps, `.mp4`, `.mov` or `.m4v` |
| Audio | stereo AAC 256 kbps, 44.1 or 48 kHz; keep a track even when silent |
| File | 500 MB at most; up to three previews per device size and language |
| Poster | frame at 5 s by default, chosen again in App Store Connect |

## Content rules

- Only footage captured from the app. No Blender phone, no device frame, no hands, no Remotion or
  Manim scenes. Copy overlays, touch hotspots (the tap ripple) and a closing frame are allowed.
- Apple recommends the native UI over zooming in: no camera plan here, the recording plays full frame.
- Muted by default: every scene carries a short line of copy, on screen long enough to read. Music and
  UI sound effects are fine; narration is optional and must be clean.
- No prices, no dates or seasonal words ("new this spring") in the copy. A date the app itself shows
  (a certificate, a history list) is app content, but it ages the preview: prefer a take or a moment
  where no date is legible.
- Disclose a login, subscription or in-app purchase in the copy or the end frame when the app cannot
  be used without it, or when the preview shows a feature that needs it. An optional purchase the
  preview never shows (ad removal) needs no line.
- Nothing the code does not back: the copy goes through `claims.py` like the promo.

## Building it

1. Storyboard: write `appstore.json` beside `storyboard.json` in the same shape, 15 to 30 s total,
   `size: [886, 1920]`, `formats: ["appstore"]`, scene ids `a01`, `a02`, ..., every scene `recording`
   (the end frame may be `hyperframes`). No beat snap: the music is cut to length with a fade. Pick the 3 to 5
   strongest moments of the promo's footage; the first 5 s carry the core action because that is the
   default poster and what autoplay shows first. Show it to the user like the promo storyboard.
2. Footage: portrait iOS recordings scale to 886x1920 almost exactly (a 6.9" capture is 1320x2868).
   Cut with the stage 8 `footage_cut.py` command plus
   `--post "scale=886:1920:force_original_aspect_ratio=increase,crop=886:1920"`, into `clips/<id>-rec-appstore.<lang>.mp4`, and add a manifest row for each with
   `"ratio": "appstore"`. Tap ripples: shift `recordings/<lang>/<flow>.taps.json` into clip time with
   `(t - in) / speed` and write `clips/<id>-rec-appstore.<lang>.taps.json`.
3. `hf init hf-appstore --non-interactive --skip-skills --resolution portrait`, then set 886 wide
   everywhere init wrote 1080: the root and every sub-composition's `data-width="886"
   data-height="1920"`, the `<meta name="viewport">` and the `html, body` width. Inside `assets/`,
   symlink the promo's `fonts/`, `sfx/` and `img/` (`ln -s ../../hf/assets/fonts fonts`), and keep
   `clips/` (copies of the appstore cuts) and `bgm/` (the promo track cut to length with a fade) as
   real folders, so nothing is written into the promo project. Copy only the copy keys it needs into its
   own `variables/<lang>.json`. Keep the promo's fonts, colours and music, and apply `hf/grade.json`
   when the promo has one.
   Copy sits where it hides no action: a band at the top or bottom over a dark scrim, chosen per scene
   from the frames, never over the control being tapped.
4. Render each language, then re-encode to the spec:
   ```bash
   hf render --variables "$(cat variables/<lang>.json)" --strict-variables --quality delivery \
     --fps 30 --output ../out/<slug>-<lang>-appstore.raw.mp4
   ffmpeg -y -i ../out/<slug>-<lang>-appstore.raw.mp4 -vf "scale=886:1920,fps=30,format=yuv420p" \
     -c:v libx264 -profile:v high -level:v 4.0 -b:v 11M -maxrate 12M -bufsize 24M \
     -c:a aac -b:a 256k -ar 48000 -ac 2 -movflags +faststart ../out/<slug>-<lang>-appstore.mp4
   ```
   A composition without audio still needs a track: add `-f lavfi -i anullsrc=r=48000:cl=stereo
   -shortest` as a second input.
5. Gate: `python3 <skill>/scripts/appstore_check.py out/<slug>-<lang>-appstore.mp4` prints `ok: true`.
   It checks size, length, fps, codec, profile, level, audio and file size; content rules are yours
   to check from the frames.
