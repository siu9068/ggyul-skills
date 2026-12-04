# Phase 1 · Ingest — turning references into raw measurements

Output of this phase is a per-reference record of **values with provenance**, not
impressions. "Clean and modern" is not a measurement; `oklch(0.55 0.21 258)` on
the primary CTA is.

Keep the records in a scratch file (`/tmp/ds-import/<ref>.md` or the session
scratchpad) — phase 2 reconciles them and phase 7 cites them.

## A. Site URLs — use the `browse` skill

House rule: **all web browsing goes through the `browse` skill.** Never the
Chrome MCP tools.

Two commands do the work — navigate, then evaluate in the page context:

```bash
browse goto https://example.com        # → "Navigated to … (200)"
browse js "<expression>"               # → the returned value, as JSON
browse screenshot                      # for phase 4 and anything the DOM misses
```

(If the skill isn't on `PATH`, its binary ships inside the installed `gstack`
skill: `~/.claude/skills/gstack/browse/dist/browse` under Claude Code, the same
tail under `~/.codex/skills/` or `~/.agents/skills/` elsewhere. Locate it with
`find ~/.claude/skills ~/.codex/skills ~/.agents/skills -path '*gstack/browse/dist/browse' 2>/dev/null | head -1`.
The server starts itself on first use. `browse` also has `style`, `scrape`,
and `snapshot` — but the tally below is what turns a page into token
candidates, so prefer `js`.)

The expression walks the rendered DOM and counts what is actually painted, which
is the difference between "the stylesheet defines 40 colors" and "the page uses
6":

```js
(() => {
  const tally = (m, k) => (k ? m.set(k, (m.get(k) ?? 0) + 1) : m);
  const color = new Map(), bg = new Map(), font = new Map(),
        size = new Map(), radius = new Map(), shadow = new Map(),
        space = new Map(), weight = new Map();

  for (const el of document.querySelectorAll('html, body, body *')) {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;             // skip what isn't painted
    const s = getComputedStyle(el);
    tally(color, s.color);
    if (s.backgroundColor !== 'rgba(0, 0, 0, 0)') tally(bg, s.backgroundColor);
    tally(font, s.fontFamily.split(',')[0].replace(/["']/g, '').trim());
    tally(size, s.fontSize);
    tally(weight, s.fontWeight);
    if (s.borderRadius !== '0px') tally(radius, s.borderRadius);
    if (s.boxShadow !== 'none') tally(shadow, s.boxShadow);
    for (const p of ['paddingTop', 'paddingLeft', 'gap'])
      if (s[p] && s[p] !== '0px' && s[p] !== 'normal') tally(space, s[p]);
  }

  const top = (m, n = 12) =>
    [...m].sort((a, b) => b[1] - a[1]).slice(0, n)
          .map(([v, c]) => `${v}  ×${c}`);

  return { url: location.href, color: top(color), bg: top(bg), font: top(font),
           size: top(size), weight: top(weight), radius: top(radius),
           shadow: top(shadow, 6), space: top(space) };
})()
```

Then capture the values that a tally can't see:

- **Screenshot** the page (and one interior page) for phase 4's before/after and
  for anything the DOM walk misses.
- **Role, not just frequency.** The most-used color is usually body text; the
  brand color often appears three times. Note *what* each color was on — CTA,
  link, badge, border — because that is what maps to a semantic slot in phase 2.
- **Dark mode** if the site has a toggle: flip it and re-run. A reference's dark
  palette is far better than one you derive, as long as phase 2 keeps that
  reference: a rejected reference contributes nothing, its dark palette included.

When a site is canvas-rendered, paywalled, or blocks headless browsers, log it
as unusable and move on. Don't substitute a guess for the measurement.

A local `.html` file in the repo (a saved page, an exported mockup) goes the same
way: `browse goto "file://$PWD/<path>.html"`, then the same tally (and `browse stop` from the same directory when ingest is done, since the daemon outlives the session), so its values
are computed styles. With no browser available, read its CSS declarations as the
values and write "declared, not computed" in its record, so phase 2 weighs them
as the weaker evidence they are.

## B. Images — screenshots, mockups, brand-guide pages

Read the file directly and describe what is measurable:

- **Colors:** name the swatches you can see and where they sit. If the image is
  a brand guide, the hex values are usually printed next to the swatch — use
  those; they are exact where a sampled pixel is compressed and anti-aliased.
- **Type:** family if named, otherwise the visible scale relationships (display
  vs heading vs body) and weights.
- **Spacing and radius:** relative rhythm is reliable, absolute pixels are not —
  a mockup is at some unknown zoom. Record ratios ("card padding ≈ 2× body line
  height") and let phase 2 pick the absolute step.

Say which values came from printed text in the image versus your reading of the
pixels. The first is a measurement; the second is an observation with error bars,
and phase 2 should weight them differently.

A brand PDF is read page by page the same way: a value printed in it is sourced,
and a swatch with no printed value is sampled like any image.

## C. Prose — brand guides, "we want it to feel like X"

Record verbatim. A value the guide prints (`#3182F6` in a sentence, `16px`, a
named typeface) is sourced, exactly like a hex printed beside a swatch in §B;
record it with the sentence it came from. The adjectives are intent, not
measurement: they constrain choices ("serious, not playful", "high contrast",
"no rounded corners") but never supply a value. If the prose prints no values,
this skill has nothing to measure — that is `design-consultation`'s territory;
say so rather than inventing numbers and presenting them as imported.

## D. Measure against the coverage inventory

The tally finds what is *frequent*; a design system also needs what is **rare
but structural** — values that appear on three elements and never top a count.
The checklist of what a full system answers is
`screen-creator-bootstrap/assets/template-design-system/inventory.md` (same
plugin — the same sharing rule as `contrast.js`). Read its category list before
leaving a reference, and capture what the tally misses:

- **Status colors** — success / warning / error / info on form errors, toasts,
  badges. Trigger one where the page allows (submit an empty form, look for a
  banner) rather than guessing which red is the error red.
- **Interaction states** — hover / focus / pressed treatment. `getComputedStyle`
  can't force `:hover`, but the stylesheets can be read:

  ```js
  [...document.styleSheets].flatMap(s => { try { return [...s.cssRules] } catch { return [] } })
    .filter(r => /:(hover|focus|active|disabled)/.test(r.selectorText ?? ''))
    .slice(0, 40).map(r => r.cssText)
  ```

  Note the *mechanism* — darkened color, opacity overlay, shadow shift — not
  forty rules; the mechanism is what becomes a pattern in phase 7.
- **Disabled treatment** — opacity drop, desaturation, or a fixed gray.
- **Elevation ladder** — the shadow tally gives the values; note which *level*
  each surface uses (card vs dropdown vs modal), because the ladder is the
  token, the values are just its rungs.
- **Type hierarchy roles** — map the size/weight pairs the tally found onto
  roles (heading / headline / body / label / caption) by what they sit *on*. A
  scale without roles can't fill semantic type tokens.
- **Motion** — `transition`/`animation` durations and easings on interactive
  elements, from the computed style of a button and an overlay.

Record these per reference like everything else — with provenance, in the same
scratch record. What a reference doesn't answer stays unanswered; the inventory
marks it `missing` in phase 7 rather than anyone inventing it here.

## Gate

- Every supplied reference has a record, or an explicit line saying why it
  produced nothing.
- Each recorded value carries where it came from: URL or local file + role,
  image + printed or sampled, or prose.
- At least one reference produced actual color and type values. If none did,
  stop and tell the user — phase 2 cannot reconcile nothing.
