# Phase 1: ingest, references into raw measurements

The output of this phase is a per-reference record of **values with provenance**, not impressions.
"Clean and calm" is not a measurement; `#2F6B4F` on the primary button of a 1290 px wide screenshot,
sampled at 645,2410, is.

Keep the records in `<scratch>/ds-import/<ref>.md` (`<scratch>` as SKILL.md defines it). Phase 2
reconciles them and phase 7 cites them. Nothing from this phase goes into the repo.

Contents: A screenshots and captures, B brand PDF, C prose, D design tool exports, E web design system,
F a reference app you can run, G a website, H what references cannot tell, I coverage, Gate.

Tools, all in this skill: `scripts/sample.js` (exact pixel colors from a PNG; no PIL or ImageMagick needed),
`assets/template-design-system/to-oklch.js`, `assets/template-design-system/contrast.js`.

## A. Screenshots and captures (App Store, Play, Mac App Store, emulator, simulator, Mac windows)

**1. Get an sRGB PNG.** Sampling a JPEG or a Display P3 image gives values that are off before any
reasoning starts.

```bash
sips -g pixelWidth -g pixelHeight -g profile shot.png        # size and color profile
sips -s format png shot.jpg --out shot.png                    # JPEG to PNG
sips --matchTo '/System/Library/ColorSync/Profiles/sRGB Profile.icc' shot.png --out shot-srgb.png
```

iPhone device screenshots are usually Display P3; `sample.js` warns when a PNG carries a non-sRGB
profile. Off macOS, use ImageMagick (`magick shot.jpg -profile sRGB.icc shot.png`) or ask for PNGs.

**2. Detect the scale from the pixel width**, then convert every length: dp or pt = px / scale,
rounded to the 4-grid for tokens (keep the raw px in the record).

| Pixel width | Device class | Scale |
|---|---|---|
| 1125, 1170, 1179, 1206, 1242, 1284, 1290, 1320 | iPhone | 3x |
| 640, 750, 828 | iPhone (SE, 8, XR, 11) | 2x |
| 720 | Android | 2x (360 dp) |
| 1080 | Android | **ambiguous**: 2.625x (411 dp) or 3x (360 dp) |
| 1440 | Android | 3.5x (411 dp) or 4x (360 dp) |
| any | Mac window or screen capture | 2x on a Retina display, 1x on a non-Retina one |

**A Mac capture never goes through the width rows.** A Mac window can be any width, so a 1170 or
1290 px wide Mac capture is not an iPhone. Know it from the source (a capture the user says came
from the Mac, a window with traffic-light buttons or a menu bar) and take 2x, since every built-in
display on a current Mac is Retina; take 1x only when the user says the capture came from a
non-Retina external display. A Mac App Store image is a marketing frame: 2560 or 2880 px wide
is 2x, 1280 or 1440 px wide is 1x (App Store Connect's accepted sizes, not measured here; 1440 here
is not the Android row). `sips -g dpiWidth` is a hint, unmeasured here: 144
suggests 2x, 72 suggests 1x. A window capture taken with Command-Shift-4 then Space carries a drop
shadow around the window: measure inside the window frame.

Resolve an ambiguous Android width with an element whose size Material fixes, when the app uses it:
a top app bar is 64 dp (168 px at 2.625x, 192 px at 3x), a bottom navigation bar 80 dp, a FAB 56 dp.
The status bar is no help: its height follows the display cutout. Measure the element, pick the scale
it implies, and write "scale 2.625x, from the 168 px top app bar" in the record. With no such element,
ask which device took the shot, or record ratios only. An
App Store image may be a framed marketing composite; if the device frame or a caption band is
present, measure only inside the screen area.

**3. Sample, do not eyeball.**

```bash
node <skill>/scripts/sample.js size shot.png
node <skill>/scripts/sample.js top shot.png 12                  # most frequent colors, whole image
node <skill>/scripts/sample.js top shot.png 0,2300,1290,200 6   # inside one region (x,y,w,h)
node <skill>/scripts/sample.js at shot.png 645,2410 120,840     # the color under specific points
node <skill>/scripts/sample.js px shot.png 48,2190 49,2190      # exact single pixels, no smoothing
```

