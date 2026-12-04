---
name: video-studio-stock
description: >-
  Finds, ranks and fits free stock footage or stills for video scenes that cannot be screen-recorded: space, nature, history, cities.
  Searches open sources (Wikimedia Commons, NASA Image and Video Library, Internet Archive, Openverse, plus Pexels and Pixabay when their API keys are set), keeps only reuse-safe licenses (public domain, CC0, CC BY, CC BY-SA flagged as share-alike, Pexels, Pixabay), picks a candidate from thumbnails, then cuts, scales and crops it to the storyboard fps, size and duration (a still gets a slow Ken Burns push) and writes per-clip credits for the video description.
  Use when a scene needs real-world footage or a photo: "토성 고리 실사 영상 넣어줘", "이 장면에 도시 야경 스톡 영상 찾아줘", "아폴로 착륙 자료화면 필요해", "무료 자료 영상으로 채워줘", "find public domain footage of a rocket launch for scene 4".
  A whole video request goes through video-studio, which calls this per stock scene. Recording the user's own app is video-studio-record. Any music is video-studio's music stage. Free sound effects are video-studio-shotcraft.
allowed-tools: Bash, Read, Write, Edit, Glob
---

# video-studio-stock

Some scenes show things nobody can screen-record: Saturn's rings, a glacier, a 1960s launch, a city at
night. This skill finds real footage or a photo for such a scene in open archives, keeps only files
whose license allows reuse in a published video, picks one, and turns it into a clip with the
storyboard's fps, size and duration. Every pick leaves a credit line for the video description.

`S=<skill>/scripts/stock.py`, where `<skill>` is this SKILL.md's directory. It is stdlib Python 3.9+
plus `ffmpeg` and `ffprobe`. Run every command from `videos/<slug>/`; all paths are relative to it.

```
videos/<slug>/
  stock/<id>/candidates.json      search results, merged across searches
  stock/<id>/thumbs/<cand>.jpg    one thumbnail per candidate, for ranking
  stock/<id>/rank.json            {"pick", "why"} from the ranking call
  stock/<id>/source-<cand>.<ext>  the downloaded original
  stock/<id>/pick.json            the chosen candidate, its resolved URL and the fit plan
  stock/credits.json, CREDITS.md  every pick, for the description
  clips/<id>-stock[-<ratio>].mp4  the fitted clip (h264, no audio)
```

## Inputs

From video-studio, per scene with `"engine": "stock"`: the scene `id`, `intent`, `duration`, the
storyboard `fps` and `size`, the ratio when it renders a second format, `shot.subject` and
`shot.shot_size` when present, and `inputs.stock` when the storyboard has it:
`{"query": "saturn rings", "kind": "video", "start": 12.0}`. Also whether the user already approved
stock downloads for this video. Standalone, ask for the subject, duration and size (default 5 s,
1920x1080, 30 fps).

## Steps

### 1. Write the queries

One to three short English queries for the subject (archives index English titles), from the most
literal to the broader: `saturn rings`, `cassini saturn`, `saturn`. Archive titles are factual, so name
the thing, not the mood ("aurora borealis", not "magical night sky"). Use `--kind video` first; fall back
to `--kind image` when no footage fits, or when the scene holds still on one subject anyway.

### 2. Search

```bash
python3 $S search --query "saturn rings" --kind video --sources wikimedia,nasa,archive --limit 6 \
  --out stock/s03/candidates.json
python3 $S search --query "saturn rings" --kind image --sources wikimedia,nasa,openverse --limit 4 \
  --out stock/s03/candidates.json
```

Searches into the same file merge. `--sources` defaults to all; Pexels and Pixabay are skipped with a
note unless `PEXELS_API_KEY` or `PIXABAY_API_KEY` is set. Archive is video only, Openverse is image
only. Each source prints how many it kept and how many it dropped for license. The license rules, the
fields of a candidate and each source's quirks are in [references/sources.md](references/sources.md).

Search only reads metadata. Zero results: broaden the query or add a source before changing kind.

### 3. Confirmation gate

Downloads start at the next step. Unless the caller passed that the user already approved stock
downloads, stop and show:

```
Stock for s03 (3.0 s, 1280x720, 30 fps): 17 candidates
by source: wikimedia 7, nasa 7, openverse 3
by license: Public domain 14, CC BY 2.0 3
Next: download 17 thumbnails, rank them with a headless claude -p call (reads the thumbnails only),
then download the one pick (NASA videos are up to about 200 MB) and write clips/s03-stock.mp4.
Proceed?
```

Wait for yes. If the user rules out a license type or a source, re-run the search without it.

### 4. Thumbnails and ranking

