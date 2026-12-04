# Reference: a film or images the user points at

Stage 1, only when the user gives a model for the video: "이 영상처럼", "이런 느낌으로", a link, a file, a
folder of images. Without a reference the same brief drifts to the same look run after run; a real film
gives numbers to hold instead. It gives its grammar, never its content: its shots, footage, copy, logo and
music stay out of the video, the same rule the motion worker keeps for its demos.

Everything goes under `videos/<slug>/reference/`. `<ref>` is the absolute path of the file.

1. Get the file. A local file is used where it is. A link is downloaded for study only, after the user's
   yes to the download (ask it with the brief questions): `yt-dlp -f "bv*[height<=1080]+ba/b" -o
   reference/ref.%(ext)s <url>`. Images are copied to `reference/img/`.
2. Measure a film, do not guess it:
   - `hf measure cuts "<ref>"`: the shots. Take the median shot length and the shortest shot that carries
     text.
   - `hf measure look "<ref>"`: brightness, contrast, saturation, black-and-white share and warmth; with
     `--at <t> --grid 8x6` the mean colour of each cell of one frame, for the palette.
   - `hf measure frames "<ref>" --every 1 --out reference/sheet`: the overview. Then one strip per kind of
     transition, `--range <cut - 0.2>,<cut + 0.2> --out reference/seam-<n>`, for three to five cuts,
     the ones into and out of real footage first. Read every picture.
3. Write `reference/REFERENCE.md`, each line marked `measured` or `seen`:
   - Pace: median shot length, the longest hold, where the peak sits.
   - Palette roles: ground, ink, one accent, with hex values sampled from the frames.
   - Type: scale against the frame height, weight, case, where lines sit, how a line enters and leaves.
   - Layout: the grid and how much of the frame the subject fills.
   - Seams: what kind each cut is (`handoff.md` `seam`), and above all how the film gets into and out of
     real footage: what carries across.
   - Camera and 3D: how the camera moves, and whether objects are flat, tilted or lit in space.
   - Borrow: three to five lines this video takes. Leave: what belongs to that film alone.
   Images give palette roles, type and layout only. A line the reference cannot answer (no text, no
   footage, no camera) is written as `none` and falls back to the house rules; never guess it.
4. Put the paths under `Reference` in `brief.md` and hand `REFERENCE.md` to every stage that decides a
   look: the concept worker (Taste), stage 5 (technique search, shots, seams), kit mode, the judge's brief.

Where it is checked: kit mode reads its style frames next to the reference sheet, and after the first
render `hf snapshot --at <t,...> --against "<ref>"` pairs this video's frames with the reference's and
`hf measure look out/<file>.mp4 --compare "<ref>"` puts the two looks side by side as numbers. The
question each time is whether the borrowed lines hold, not whether the frames look alike. The brand
(colours, fonts, logo) still wins over the reference's palette when they disagree, and a reference that
breaks a house rule here (captions, reading time, claims, no hard cut into or out of footage) loses to
the rule.
