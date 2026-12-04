# Music: a real track, cut where it lifts

Stage 6. The bed is a real, mastered track, cut from the place where its lift lands on the film's peak
scene, and the scene cuts then move onto its bar lines. Generating a track is the last resort: a MusicGen
bed sounds flat next to a mastered one and takes minutes. Make the music before footage is cut, so the
cuts can follow it.

## Steps

1. `hf init hf --non-interactive --skip-skills --resolution <landscape|portrait|square>` (the primary
   ratio), if `hf/` does not exist. Without the two flags init may prompt or install skills.
2. Get the whole track as `hf/assets/bgm/full.wav` (`ffmpeg -i "<file>" -ar 48000 -ac 2 hf/assets/bgm/full.wav`),
   from the first source below that has one, and write `hf/assets/bgm/credits.json` (Credit, below). It
   must last `total + 3` seconds at least: a shorter one would loop, and a loop seam is audible.
3. Analyse it and choose where the bed starts:
   ```bash
   hf audio "$PWD/hf/assets/bgm/full.wav" --only bpm,beats,downbeats,sections,envelope --json > hf/assets/bgm/audio.json
   python3 <skill>/scripts/music_fit.py hf/assets/bgm/audio.json storyboard.json
   ```
   Give `hf audio` an absolute path. `music_fit.py` prints up to three `candidates`: each is a start time
   `ss` in the track that puts a section where the level rises (`jump_db`) on the start of the peak scene
   (the highest `shot.energy`; `--peak <id>` names another). Take the first unless its `opens_db` is far
   under `track_db` and the film opens on a hook, which would start a loud claim over a thin intro; then
   take the next. A `fullest` candidate means the track has no lift of 1.5 dB: it starts at the fullest
   section, which is right for an even track and a sign to look for another when the story has a clear
   peak. Then cut the bed and write its grid:
   ```bash
   ffmpeg -ss <ss> -t <need_seconds> -i hf/assets/bgm/full.wav hf/assets/bgm/bed-raw.wav
   python3 <skill>/scripts/music_fit.py hf/assets/bgm/audio.json storyboard.json --ss <ss> --grid hf/assets/bgm/grid.json
   ```
   The second line also prints each scene's `music_db`. Read it against `shot.energy`: the quietest scene
   on the loudest section, or the peak scene under a section quieter than its neighbours, means the
   picture and the music pull apart. Try the next candidate, or another track; do not reorder approved
   scenes for the music.
4. `python3 <skill>/scripts/beat_snap.py storyboard.json hf/assets/bgm/grid.json --write` moves each cut to
   a bar line or section start within 0.6 s, else to the strongest beat within 0.3 s (narrated scenes only
   grow), and onto a whole frame. A cut on the bar reads as placed; a cut on any beat only as on time.
   The grid's `pin` (the peak scene and the lift step 3 put under it) is held exactly: earlier cuts move
   only as far as the scenes before the peak can give back. `"pinned": null` in its output means holding
   the lift would have cut into narration; say so in the report.
   Show the user the changed rows only if a scene moved by more than 0.3 s. The grid decides where a
   change lands, never how often: a cut or a content change inside a scene waits for the next bar after
   the viewer has had the reading time of what is on screen (`handoff.md` "storyboard.json"). Hand
   `grid.json` to stage 9: accents (a word slam, a card arrival) land on its `bar` beats first, single
   beats only accent an element that is already readable.
5. Fit the bed to the snapped total with a fade:
   `ffmpeg -i hf/assets/bgm/bed-raw.wav -t <total> -af "afade=t=out:st=<total - 2>:d=2" hf/assets/bgm/track.wav`,
   and put it in `hf/index.html` as `<audio data-timeline-role="music" src="assets/bgm/track.wav">`.

No pulse: when `music_fit.py` prints `"pulse": "weak"` (a pad, a drone: the detector could not hear a
fifth of the beats), skip step 4, set `"beat_snapped": false` in `storyboard.json` and tell the user the
cuts are unsnapped. Step 3 still applies: sections and level exist without a pulse. When the user wants
cuts on beats, look for a track with a clear pulse instead.

After stage 7 changes a duration: re-run steps 4 and 5 (snapping again is safe). If `total` grew past the
bed's `need_seconds`, re-run step 3 from the `ffmpeg -ss` line with the new length.

## Sources, in this order

