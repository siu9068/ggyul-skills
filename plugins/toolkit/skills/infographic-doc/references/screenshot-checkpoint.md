# Screenshot + Human Visual Checkpoint (mandatory gate)

> This gate exists because of a **sensory limitation**: an LLM cannot reliably judge layout balance, color
> contrast, whitespace rhythm, or font "feel" from source code alone. So after the HTML is generated, it is
> **rendered in a real browser, screenshotted, and shown to a human for sign-off**. This gate **cannot be
> weakened or skipped** even in the Simplified tier. The Evaluator **cannot issue PASS** without a recorded
> screenshot it has read AND a recorded human sign-off.
>
> Orchestrator steps 5 (render + screenshot) and 6 (human visual checkpoint) run this procedure.

---

## Why this gate is load-bearing and permanent

Every other harness component is a candidate for removal as the model gets stronger. **This one is not.**
It compensates for a *sensory* limit, not a context or planning limit — so it does not disappear with a model
upgrade. As long as the LLM cannot *see* whether the whitespace breathes or the contrast is comfortable, the
human-looking-at-the-render step is permanently required. "The Evaluator will handle it" is **not acceptable** —
the Evaluator reads a screenshot, which helps, but the *human sign-off on visual feel* is a separate, mandatory
step the Evaluator cannot substitute for.

---

## Step 5 — Render + screenshot (machine)

**Two tools, matched to the job — don't drive a full browser for what a one-shot can do.** The bulk of the render
work (static full-page screenshots + the overlap-probe images) is **one-shot headless Chromium**
(`chrome --headless=new --screenshot`), which is far faster than driving Playwright. Reserve the heavier
**agent-browser** skill (Playwright) for the one thing one-shot can't do — **exercising interactions and capturing
the console log** — and **skip Playwright entirely for a fully static doc** (no JS interactions listed in the
report). This is the **single authoritative render per round**: the Generator does not pre-render (it builds
diagrams correct-by-construction, patterns Part C P1–P5) and the Evaluator reads these captured artifacts instead
of re-rendering. Render **once** per round unless a new defect is suspected.

1. **Open the file** at a real `file://` path (or serve it locally if it needs same-origin for any fetch). It
   must open with **no build step**.
2. **Static screenshots at ≥ 2 widths — one-shot headless Chromium (fast).** Capture full-page (scrolled) shots at
   a mobile (~390px) and a desktop (~1280px+) width, so every visualization is in evidence. Use
   `chrome --headless=new --screenshot --window-size=<w>,<h>` (or equivalent) — no Playwright needed for these.
3. **OVERLAP / CLIP PROBE (deterministic — same fast engine, do not eyeball geometry).** Text-overlap,
   arrow-over-box, and clipping are render-time bugs invisible in the markup. Copy the HTML, inject
   `references/overlap-probe.js` inside a `<script>` before `</body>`, and screenshot the copy at BOTH widths with
   the same one-shot headless Chromium (the probe paints RED over text-over-text, ORANGE over clipped text, and
   prints a count banner). Read those probe screenshots: the target is **TEXT-OVERLAP 0 and CLIPPED 0** at both
   widths. Also eyeball each diagram for **arrow-over-box** (a connector crossing a box it does not connect to) —
   not auto-flagged; prevented by construction (infographic-patterns.md Part C, P1–P5). Any hit is a Blocking Issue
   → fix and re-probe until clean.
4. **Interactions + console log — agent-browser (Playwright), ONLY if the doc has interactions.** If the
   generator_report.md "How to run / view" section lists interactions (click the node graph, change the playground
   input, follow the animated flow), open the file in agent-browser, exercise them, and **capture the console log**
   — target **zero console errors**. **Fully static doc → skip this step**; a one-shot headless load already
   surfaces any load-time console error, and there is nothing to exercise.
5. **Save artifacts** to the run directory with stable names, e.g. `screenshot-desktop.png`,
   `screenshot-mobile.png`, `overlap-desktop.png`, `overlap-mobile.png`, `console.log`. Note the paths — the
   Evaluator needs them for probe 5 and probe 6.

If **no** browser is available at all (neither one-shot headless Chromium nor the agent-browser skill), **do not
silently skip the gate** — tell the user that browser automation is unavailable and ask them to open the file and
confirm, so the human checkpoint (step 6) still happens. A run with no rendered evidence at all cannot PASS.

---

## Step 6 — Human visual checkpoint (human sign-off)

After rendering, **surface the result to the user and STOP for sign-off.** This is the channel the LLM cannot
judge.

1. **Show the rendered output**: inline the desktop and mobile screenshots into the conversation (Read the PNGs),
   and/or open the file in the user's browser (`open <file>` on macOS) so they can scroll it themselves.
2. **Ask a focused visual question**, e.g.:
   > "Here's the rendered explainer at desktop and mobile widths. Does the visual feel work for you — layout
   > balance, color contrast, whitespace, font feel? Anything look off or templated?"
3. **Record the sign-off** (who approved, and any notes) so the Evaluator can cite it in probe 5. A bare "looks
   fine" with no specifics is acceptable as a sign-off but note it as such.
4. **If the user flags visual issues**, do **not** PASS. Feed the issues into the next Generator round's critique
   (they become Blocking Issues), and re-run steps 4→5→6.

The human sign-off and the audience confirmation (orchestrator step 1) are the two mandatory user-confirmation
gates of this skill. Neither may be silently skipped.

---

## What the Evaluator does with these artifacts (probe 5 + probe 6)

The Evaluator **reads these step-5 artifacts as its render evidence** — it does not re-render from scratch (it
re-renders only to spot-verify a specific suspected defect).

- **Probe 5 (sensory-limit checkpoint gate):** confirm a screenshot exists, was read by the Evaluator (it judges
  layout alignment, contrast, whitespace, font rendering *from the image*, feeding C2), AND that a human sign-off
  is recorded. Missing any of the three → **cannot PASS** (blocked).
- **Probe 6 (technical-integrity):** from the same render, confirm **zero console errors** during interactions,
  **responsive** behavior with no layout breakage across the ≥2 captured widths, and **semantic HTML with no
  broken/unclosed tags**. Cross-check the rendered DOM against the generator_report.md claims — do not trust the
  report alone ("does the interaction actually do what it says, or just toggle CSS?").

---

## Quick checklist (paste into the run notes)

- [ ] HTML opened from file path with no build step
- [ ] Desktop screenshot captured (full page)
- [ ] Mobile screenshot captured (full page)
- [ ] Interactions exercised; console log captured; **zero errors**
- [ ] Overlap/clip probe run at both widths (`overlap-probe.js`): **TEXT-OVERLAP 0, CLIPPED 0**; no arrow-over-box by eye
- [ ] Screenshots inlined / file opened for the user
- [ ] User asked the focused visual question and **signed off** (or flagged issues → next round)
- [ ] Screenshot paths + console log path + sign-off recorded for the Evaluator