`at` returns the most frequent color in the 5x5 px around the point, so an anti-aliased edge does not
win. `px` returns the one pixel, which is what an edge measurement needs (`at` on a corner pixel
reports the background). Sample flat fills (button container, card, background), not text strokes: glyph pixels are
blended with the background. For a text color, sample the thickest stroke of a large heading and
record it as `sampled, text stroke` so phase 2 weighs it as the weaker evidence it is.

**4. Record roles, not just frequency.** The most frequent color is the background, the second is
usually body text, and the brand color may appear on three elements. Note what each color sat on
(primary button, active tab, link, badge, divider), because that is what maps to a role.

**5. Type and spacing.** Measure cap height or line pitch in px for each visible text role, convert
with the scale, and map to the nearest platform style (synthesis.md, Typography). A screenshot taken
at a non-default text size inflates every size: iOS body at the default size is 17 pt, Android
`bodyLarge` 16 sp, macOS body 13 pt (synthesis.md, Typography, macOS). A body that measures 19 pt means the device was not at default; say so and record
ratios instead of sizes. Spacing and radius: the rhythm is reliable (card padding equals two body
line heights); absolute values are good only after the scale is known.

**6. Corner radius**, with `px` along the fill's top edge. Each call decodes the whole PNG, so pass
every coordinate a step needs to one call:

```bash
# middle row (x0 = first fill pixel) and middle column (y0, the same way), one decode
node <skill>/scripts/sample.js px shot.png $(seq -f "%g,2265" 30 70) $(seq -f "600,%g" 2170 2210)
node <skill>/scripts/sample.js px shot.png $(seq -f "%g,2190" 48 140) $(for k in $(seq 0 40); do echo $((48+k)),$((2190+k)); done)   # row y0 rightwards, and the diagonal, from x0,y0
```

The second call needs x0 and y0 from the first, which is why it is separate.

On the top row the fill starts where the corner curve meets the edge: e, the first x holding the
exact fill color minus x0 (blended pixels before it are anti-aliasing). A first exact pixel at x0
itself means square corners, which is a measurement too. On the diagonal from x0,y0, d is the first
step k holding the exact fill. A circular arc crosses the diagonal at r(1 - 1/sqrt 2), about 0.29 r,
so a circular corner gives d near 0.3 e, and its radius is e divided by the scale. A SwiftUI
`.continuous` corner crosses the diagonal at the same 0.29 r but runs out along the edge to 1.53 r,
so its d sits nearer the corner, near 0.24 e in a capture: the last of that run-out reads as edge,
which is also why e undercounts it. Only an iOS capture with d that near is continuous; its radius
is d / 0.29, divided by the scale. Every other corner is circular. Round to the 4-grid and keep e, d
and the px in the record.

## B. Brand PDF

Read it page by page. A value printed in it (`#2F6B4F`, `Pantone 7729 C`, `16 pt`, a named face) is
**sourced**; record it with the sentence or page it came from. A swatch with no printed value is
sampled like a screenshot: render the page (`sips -s format png guide.pdf --out page.png` renders the
first page; the Read tool shows other pages) and run `sample.js`. A print-only value (Pantone, CMYK) is
not a screen color: use the guide's own RGB or hex, or ask.

## C. Prose

Record verbatim. A value the prose prints is sourced. Adjectives are intent ("calm", "high contrast",
"no rounded corners"): they constrain choices and never supply a value. Prohibitions ("never pill
buttons", "no pure black text") are recorded as rules for `patterns.md`. Prose with no values gives
nothing to measure; say so rather than inventing numbers and calling them imported.

## D. Design tool exports

**Material Theme Builder** (Compose `Color.kt`, `Theme.kt`, or the JSON export). Authoritative for
the Android roles it contains, and the same roles feed iOS.

- JSON: `schemes.light` and `schemes.dark` hold role to hex (also `light-medium-contrast`,
  `light-high-contrast` and the dark equivalents); `coreColors`, `seed`, `extendedColors`, `palettes`.
- `Color.kt`: `val primaryLight = Color(0xFF2F6B4F)`, `onPrimaryLight`, ..., `primaryDark`, and the
  `...MediumContrast` / `...HighContrast` variants. Read the values; do not copy its `Theme.kt`
  over the project's (phase 6 writes the project's own shape).
- Record which roles it lacks. A partial export (no `surfaceContainer*`, no tertiary) leaves those
  roles to derivation, labeled `derived`. The contrast variants are recorded in Sourced and not wired
  by default (Android 14 contrast settings are a product decision).

**Figma variables, Tokens Studio, any DTCG file.** Read each token's `$type` and `$value`.

