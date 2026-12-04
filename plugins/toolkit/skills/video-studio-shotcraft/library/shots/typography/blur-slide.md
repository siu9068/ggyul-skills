---
id: typography/blur-slide
name: "Blur Slide"
summary: "Title enters word by word; y 0.38em to 0, blur 18 to 0 and opacity 0 to 1 converge together on one ease-out, about 4f between words; the subtitle follows in an offset before the title finishes."
use: "Almost any place a title and subtitle appear as a pair; hero copy on a product page, chapter subheads; the default text reveal when you need something professional that does not steal the scene."
duration: "about 4.0s (120f@30fps)"
energy: 1
tags: [title, subtitle, word-reveal, blur, stagger, default]
---

> Energy: a single convergence, no peak, no loop.

## Intent
This is the **default solution** for a text reveal: no spectacle, no mechanical feel, it just
places the words one by one, gently. Its professional feel comes entirely from one thing: the y, blur and
opacity channels share the same progress `p` and the same easing, so a word "floats up out of defocus"
instead of "sliding in and fading a bit along the way". When a film already has another heavy technique (scramble or roller),
titles should use this card and give way to the lead.

## Motion essentials
- Word progress `p = ramp(frame, start, dur, EASE.out)` (quint-out class); all three channels are bound to the same p:
  `opacity = p`, `translateY = (1-p)·dy`, `blur = (1-p)·B`px (in the demo the letter-spacing tightening of the hero word also hangs off the same p)
- Main title (170px serif, two lines): line one has 3 words starting at 10f, 4f between words, 22f per word; line two pauses 6f to breathe first,
  "feel" at 26f, hero word "cinematic." starts at 30f with a 30f entrance window (lands last); `dy = 64`px, `B = 18`px
- Subtitle (46px sans-serif, 9 words): starts at 34f, 2.4f between words, 20f per word, `dy = 26`px, `B = 9`px.
  Tighter spacing, smaller displacement: **the hierarchy difference comes from amplitude, not duration**
- Offset, not queued: the subtitle starts at 34f while the title does not finish until 60f, so the two overlap by 26f.
  Queued reads as two beats; overlapped reads as one sentence
- Split by word, not by character: after `text.split(' ')` each word gets its own span, and `line` uses `gap:0.32em`
  for word spacing (not spaces). Per-character entrance is too fragmented; word level has the cadence of "being read aloud"
- Demo layout: paper look (warm white paper + ink + vermilion), a magazine masthead (video-shotcraft wordmark) and a hairline footer frame the page, a vermilion all-caps kicker leads to
  the 170px serif title (hero word in vermilion italic) and then the 46px sans-serif subtitle, left-aligned on a 168px grid; in the background a 5% ink
  760px issue number drifts slowly in the opposite direction for parallax; the text layer pushes in very slowly 1 to 1.03 the whole time (smooth), and the footer hairline starts drawing at 72f to close out the hold

## Parameters
| Parameter | Typical value | How it feels when adjusted |
|------|--------|----------|
| Word stagger | main 4f / sub 2.4f | 3-4f is the sweet spot for "word by word"; <2f the whole line enters together with no stagger, >8f viewers start counting words one by one |
| Word entrance window | main 22f (hero word 30f) / sub 20f, `EASE.out` | <10f reads as a hard pop; >30f every word floats in slowly and the sentence drags |
| y displacement | main 64px (≈0.38em) / sub 26px | Unequal main and sub amplitude is where the hierarchy comes from; <0.15em the displacement is not felt, >0.6em the word flies in from off frame and becomes a slide-in |
| blur channel | main `(1-p)·18`px / sub `(1-p)·9`px | This channel is the "professional feel"; delete it and it degrades into an ordinary fade-up; above ~12% of the font size the middle frames smear into blocks of color |
| Main/sub offset | main 10f-60f / sub 34f-80f | ~26f overlap is "one sentence"; push the subtitle start past the end of the title and it reads as two beats |
| Size and weight | 170px serif 400 vs 46px sans-serif 400 | Needs a 2x or greater difference to read as main and sub; with equal weights the font family does the separation; a subtitle at weight 600+ fights the title |
| Closing hold | subtitle done at 80f, about 40f tail (only the very slow push-in and footer finish remain) | A rest of <8f cuts before viewers finish reading |

## Known pitfalls
- The demo was tuned on placeholder copy. Parameters are a tuning starting point, not a production final;
  validate against real material on first real use
- **Placeholder copy is 5 main words (two lines) / 9 sub words; keep word counts close when swapping in project copy**: total stagger length
  = `gap × word count`, so doubling the words pushes the last word's start back by double and squeezes its entrance into the closing hold.
  Above 8 words, also compress gap to 2-2.5f
- All three channels must share one `p`: writing three separate easings (even with identical curves) produces
  "displacement arrived but still blurry" misalignment, and the softness falls apart immediately
- Word-level splitting has to be done by hand for Chinese copy: `split(' ')` on Chinese yields one solid block,
  so segment by meaning into 3-5 spans yourself, and do not degrade into per-character
- Each line is an absolutely positioned `flex` row (left-aligned 168px grid), word spacing comes from `gap`, not spaces;
  when swapping copy keep line one under ~1450px wide (about 17 characters of 170px serif), otherwise it hits the issue number in the background on the right
- This is a **low-energy default card**: it has a different job from the scramble and roller cards in this category. In one film they can
  and should coexist (heavy technique for the lead, this card for every other title)

## Reference implementation
upstream: repos/video-shotcraft/demos/typography/blur-slide/
(BlurSlide.tsx)