Before searching, write what the track must be from the brief: `Music` (mood, energy, a BPM range when the
user gave one), Tone, Purpose and the chosen concept's Taste give a genre and a mood (`corporate`,
`inspirational`, `calm`, `bright`, `cinematic`). When an app supplied `story.md`, its mood section
(emotion, energy, BPM range, music mood) wins over the mood word in `Music`. A light office comedy wants
bright pop or funk, not dark cinematic. Prefer a steady 90 to 120 bpm for a narrated or text-heavy
video: a bar then lasts 2 to 2.7 s, about one reading hold. You cannot hear the candidates, so judge them
by what can be measured: genre and mood tags, BPM, and after download the sections and levels step 3
prints.

### 0. The user's library (when brief `Music` names `library <folder>`)

Read `<folder>/LICENSES.md` (title, artist, genre, BPM and feel per file; file names start with `lofi-`,
`upbeat-`, `cinematic-`, `ambient-`) and keep a track whose genre and feel match and whose BPM is in
range (a row without BPM: step 3 prints it). Skip one the last videos used
(`videos/*/hf/assets/bgm/credits.json`, and `source.txt` in older videos). Use the library before any
other source; only an empty or missing folder falls through. Credit: `"source": "library"` with the
`LICENSES.md` row's title, artist and licence.

### 1. YouTube Studio Audio Library

Free for any video, including monetised ones, and every track states whether it needs credit. It needs a
YouTube channel signed in, so it goes through the user's own browser: use the `ego-browser` skill (run
`ego-browser skill` first and follow it).

1. Open `https://studio.youtube.com`, then 오디오 보관함 (Audio library) in the left menu, tab 무료 음악
   (Free music).
2. Filter by 장르 and 분위기 from the query, and 길이 at least `total + 3` s, and keep the top match. A
   quiet intro is not a reason to skip a track: step 3 starts the bed where the track lifts.
3. Read the 라이선스 유형 column. `저작자 표시 필요 없음` needs nothing. A Creative Commons track shows the
   exact credit line behind its licence icon: copy it.
4. Download it. The mp3 lands in `~/Downloads`; convert it into the project:
   `ffmpeg -i "<downloaded mp3>" -ar 48000 -ac 2 hf/assets/bgm/full.wav`.

When the user is not signed in to YouTube in that browser, or no track fits after two searches, go to 2.

### 2. yt-dlp from free-to-use music channels (fallback)

Only channels that publish a written free-use licence in the video description: NoCopyrightSounds,
Audio Library, Vlog No Copyright Music, and the like. A video titled "no copyright" without that licence
text in its description is not usable: anyone can upload a track with that title. `yt-dlp` comes from
setup's music group.

```bash
yt-dlp "ytsearch10:<genre> <mood> no copyright music" --flat-playlist \
  --print "%(id)s	%(duration)s	%(channel)s	%(title)s"
yt-dlp --skip-download --print description "https://youtu.be/<id>"     # read the licence and credit text
yt-dlp -x --audio-format wav -o "hf/assets/bgm/full.%(ext)s" "https://youtu.be/<id>"
```

Keep a candidate only when its duration is at least `total + 3` and its description grants use in videos
and gives a credit line. Copy that credit line word for word.

### 3. Generate (last resort)

Only when 1 and 2 both found nothing, or the user asked for generated music. Run `hf auth status`. HeyGen signed in:
**Skill** `hyperframes:media-use` retrieves a bed into `hf/assets/bgm/`. Not signed in: generate it here
instead of through media-use's engine (that path tries Lyria, a paid Gemini call, whenever
`GOOGLE_API_KEY` or `GEMINI_API_KEY` is set, runs MusicGen on CPU for many minutes, and sizes the bed to
30 s when there is no voice):
`~/.cache/video-studio/musicgen/bin/python <skill>/scripts/music_bed.py --prompt "<mood, genre, bpm>"
--seconds <total + 3> --fade 0 --out hf/assets/bgm/full.wav`. Call **Skill** `toolkit:video-studio-setup`
for musicgen-venv first; it is installed only now.

## Credit

Write `hf/assets/bgm/credits.json` for every source:

```json
{"source": "library | audio-library | ytdlp | generated", "title": "...", "artist": "...",
 "url": "https://youtu.be/<id> or the Audio Library track name", "licence": "...",
 "credit": "the exact credit line, or null when none is needed"}
```

A non-null `credit` goes in the video description with the stock and sfx credits, and the report lists it.

## Level

A downloaded track is mastered loud, often -9 to -14 LUFS on its own. Under narration lower its
`data-volume` and duck it as `polish.md` says; never raise it. Only a MusicGen bed needs the gain and
limiter chain `polish.md` describes. The finished file's loudness is set once at stage 10 by
`scripts/loudness.py`, so do not chase -14 on the bed.