- Colors come as hex, as an object (`{ "colorSpace": "srgb", "components": [r, g, b], "alpha": 1 }`,
  components 0 to 1, times 255 and rounded), or from the Figma REST API as `valuesByMode` with
  `{ r, g, b, a }` floats. A non-sRGB `colorSpace` (display-p3) needs converting: ask for an sRGB
  export rather than guessing.
- Aliases (`{color.green.600}`) resolve to their target; record the alias chain, since the semantic
  name is often the best evidence of the role.
- Modes are themes: a `Light` / `Dark` mode pair is the reference's dark palette. Other modes
  (brand B, compact) are recorded and set aside unless the user says otherwise.
- A dimension in px is the same number of dp and pt; `rem` times 16.

## E. An existing web design system

If `docs/design-system/tokens.md` exists (written by `frontend:design-system-import` or the web
harvest), port its **values**, citing it and the web reference it cites ("web tokens.md, from
example.com"). Its shadcn slots map onto roles:

| Web slot | Role |
|---|---|
| `--primary` / `--primary-foreground` | primary / onPrimary |
| `--background` / `--foreground` | background, surface / onSurface |
| `--card` | surfaceContainerLow (or surface when the card has only a border) |
| `--muted` / `--muted-foreground` | surfaceContainerHigh / onSurfaceVariant |
| `--secondary` / `--secondary-foreground` | secondaryContainer / onSecondaryContainer |
| `--destructive` | error |
| `--border` / `--input` | outlineVariant / outline |
| `--accent` | dropped (a hover surface); record it |
| `--ring` | keyboard focus indicator color in `patterns.md` |
| `--radius` | the shape step for controls (usually `small`) |

Convert `oklch(...)` values with `node <skill>/assets/template-design-system/contrast.js --hex "<value>"`.
The web folder is read only: this skill never writes `docs/design-system/` outside `mobile/`.

## F. A reference app you can run

When the user can install the reference app on an emulator or simulator, capture it yourself, which
also fixes the scale exactly.

```bash
adb shell wm density                          # 420 means 2.625x; scale = density / 160
adb exec-out screencap -p > ref-light.png
adb shell cmd uimode night yes && adb exec-out screencap -p > ref-dark.png && adb shell cmd uimode night no

xcrun simctl io booted screenshot ref-light.png
xcrun simctl ui booted appearance dark && xcrun simctl io booted screenshot ref-dark.png
xcrun simctl ui booted appearance light
```

Capture each screen in light and in dark: this is the only route to a real dark palette from
screenshots. Restore what you changed, and shut down anything you booted. A pressed state can be
captured with a long press held during the capture only by hand; otherwise it stays unknown.

## G. A website

Only through the web skill. If `frontend:design-system-import` is available in this session (or its
directory exists beside this plugin, `../../../frontend/skills/design-system-import/`), read its
`references/ingest.md` section A and measure the site with the gstack `browse` skill as it says;
the computed styles then enter this skill as section E values. If it is not installed (the mobile
plugin can be installed alone), ask for screenshots of the site or app instead. Never use the Chrome
MCP tools.

## H. What references cannot tell

Record these as **unknown** in the reference's record, never as a guess:

- pressed, focused and disabled treatment (a static screenshot shows one state);
- motion, durations, haptics;
- dark mode, from light-only material;
- semantic mapping that the image does not show (which red is the error red, if no error is visible);
- type sizes when the device text size is unknown;
- anything behind a paywall, login or a frame too small to sample.

Phase 7 writes them into `inventory.md` as `missing` with a note, which is what hands them to the
first screen that needs them.

## I. Measure against the coverage inventory

A frequency tally finds what is frequent; a system also needs what is rare but structural. Read the
categories of `<skill>/assets/template-design-system/inventory.md` before leaving a reference, and
capture where the reference allows: status colors (trigger an error or an empty state if the app lets
you), the elevation ladder (which surface a card, a menu, a sheet uses), the type roles by what they
sit on, the pressed mechanism if a capture shows one.

## Gate

- Every supplied reference has a record, or one line saying why it produced nothing.
- Every recorded value carries its source: file and point or region, printed or sampled, page or
  sentence, token path and mode.
- Screenshot records name the scale and how it was decided, and the color profile handling.
- At least one reference produced color values. If none did, stop and tell the user: phase 2 cannot
  reconcile nothing.
