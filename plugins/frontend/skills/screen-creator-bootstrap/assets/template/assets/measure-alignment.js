// measure-alignment.js — run in the rendered page by `node ./assets/render-check.mjs <url> --eval <copy
// of this file>` (or pasted into DevTools). Returns box geometry so alignment is judged by numbers, not
// by eye.
//
// The eye knows *where* a row looks off; it cannot tell *which* element is off, or by how much.
// The case that produced this file: a header date "looked higher than the logo". Measured, the date
// and logo were level and the whole left group sat 6.5px above the right icons — a different fix.
//
// Edit `targets` per screen: a `single` selector yields one box; a `series` selector yields every
// match plus the gaps between consecutive boxes (card grids, list rows, tab labels); a `stack`
// selector measures a CONTAINER's own direct children and the gap at each boundary between them.
// Text nodes are measured with a Range so `midY` is the glyph box, not the inherited line-height box.
//
// `series` compares siblings that match one selector, so it cannot see the boundary between a header,
// a tab strip and a panel — three different selectors in one stack. That is where a gap nobody set
// stays 0. The case: a screen whose section root was registered in the shared max-width rule but not
// in the shared stack-gap rule, so its tab strip sat flush against the panel below it, at every
// width, with a clean diff and a green verify chain. `stack` reports every such boundary, and any
// `gap: 0` in its output is a defect unless a reason is recorded (checklist family K).
//
// Compare: same row → midY within 1px (2px+ is a defect; 1–2px re-check at 3× zoom, it may be font
// metrics). Same column → left within 0.5px. Card gaps → all equal within 0.5px. Ignore 0.2–0.4px
// from fractional image heights. Run once per width (wide and ~375px).
(() => {
  const targets = {
    // name: 'css selector'            — one element
    // name: ['css selector', 'series'] — all matches + gaps between neighbours
    // name: ['css selector', 'stack']  — that container's direct children + the gap at each boundary
    logo: 'header img',
    actions: ['header button', 'series'],
    section: ['#page-section-root', 'stack'],
  };
  const glyph = (el) => {
    const r = document.createRange();
    r.selectNodeContents(el);
    return r.getBoundingClientRect();
  };
  const box = (el) => {
    const b = el.getBoundingClientRect();
    const g = el.children.length === 0 && el.textContent.trim() ? glyph(el) : b;
    return {
      left: +b.left.toFixed(2),
      right: +b.right.toFixed(2),
      top: +b.top.toFixed(2),
      bottom: +b.bottom.toFixed(2),
      midY: +((g.top + g.bottom) / 2).toFixed(2),
      h: +b.height.toFixed(2),
      w: +b.width.toFixed(2),
    };
  };
  const out = {};
  for (const [name, spec] of Object.entries(targets)) {
    const [sel, mode] = Array.isArray(spec) ? spec : [spec, 'single'];
    if (mode === 'series') {
      const els = [...document.querySelectorAll(sel)];
      if (!els.length) { out[name] = 'missing'; continue; }
      const boxes = els.map(box);
      const gaps = boxes.slice(1).map((b, i) => {
        const prev = boxes[i];
        const sameRow = Math.abs(b.top - prev.top) < 1;
        return +((sameRow ? b.left - prev.right : b.top - prev.bottom)).toFixed(2);
      });
      out[name] = { count: boxes.length, boxes, gaps };
      continue;
    }
    if (mode === 'stack') {
      const parent = document.querySelector(sel);
      if (!parent) { out[name] = 'missing'; continue; }
      const kids = [...parent.children];
      const boundaries = kids.slice(1).map((el, i) => ({
        at: `${kids[i].className || kids[i].tagName} / ${el.className || el.tagName}`,
        gap: +(el.getBoundingClientRect().top - kids[i].getBoundingClientRect().bottom).toFixed(2),
      }));
      out[name] = { count: kids.length, boundaries, zeroGaps: boundaries.filter((b) => b.gap === 0) };
      continue;
    }
    const el = document.querySelector(sel);
    out[name] = el ? box(el) : 'missing';
  }
  return JSON.stringify(out, null, 1);
})()
