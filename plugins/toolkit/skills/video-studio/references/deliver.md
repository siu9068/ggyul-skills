# Deliverables beyond the master

The brief's `Deliverables` lists which of these the user wants. Each is made from the finished
projects at stage 10, after the user approved the primary version. File names add a suffix to the
master's: `out/<slug>-<lang>[-<ratio>][-<variant>].<ext>`.

## Overlay variables

Hook and channel variants are the same project rendered with a few variables changed. Keep each
change in a small overlay file beside the language file and merge at render time; later files win:

```bash
hf render --variables "$(jq -s add variables/ko.json variables/hook-h2.ko.json variables/ch-youtube.ko.json)" \
  --strict-variables --quality delivery --fps <storyboard fps> --output ../out/<slug>-ko-h2-youtube.mp4
```

Every overlay key must be declared in the root's `data-composition-variables` with the master's value
as its default, or `--strict-variables` rejects it. Overlays are per ratio project like the language
files. The master must render exactly as before without any overlay: an optional element (the QR, a
hook's footage) defaults to hidden, with the variable's default `""` and a valid fallback `src`, and the
scene script shows it when the hidden `data-var-text` span of that key is not empty.

## Hook variants (ads)

Ad platforms judge a video by its first 3 seconds, so test openings, not whole videos. Write two to
four hooks into the script as `h1` (the master's), `h2`, ... , each a different angle:

| Angle | Example shape |
|---|---|
| Payoff first | the result screen with its number or name, then the story |
| Question | the viewer's situation as a question ("Who's buying coffee today?") |
| Pain | the moment before the product, in the viewer's words |
| Proof | a claim from `claims.json` as the opening line |

- A hook replaces only the opening scene's copy and media, inside that scene's approved duration, so
  every cut after it keeps its beat. A hook that needs its own visual (a result screen) gets a footage
  key in the overlay, cut from the recordings like any scene.
- Every hook line is a claim when it states a fact; `claims.py` scans the overlays too (it reads every
  `variables/*.json`).
- Frame 0 shows the hook text already on screen: it is the feed thumbnail and the sound is off. Check
  frame 0 of each render for overflow: an entrance that starts scaled up (1.25) needs the text fitted to
  `width / start scale`, not to the box width.
- Render hooks for the ratio the ads run in (usually 9:16) and name them `-h<k>`. Report them with the
  angle each tests, so the user can label the ad sets.

## Channel end cards

One end card per channel: its link with tracking parameters, as a QR code and as short text.

| Destination | Link |
|---|---|
| Web page | `<url>?utm_source=<channel>&utm_medium=video&utm_campaign=<slug>&utm_content=<lang>-<variant>` |
| App Store | `https://apps.apple.com/app/id<app id>?pt=<provider token>&ct=<slug>-<channel>&mt=8` (campaign link: App Store Connect App Analytics shows installs per `ct`; `pt` is in App Analytics, Campaigns) |
| Google Play | `https://play.google.com/store/apps/details?id=<package>&referrer=utm_source%3D<channel>%26utm_campaign%3D<slug>` |

- Ask for the app id, provider token or landing URL when the project does not contain them; never
  invent one. A QR to a wrong link is worse than none.
- `utm_content` carries the language, so overlays and codes are per channel and language:
  `variables/ch-<channel>.<lang>.json`, `assets/qr/<channel>.<lang>.svg`. The master's value is `main`
  (`utm_content=ko-main`), a hook render's is its id (`ko-h2`).
- QR: `npx -y qrcode@1.5.4 -t svg -o hf/assets/qr/<channel>.<lang>.svg "<link>" < /dev/null` (without a
  terminal it otherwise waits on stdin). Bind it on the end card
  with `data-var-src="cta_qr"` and the visible text with `data-var-text="cta_link"` (a short domain or
  "Search <app name> in the App Store"; nobody types a UTM link). Keep the QR at least 240 px on the
  short side of the frame, dark on light, with a quiet margin, and on screen for 2 s or more.
- Overlay file `variables/ch-<channel>.<lang>.json` holds `cta_qr`, `cta_link` and any channel copy. A
  link or domain with digits trips `claims.py`: add the exact `cta_link` text to `allow`. Skip the
  QR for the App Store preview and for channels watched on the phone that would scan it (the link is
  in the post there); keep it for YouTube, TV, events and slides.
- Check each QR decodes to its link: `hf snapshot` takes no variables, so take the end card frame from
  the rendered mp4 (`ffmpeg -ss <t> -i <mp4> -frames:v 1 <png>`) and run `zbarimg <png>`, or open it with
  a phone at the user's review. `zbar` comes from setup's deliver group; installing it with Homebrew can
  upgrade shared libraries under ffmpeg, so run `ffmpeg -version` afterwards and `brew upgrade ffmpeg`
  if it fails to load.

## Thumbnails and posters

- 16:9 (YouTube): a frame with the product and one short line, 1280x720 JPEG under 2 MB:
  `ffmpeg -ss <t> -i out/<slug>-<lang>.mp4 -frames:v 1 -vf scale=1280:720 -q:v 2 out/<slug>-<lang>.thumb.jpg`.
  Pick `t` from the snapshots: the hero settle or the payoff, not a transition.
- 9:16 and 1:1: frame 0 is the poster in most feeds (`formats.md`); export it the same way as
  `out/<slug>-<lang>-<ratio>.poster.jpg` so the user can upload it where a cover is asked.
- App Store preview: its poster is chosen in App Store Connect (5 s by default); say which second works.

## Subtitles (narration on)

Name the narration audio elements `id="vo-<beat id>"`, then per language:
`python3 <skill>/scripts/srt.py hf/index.html narration/<lang>/timing.json out/<slug>-<lang>.srt`.
It splits long beats into two-line cues by punctuation and prints `missing_beats` when a beat has no
audio element. Upload the SRT as a caption track: platforms index it, and it is the captions for
viewers who keep the sound off where burned captions are not wanted. Narration off: no SRT; the
on-screen copy is the text.

## Loop cut (social)

A short 9:16 cut whose last frame leads straight back into the first, so autoplay repeats feel
continuous. Make it as its own scene list (6 to 15 s) in `hf-9x16/` as `loop.html`, rendered with
`--composition loop.html`:

- The last 0.5 s returns to frame 0's layout: same background, the hook text in the same place, the
  same zoom on the footage.
- Music: a bar-length section of the bed with no fade (cut both ends on a `bar` beat from `hf/assets/bgm/grid.json`).
- No end card and no CTA inside the loop; the platform's own link carries it.
- Check: `ffmpeg -i <loop.mp4> -i <loop.mp4> -filter_complex "[0]trim=end_frame=1[a];[1]reverse,trim=end_frame=1[b];[a][b]ssim" -f null -`
  prints `All:` above 0.9 when first and last frames match.