```bash
python3 $S thumbs --candidates stock/s03/candidates.json
python3 $S rank --candidates stock/s03/candidates.json --size 1280x720 \
  --intent "wide establishing shot of Saturn and its rings, calm"
```

`rank` runs `claude -p ... --output-format json --allowedTools Read --add-dir stock/s03/thumbs` from the
scene folder, asks for `{"pick": "<id>", "why": "<sentence>"}`, and writes `rank.json`. Pass the
scene's `intent` plus `shot.subject` and `shot.shot_size`. Read the thumbnail of the pick yourself before
accepting it. When `claude` is not on PATH or the call fails, open the thumbnails with Read and choose
yourself by the same rules: the subject reads at a glance, footage over a still when both fit, no
burned-in text, logos, watermarks or captions, and source width at least the output width (a still may
be smaller only for a shot of 3 s or less). `rank` leaves out videos narrower than the frame, and `fetch`
measures the downloaded file and refuses one that is: an upscaled source goes soft next to rendered scenes. A video thumbnail is one frame; title cards at the start and end are
common, which is why the cut is centred by default.

### 5. Fetch and fit

```bash
python3 $S fetch --candidates stock/s03/candidates.json --pick nasa-GSFC_20181217_Saturn_m12672_Rings \
  --duration 3 --fps 30 --size 1280x720 --out clips/s03-stock.mp4
```

- Video: scaled to cover the frame and centre-cropped, cut from the middle of the source (`--start` sets
  the in-point instead), resampled to `--fps`. A source shorter than the scene is slowed to at most 0.8x
  speed and its last frame held for the rest; when the printed `pad` is over about 0.5 s, pick a longer
  candidate or a still.
- Image: covered at four times the output size, then a centred push from 1.00x to 1.08x across the
  scene with `zoompan`. Same input gives the same frames.
- The output is exactly `round(duration * fps)` frames, h264 yuv420p, no audio. Music and SFX belong
  to video-studio.
- For another ratio, fetch again with that ratio's size and `--out clips/s03-stock-9x16.mp4`; the source
  is downloaded once.

When `fetch` prints `SHARE-ALIKE`, tell the user before using the clip: the pick is CC BY-SA, so the
adapted clip, and arguably the video that contains it, must be shared under CC BY-SA with credit. Offer
the next-best candidate with a non-share-alike license if they would rather not.

### 6. Verify

```bash
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames:format=duration -of compact clips/s03-stock.mp4
```

Size and fps as asked, `nb_frames` equal to `round(duration * fps)`. Open `stock/s03/check.jpg`, which
`fetch` wrote (the first frame, one third, two thirds and the last, since a thumbnail is one frame and a
title card or watermark in the middle hides from it): the subject is in frame after the crop, no text or logo the thumbnail hid, no black bars. If
the crop cut the subject, re-fetch with another `--start` or pick another candidate.

### 7. Credits

```bash
python3 $S credits --stock stock
```

Rebuilds `stock/credits.json` and `stock/CREDITS.md` from every `stock/*/pick.json`, so re-fetching a
scene replaces its row. `CREDITS.md` is the text for the video description; show it to the user at the
end. CC BY and CC BY-SA picks must be credited where the video is published. Public domain rows are kept
as courtesy and provenance.

## Output

Report the clip for the orchestrator's `clips/manifest.json`; this skill does not write the manifest:

```json
{"id": "s03", "engine": "stock", "path": "clips/s03-stock.mp4", "lang": null, "ratio": "16:9",
 "duration": 3.0, "fps": 30, "size": [1280, 720], "alpha": false}
```

```
video-studio-stock: OK | FAIL <reason>
<id>: <clip path>  <duration> s  <w>x<h>  <fps> fps  plan=<start/speed/pad or kenburns>
pick: <candidate id>  <license>  by <creator>  <page url>  [SHARE-ALIKE]
credits: stock/CREDITS.md (<n> rows)
```

## Error recovery

| Symptom | Fix |
|---|---|
| `wikimedia: error HTTP Error 429` or 403 | Rate limited; wait a minute and search again with fewer sources |
| Every candidate dropped by license | Try Wikimedia and NASA, whose results are mostly public domain, or switch kind |
| `no downloadable file for <id>` | The NASA or archive.org item has no mp4 or jpg rendition; pick another |
| `claude failed` or no JSON in the reply | Rank by reading the thumbnails yourself (step 4) |
| Clip shows a title card or credits | Re-fetch with `--start` past it; check frames with `ffmpeg -ss <t> -i <source> -frames:v 1` |
| A still looks soft | It is smaller than the frame; pick a larger image |

## Self-test

`python3 $S --self-test` checks the license filter, the duration fit plan and the ffmpeg filter strings
offline. Run it after editing the script.
