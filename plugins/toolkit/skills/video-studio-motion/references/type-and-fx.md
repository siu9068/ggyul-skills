# Type and FX

Ported from kstost/script-to-motion (MIT, Copyright (c) 2026 sandboxwork), adapted to HyperFrames.

Read this when a line deserves more than a fade or a slide: the hero number, the title, the word the story turns on. Type that cracks, melts, ripples, jiggles, falls apart and re-forms, glows or turns solid is one of the most noticed parts of motion design. The second half covers the effects that sell those moments: particle bursts, flashes, shakes, odometers, glints, scramble kickers, sonar pings, flares, light leaks and comic SFX words.

The source shipped this as two runtime libraries (TypeFX and FXKit). HyperFrames cannot load them, so this file carries their algorithms as code you paste into a scene script. The named effects are examples written with the same small set of parts. When the story needs something the presets don't do, compose it (section 7). Don't settle for the nearest preset.

## Contents

1. Runtime mapping
2. Representations and which to use
3. Scene skeleton and the frame driver
4. Core: helpers, groups, channels, effects
5. Split: real text, Hangul-safe
6. Presets on any units
7. Writing your own effects
8. Copies: shards, bands, layers
9. Neon
10. Glyph outlines
11. Raster tiles
12. FXKit effects
13. Fonts for Hangul and display
14. Craft rules
15. Determinism, cost, verification
16. Pitfalls that were actually hit

---

## 1. Runtime mapping

| Source | HyperFrames |
|---|---|
| `Video.define((ctx) => …)` in `scenes.js` | The `<script>` inside each scene's `<template>`, wrapped in an IIFE |
| `TypeFX.install(ctx)`, `FXKit.install(ctx)` | Paste the core (section 4) and the FXKit block (section 12) into that script |
| `ctx.tl` | `gsap.timeline({ paused: true })`, registered last as `window.__timelines["<id>"]` |
| `ctx.onFrame(t)` | One `renderAt(t)` called from `tl.eventCallback("onUpdate", …)` with `tl.time()` |
| `cue('c03').when('말랑')` | The word's `start` from the transcript minus the scene host's `data-start` (section 3) |
| Cue labels `'c03+=0.2'` | Seconds. GSAP labels still work through `at()` (section 12) |
| `ctx.rand(seed)` | `mulberry32(seed)`; per-unit values use the integer `hash()` |
| `ctx.fitCanvas(cv)` | A `<canvas width="1920" height="1080">` written in the scene HTML |
| `#stage`, scene `#s03` | The scene root `#root`; ids prefixed per scene (`#s03-title`) |
| `[data-fx-copy]` (layout checker ignores copies) | `data-layout-ignore` on decorative copies, `data-layout-allow-overlap` on the text block |
| `text_to_paths.mjs`, `js/glyphs.js` | A Node script with opentype.js and polygon-clipping that writes `window.GLYPHS` (section 10) |
| `add_font.mjs`, `fonts.css` | `@font-face` to a file in `assets/fonts/` inside the scene that uses it |
| `check_fonts.mjs` | A canvas width probe (section 13) plus a snapshot |
| `snapshot.mjs --seekcheck`, `render.py --gapframe` | `npx hyperframes snapshot --at`, `--range a,b --frames N` (section 15) |

Where the two disagree, HyperFrames wins. Each conflict is noted where it applies:

- `tl.from` becomes `tl.fromTo`: a scene is re-seeked each time it shows, and `from` records its start once.
- `autoAlpha` on a `.clip` becomes `opacity` on a child: HyperFrames forbids tweening `visibility` on a clip.
- The source skipped frames where nothing changed. The port renders every group on every frame, so a seek from any direction gives the same picture without the source's `live` flag.
- No `Math.random`, `Date`, timers, `requestAnimationFrame`, `repeat: -1` or CSS transitions. The source already followed this.

## 2. Representations and which to use

The same words can be materialised four ways. Each way makes different motion possible.

| Representation | Build call | Units | What only it can do |
|---|---|---|---|
| split: real DOM text | `split(el, { by })` | chars, words, lines | stays real text (sharp, searchable), variable-font weight and axes, CSS 3D |
| copies: exact overlays of an element | `copies(el, …)`, `shatter`, `glitch`, `extrude` | clipped or tinted clones | cut the text anywhere (glass shards, glitch bands), stack it (solid block letters, true Z depth) |
| glyph pieces: outlines from the font | `glyphs(el, key)` | pieces (a jamo, a stroke, the dot of an i) or glyphs | Hangul splitting into its jamo, bending the letter shapes (liquid, melt, shock waves), drawing them on, morphs, 3D extrusion |
| raster tiles: the text as pixels | `await raster(text)` then `tiles(R)` | tiles of 2 to 14 px | dust, sand and particles that keep the exact look of the letters; per-row or per-column pixel warps (ripple, heat haze) |

Every unit, in every representation, has the same channels, and every effect writes to them. One effect function works on chars, shards, jamo and pixel tiles alike. `scatter` is a letter explosion, a glass burst, Hangul coming apart, or text blowing away as dust, depending on what you hand it.

Choose:

- Default to split. Most kinetic type is per-letter motion of real text.
- The text must break where letters don't (glass, cracks, slices): copies (`shatter`, `glitch`, your own cells).
- Solid letters: copies (`extrude`). Use `mode: 'offset'` for poster block type, or `'z'` for real depth while the element turns in 3D. For lit, bevelled 3D, extrude the glyph outlines in three.js (`shapes()`, section 10).
- The letter shapes themselves must move (jamo flying in, strokes bending, melting, wobbling like jelly, a word morphing into another or into a shape): glyph pieces.
- The text becomes matter (dust, sand, smoke, a swarm), or the whole line must ripple like water or heat: raster tiles.
- Light as the subject (bloom, rays, refraction): a WebGL pass over a text texture or extruded glyphs, drawn from the frame driver.

You can mix them in one beat. The DOM word holds the reading moment, glyph pieces take over for the break, and dust carries it off. Swap them at a moment of motion or behind a flash, not while everything is still.

## 3. Scene skeleton and the frame driver

```html
<!-- compositions/s03.html -->
<template>
  <style>
    #root { position: absolute; inset: 0; }
    .fx-title { position: absolute; left: 0; right: 0; top: 380px; text-align: center;
                font: 800 160px "Pretendard"; word-break: keep-all; text-wrap: balance; }
    /* paste the CSS from sections 4 and 12 here */
  </style>
  <div id="root" data-composition-id="s03" data-width="1920" data-height="1080">
    <h1 id="s03-title" class="fx-title" data-layout-allow-overlap>산산조각</h1>
    <canvas id="s03-fx" class="fx-canvas" width="1920" height="1080" data-layout-ignore></canvas>
  </div>
  <script>
    (() => {
      const DUR = 6;                                   // this scene host's data-duration
      const tl = gsap.timeline({ paused: true });
      /* paste the core (section 4) and any presets here */

      document.fonts.load('800 160px "Pretendard"', "산산조각").then(() => {
        const g = split("#s03-title");                 // measure before any tween
        tl.fromTo(g.outer, { yPercent: 100, opacity: 0 },
          { yPercent: 0, opacity: 1, stagger: 0.03, duration: 0.6, ease: "expo.out" }, 0.3);   // timeline: outer
        jelly(g, 1.4);                                 // effects: inner
        tl.set({}, {}, DUR);                           // keeps tl.time() running to the scene's end
        tl.eventCallback("onUpdate", () => renderAt(tl.time()));
        renderAt(0);
        window.__timelines["s03"] = tl;                // register last, inside the async callback
      });
    })();
  </script>
</template>
```

Rules that come from this shape:

- Wrap the script in an IIFE. Scene scripts share one page, and two scenes declaring `const TAU` at top level collide.
- A scene's clock starts at 0 at its host's `data-start`, and `tl.time()` is that local time. Effect times are scene seconds.
- Without `tl.set({}, {}, DUR)` the timeline ends at its last tween and `tl.time()` stops there, which freezes every effect that runs later.
- Build after the fonts load and register the timeline at the end of that callback. Registering first renders blank (`gsap_timeline_registered_before_async_build`).
- Measure layout once, before building tweens. `fromTo` applies its start state at build time, and a scaled-to-zero element measures wrong.
- A pure canvas composition with no GSAP proxies may draw from the contract's `hf-seek` listener instead (`renderAt(e.detail.time)`, `data-duration` on the root). Inside a scene with tweens, use the `onUpdate` driver so GSAP values are already current when you draw.

Landing an effect on a spoken word replaces `cue().when()`. Take the word timings from `npx hyperframes transcribe` and pick words by position (by `id`), never by text, or a repeated word takes the wrong time:

```js
const WORDS = [/* from assets/transcript.json */];
const SCENE_START = 12.4;                              // the host's data-start in the root
const word = (id) => WORDS.find((w) => w.id === id).start - SCENE_START;
shatter("#s03-title", word("w41"));                     // the stressed syllable of "산산조각"
```

## 4. Core: helpers, groups, channels, effects

Paste this once per scene script. Everything is a pure function of `t`: no state carries between frames, randomness is hashed from (group seed, unit, salt), and physics is closed form.

```js
// ---------- time and space helpers (pure) ----------
const TAU = Math.PI * 2;
const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, k) => a + (b - a) * k;
const smooth = (k) => { k = clamp(k); return k * k * (3 - 2 * k); };
const smoother = (k) => { k = clamp(k); return k * k * k * (k * (k * 6 - 15) + 10); };
const f = (v, d = 2) => String(+v.toFixed(d));         // "-0.00" becomes "0"
function hash(a, b = 0, c = 0) {                        // stable 0..1 from up to three integers
  let h = Math.imul(a | 0, 0x9e3779b1) ^ Math.imul((b | 0) + 0x632be5ab, 0x85ebca6b) ^ Math.imul((c | 0) + 0x5bd1e995, 0xc2b2ae35);
  h = Math.imul(h ^ (h >>> 16), 0x7feb352d); h = Math.imul(h ^ (h >>> 15), 0x846ca68b); h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}
function noise(x, y = 0, z = 0) {                       // smooth value noise, -1..1
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  const u = smoother(x - xi), v = smoother(y - yi), w = smoother(z - zi);
  const g = (i, j, k) => hash(xi + i, yi + j, zi + k) * 2 - 1;
  const x00 = lerp(g(0, 0, 0), g(1, 0, 0), u), x10 = lerp(g(0, 1, 0), g(1, 1, 0), u);
  const x01 = lerp(g(0, 0, 1), g(1, 0, 1), u), x11 = lerp(g(0, 1, 1), g(1, 1, 1), u);
  return lerp(lerp(x00, x10, v), lerp(x01, x11, v), w);
}
const fbm = (x, y = 0, z = 0, oct = 3) => { let s = 0, a = 0.5, q = 1; for (let i = 0; i < oct; i++) { s += a * noise(x * q, y * q, z * q + i * 17.3); a *= 0.5; q *= 2.03; } return s; };
const wobble = (t, freq = 3, decay = 5) => (t <= 0 ? 0 : Math.exp(-decay * t) * Math.sin(TAU * freq * t));       // 0, swings +-1, dies out
const spring = (t, freq = 1.6, decay = 6) => (t <= 0 ? 0 : 1 - Math.exp(-decay * t) * Math.cos(TAU * freq * t));  // 0 to 1 with overshoot
const drift = (t, v, k = 0) => (t <= 0 ? 0 : k ? (v * (1 - Math.exp(-k * t))) / k : v * t);                       // distance with drag, exact
function bounce(t, h, g = 2400, e = 0.42, n = 4) {      // height above the floor, dropped from h, restitution e
  if (t <= 0) return h;
  const t0 = Math.sqrt((2 * h) / g);
  if (t < t0) return h - 0.5 * g * t * t;
  let v = g * t0 * e, tt = t - t0;
  for (let i = 0; i < n; i++) { const d = (2 * v) / g; if (tt < d) return v * tt - 0.5 * g * tt * tt; tt -= d; v *= e; }
  return 0;
}
function mulberry32(a) { return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const ease = (e) => (typeof e === "function" ? e : gsap.parseEase(e || "none"));
const $ = (s) => (typeof s === "string" ? document.querySelector(s) : s);

// ---------- groups and units ----------
const GROUPS = [], FRAME = [];
let seedN = 101;
function group(kind, units, box, extra = {}) {
  const G = Object.assign({ kind, units, effects: [], deforms: [], warps: [], _ord: {} }, box, extra);
  G.seed = extra.seed ?? (seedN += 7919);
  G.perspective = extra.perspective ?? 900;
  if (G.w == null) {                                    // box from the units
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const u of units) { x0 = Math.min(x0, u.bx); y0 = Math.min(y0, u.by); x1 = Math.max(x1, u.bx + u.w); y1 = Math.max(y1, u.by + u.h); }
    if (!units.length) x0 = y0 = x1 = y1 = 0;
    Object.assign(G, { bx: x0, by: y0, w: x1 - x0, h: y1 - y0 });
  }
  const cx = G.bx + G.w / 2, cy = G.by + G.h / 2;
  units.forEach((u, i) => {
    u.i = i; u.n = units.length; u.k = units.length > 1 ? i / (units.length - 1) : 0;
    u.x = u.bx + u.w / 2 - cx; u.y = u.by + u.h / 2 - cy;
    u.nx = G.w ? u.x / (G.w / 2) : 0; u.ny = G.h ? u.y / (G.h / 2) : 0;
    u.r = (salt = 0) => hash(G.seed + i * 31, salt, 977);
    u.last = {};
    // inline styles the representation set (a tint colour) are the rest state the writer returns to
    u.base = Object.assign({ w: 400 }, u.base, { color: (u.el && u.el.style && u.el.style.color) || "" });
  });
  GROUPS.push(G);
  return G;
}
// stagger order, 0..1 per unit
function order(G, mode = "index") {
  const key = typeof mode === "function" ? null : JSON.stringify(mode);
  if (key && G._ord[key]) return G._ord[key];
  const U = G.units;
  const v = typeof mode === "function" ? U.map(mode)
    : Array.isArray(mode) ? U.map((u) => Math.hypot(u.x - mode[0], u.y - mode[1]))
    : mode === "reverse" ? U.map((u) => -u.i)
    : mode === "center" ? U.map((u) => Math.abs(u.x) + Math.abs(u.y) * 0.5)
    : mode === "edges" ? U.map((u) => -(Math.abs(u.x) + Math.abs(u.y) * 0.5))
    : mode === "random" ? U.map((u) => u.r(91))
    : mode === "x" ? U.map((u) => u.x) : mode === "y" ? U.map((u) => u.y)
    : mode === "line" ? U.map((u) => (u.line || 0) + u.k * 0.001)
    : mode === "word" ? U.map((u) => (u.word || 0) + u.k * 0.001)
    : U.map((u) => u.i);
  const lo = Math.min(...v), hi = Math.max(...v);
  const out = v.map((x) => (hi > lo ? (x - lo) / (hi - lo) : 0));
  if (key) G._ord[key] = out;
  return out;
}

// ---------- effects: a window on the timeline and a pure function ----------
// fill: 'none' (only inside) | 'forwards' (hold the end) | 'backwards' (hold the start) | 'both'. static: always on.
function fx(G, o, fn, groupFn) {
  const e = { fn, group: groupFn || null, s: {},
    from: o.static ? -1 : o.from ?? 0, to: o.static ? -1 : o.to ?? o.from ?? 0, fill: o.static ? "both" : o.fill || "none" };
  e.back = e.fill === "both" || e.fill === "backwards";
  e.fwd = e.fill === "both" || e.fill === "forwards";
  (o.list ? G[o.list] : G.effects).push(e);
  return e;
}
function local(e, t) {
  let lt;
  if (t < e.from) { if (!e.back) return null; lt = 0; }
  else if (t > e.to) { if (!e.fwd) return null; lt = e.to - e.from; }
  else lt = t - e.from;
  const s = e.s, dur = e.to - e.from;
  s.t = t; s.lt = lt; s.dur = dur; s.p = dur > 0 ? lt / dur : 1; s.inside = t >= e.from && t <= e.to;
  return s;
}
// channels: x y z (px), r rx ry (deg), sx sy (x), kx ky (skew deg), o (x), w (weight delta), vary {axis: v}, blur, color, css {}
const C = {}, C2 = {};
function reset(c) { c.x = c.y = c.z = c.r = c.rx = c.ry = c.kx = c.ky = c.w = c.blur = 0; c.sx = c.sy = c.o = 1; c.color = c.css = c.vary = null; return c; }
function evalUnit(G, u, t, c) { reset(c); for (const e of G.effects) { const s = local(e, t); if (s) e.fn(u, s, c, G); } return c; }
function groupState(G, t) {
  const gc = { copies: false, hideOrig: false, filter: "" };
  for (const e of G.effects) if (e.group) { const s = local(e, t); if (s) e.group(s, gc, G); }
  return gc;
}
const isIdentity = (c) => Math.abs(c.x) < 0.05 && Math.abs(c.y) < 0.05 && Math.abs(c.z) < 0.05 && Math.abs(c.r) < 0.05 && Math.abs(c.rx) < 0.05 &&
  Math.abs(c.ry) < 0.05 && Math.abs(c.sx - 1) < 0.001 && Math.abs(c.sy - 1) < 0.001 && Math.abs(c.kx) < 0.05 && Math.abs(c.ky) < 0.05 && c.o > 0.999 && !c.color;

// ---------- DOM writer: compares against what it last wrote ----------
const put = (el, last, k, v) => { if (last[k] !== v) { el.style[k] = v; last[k] = v; } };
function writeDom(G, el, c, last, base) {
  const has3 = Math.abs(c.z) > 0.01 || Math.abs(c.rx) > 0.01 || Math.abs(c.ry) > 0.01;
  let tr = has3 ? `perspective(${G.perspective}px) translate3d(${f(c.x)}px,${f(c.y)}px,${f(c.z)}px) rotateX(${f(c.rx, 1)}deg) rotateY(${f(c.ry, 1)}deg)`
    : c.x || c.y ? `translate(${f(c.x)}px,${f(c.y)}px)` : "";
  if (c.r) tr += ` rotate(${f(c.r, 1)}deg)`;
  if (c.kx || c.ky) tr += ` skew(${f(c.kx, 1)}deg,${f(c.ky, 1)}deg)`;
  if (Math.abs(c.sx - 1) > 1e-4 || Math.abs(c.sy - 1) > 1e-4) tr += ` scale(${f(c.sx, 4)},${f(c.sy, 4)})`;
  put(el, last, "transform", tr.trim());
  put(el, last, "opacity", c.o >= 0.999 ? "" : f(clamp(c.o), 3));
  put(el, last, "fontWeight", c.w ? String(Math.round(clamp(base.w + c.w, 1, 1000))) : "");
  put(el, last, "fontVariationSettings", c.vary ? Object.entries(c.vary).map(([k, v]) => `'${k}' ${f(v, 1)}`).join(", ") : "");
  put(el, last, "filter", c.blur > 0.05 ? `blur(${f(c.blur, 1)}px)` : "");
  put(el, last, "color", c.color || base.color || "");
  if (c.css || last.css) {
    const prev = last.css || {}, next = c.css || {};
    for (const k in prev) if (!(k in next)) el.style[k] = "";
    for (const k in next) if (prev[k] !== next[k]) el.style[k] = next[k];
    last.css = c.css ? { ...c.css } : null;
  }
}
// group-level state; several groups may share one root, so the shared fields are rewritten every frame
function applyGroupState(G, gc) {
  if (G.copyBox) G.copyBox.style.visibility = gc.copies ? "inherit" : "hidden";
  const r = G.root;
  if (!r) return;
  (r._hide ||= {})[G.seed] = gc.hideOrig;
  (r._filt ||= {})[G.seed] = gc.filter;
  if (G.orig) G.orig.style.visibility = Object.values(r._hide).some(Boolean) ? "hidden" : "";
  if (r._baseFilter == null) { const b = getComputedStyle(r).filter; r._baseFilter = b && b !== "none" ? b : ""; }
  r.style.filter = [r._baseFilter, ...Object.values(r._filt)].filter(Boolean).join(" ");
}
function renderDom(G, t) {
  applyGroupState(G, groupState(G, t));
  const gh = G.ghosts;
  for (const u of G.units) {
    evalUnit(G, u, t, C);
    writeDom(G, u.el, C, u.last, u.base);
    if (gh) for (let k = 0; k < gh.n; k++) {          // motion-blur ghosts: the same unit `shutter` seconds earlier
      evalUnit(G, u, t - (gh.shutter * (k + 1)) / gh.n, C2);
      const d = Math.hypot(C2.x - C.x, C2.y - C.y, C2.z - C.z) + Math.abs(C2.r - C.r) * Math.max(u.w, u.h) * 0.01;
      C2.o *= gh.alpha * (1 - k / (gh.n + 1)) * clamp((d - gh.threshold) / (gh.threshold * 4 + 1));
      writeDom(G, u.ghosts[k], C2, u.ghostLast[k], u.base);
    }
  }
}
const onFrame = (fn) => FRAME.push(fn);
function renderAt(t) { for (const G of GROUPS) G.render(t); for (const fn of FRAME) fn(t); }
```

CSS for the representations:

```css
.tx-w { display: inline-block; white-space: nowrap; }      /* a word never breaks inside */
.tx-c { display: inline-block; position: relative; }        /* outer unit: the timeline tweens it */
.tx-i { display: inline-block; }                            /* inner unit: the effects write it */
.tx-o { display: contents; }                                /* the original under copies: no box of its own */
.tx-copies { position: absolute; left: 0; top: 0; pointer-events: none; visibility: hidden; }
.tx-copy { position: absolute; left: 0; top: 0; width: 100%; height: 100%; box-sizing: border-box; }
.tx-tint { -webkit-text-fill-color: currentColor; text-shadow: none; -webkit-text-stroke: 0; filter: none; background: none; }
.tx-tint * { color: inherit !important; -webkit-text-fill-color: currentColor !important; text-shadow: none !important;
             -webkit-text-stroke: 0 !important; background: none !important; filter: none !important; }
.tx-ghost { position: absolute; left: 0; top: 0; pointer-events: none; }
.tx-svg { position: absolute; left: 0; top: 0; overflow: visible; pointer-events: none; }
```

Outer and inner: the timeline owns split's outer spans and the element itself. The effects own the inner `.tx-i`, the clones and the paths. Never tween what the effects write, because two writers on one property flicker on seek. Tweening the element moves everything together, copies included. Groups expose `G.state` for values you tween on `tl` (for example `extrude`'s `depth` and `angle`).

## 5. Split: real text, Hangul-safe

The source used GSAP SplitText with `type: 'words,chars'`, which keeps line breaks between words under `word-break: keep-all`. This hand split does the same with no plugin and splits by grapheme, so a Hangul syllable, an emoji or a combining mark stays one unit. It reads plain text and `<br>`. For nested markup (an accent `<span>` inside the line), load SplitText from the same CDN version as GSAP (free since 3.13) and wrap its units the same way.

```js
function split(sel, { by = "chars", origin = "50% 50%", mask = false, seed } = {}) {
  const root = $(sel);
  if (getComputedStyle(root).position === "static") root.style.position = "relative";
  if (mask) fixClippedGlow(root);
  const seg = new Intl.Segmenter("ko", { granularity: "grapheme" });
  const lines = root.innerHTML.split(/<br\s*\/?>/i).map((h) => { const d = document.createElement("div"); d.innerHTML = h; return d.textContent.trim(); });
  root.textContent = "";
  const units = [];
  let word = 0;
  const unit = (parent, text, li) => {
    const o = document.createElement("span"), i = document.createElement("span");
    o.className = "tx-c"; i.className = "tx-i"; i.textContent = text; i.style.transformOrigin = origin;
    if (mask) o.style.overflow = "clip";
    o.appendChild(i); parent.appendChild(o);
    units.push({ el: i, outer: o, ch: text, word, line: li });
  };
  lines.forEach((line, li) => {
    if (li) root.appendChild(document.createElement("br"));
    if (by === "lines") { unit(root, line, li); word++; return; }
    line.split(/\s+/).forEach((wd, wi, arr) => {
      const w = document.createElement("span"); w.className = "tx-w"; root.appendChild(w);
      if (by === "words") unit(w, wd, li); else for (const s of seg.segment(wd)) unit(w, s.segment, li);
      if (wi < arr.length - 1) root.appendChild(document.createTextNode(" "));
      word++;
    });
  });
  const R = root.getBoundingClientRect(), k = root.offsetWidth / (R.width || 1);   // undo a scaled preview
  for (const u of units) {
    const b = u.outer.getBoundingClientRect();
    Object.assign(u, { bx: (b.left - R.left) * k, by: (b.top - R.top) * k, w: b.width * k, h: b.height * k,
      base: { w: parseFloat(getComputedStyle(u.el).fontWeight) || 400 } });
  }
  const G = group("split", units, {}, { root, seed });
  G.outer = units.map((u) => u.outer);
  G.inner = units.map((u) => u.el);
  G.render = (t) => renderDom(G, t);
  return G;
}
// a glow drawn with text-shadow is cut per box inside a clip and shows as faint rectangles: move it to drop-shadow
function fixClippedGlow(node) {
  const ts = getComputedStyle(node).textShadow;
  if (!ts || ts === "none") return;
  const m = ts.match(/(rgba?\([^)]*\)|#[0-9a-f]{3,8}|[a-z]+)\s+(-?[\d.]+)px\s+(-?[\d.]+)px\s+([\d.]+)px/i)
    || ts.match(/(-?[\d.]+)px\s+(-?[\d.]+)px\s+([\d.]+)px\s+(rgba?\([^)]*\)|#[0-9a-f]{3,8}|[a-z]+)/i);
  node.style.textShadow = "none";
  if (!m) return;
  const [c, x, y, b] = /[a-z#(]/i.test(m[1]) ? [m[1], m[2], m[3], m[4]] : [m[4], m[1], m[2], m[3]];
  const prev = getComputedStyle(node).filter;
  node.style.filter = `${prev && prev !== "none" ? prev + " " : ""}drop-shadow(${x}px ${y}px ${(+b * 0.4).toFixed(1)}px ${c})`;
}
```

`mask: true` clips each unit for a masked rise. HyperFrames' caption guidance asks for `overflow: visible`; the clip is intended here, and the glow moves to `drop-shadow` so it survives.

Hangul line breaking and fit:

- Put `word-break: keep-all` on the text so lines break between words, and `text-wrap: balance` on headings so a two-line title splits evenly.
- Avoid a single short word alone on the last line: adjust `max-width` or insert a `<br>` at a meaningful break.
- Mixed Hangul and Latin: Latin in Pretendard looks slightly smaller; bump English-only display words about 5%.
- Give every text container an explicit `width` or `max-width` and position it inside the safe area; never rely on text happening to fit.
- Estimate widths: Hangul about 0.95em per syllable, Latin about 0.55em per character, digits about 0.6em (tabular). A 120 px headline fits about 15 Hangul syllables per 1728 px line (1920 minus 2 × 96). If it doesn't fit, lower the size, shorten the phrase, or break into two balanced lines.
- Size from the measurement instead of the estimate when you can: `window.__hyperframes.fitTextFontSize(text, { fontFamily, fontWeight, maxWidth })` returns `{ fontSize }`. Divide `maxWidth` by any scale an effect adds (a `pop` overshoot, a `jelly` stretch).
- Inline-block characters lose kerning between them. Hangul barely kerns; for a Latin hero word, split by words or use outlines.

Kinetic headline (the source's `chars()`): split with `mask: true`, then rise the outer spans:

```js
const g = split("#s01-headline", { mask: true });
tl.fromTo(g.outer, { yPercent: 115 }, { yPercent: 0, duration: 0.85, ease: "expo.out", stagger: 0.035 }, 0.4);
// by line (a two-line statement): split(sel, { by: "lines", mask: true }), duration 1.0, power4.out, stagger 0.12
```

Use it for kinetic headlines, not for long body text (over about 250 characters).

## 6. Presets on any units

Pick by meaning, not by novelty. An effect that contradicts the line is worse than none. Times are scene seconds. `G` is any group (split, copies, glyphs, tiles) unless the table says otherwise.

| Preset | Works on | Says | Options and defaults |
|---|---|---|---|
| `wave(G, a, b)` | any | sea, sound, breath, crowd | `amp` 18 px, `length` 6 units per wave, `speed` 1.1/s, `rot` 6°, `scale` 0, `fade` 0.35 s |
| `float(G, a, b)` | any | under water, weightless, dream | `amp` 12 px, `speed` 0.35, `rot` 5°, `fade` 0.6 s |
| `breathe(G, a, b)` | split (variable font) | alive, pulse, emphasis without moving; any axis: stretch (`wdth`), 3D tilt (`XROT`), morph (`MORF`) | `axis` 'wght', `min` 250, `max` 900, `rest` mid, `speed` 0.8, `length` 8, `fade` 0.4 s |
| `jelly(G, at)` | any | soft, playful, cute, a landing | `amp` 0.32, `freq` 3.2 Hz, `decay` 4.2, `stagger` 0.035, `dur` 1.6 s, `skew` 10°, `order` 'center' |
| `pop(G, at)` | any | arrival, list items, friendly | `stagger` 0.045, `freq` 1.7, `decay` 7, `rise` 30 px, `dur` 1.2 s |
| `drop(G, at)` | any | weight, arrival with a thud | `height` 520 px, `gravity` 3200, `bounce` 0.38, `squash` 0.25, `stagger` 0.05, `order` 'random' |
| `tremble(G, a, b)` | any | fear, cold, pressure, urgency | `amp` 3 px, `rate` 30/s, `rot` 1.5°, `fade` 0.15 s |
| `flip(G, at)` | split, copies | change of state, split-flap board | `axis` 'x', `turns` 1, `dur` 0.7 s, `stagger` 0.05, ease power3.inOut |
| `scatter(G, at)` / `assemble` | any | explosion, letting go / forming, solution | `from` [0,0], `force` 900, `gravity` 900, `drag` 1.6, `spin` 360, `tumble` 0, `z` 0, `lift` 0.25, `spread` 0.9, `dur` 1.3 s, `stagger` 0 |
| `swirl(G, at)` | any | pulled in, drain, black hole (reverse: emerging) | `turns` 1.2, `radius` 0 (the end radius), `dur` 1.4 s, `stagger` 0.3, ease power2.in |
| `magnet(G, at)` | any | absorbed, sucked into a point (the trench, a logo) | `to` [0,300], `dur` 1.2 s, `stagger` 0.4, `shrink` 0.9, ease power3.in |
| `shatter(el, at)` | copies | impact, a record broken, failure, "the limit breaks" | section 8 |
| `glitch(el, a, b)` | copies | error, signal lost, hacked, uncertainty | section 8 |
| `extrude(el, o)` | copies | solid, monumental, weight | section 8 |
| `neon(G or el, at)` | split, element | night, sign, retro, "turning on" | section 9 |
| `drawOn(G, at)` | glyphs | handwriting, blueprint, signature | section 10 |
| `liquid(G, a, b)` | glyphs | water, heat, dizziness | section 10 |
| `shockwave(G, at)` | glyphs | impact ringing through, sonar, jelly | section 10 |
| `melt(G, at)` | glyphs | heat, sadness, pressure, collapse | section 10 |
| `ripple(G, a, b)` | tiles | reflection, under water, signal | section 11 |
| `dissolve(G, at)` / reverse | tiles | loss, memory, time / materialising | section 11 |
| `motionBlur(G)` | split, copies | speed; add it to fast scatter, shatter and swirl | section 8 |

Combine them sparingly: `drop` then `jelly` on landing; `shatter` with `blur` plus a flash, burst and shake at the impact point (section 12); `liquid` with a `shockwave` on the stressed word.

HyperFrames' motion guide calls breathing, floating or pulsing loops on landed titles a default that looks generated. Use `wave`, `float`, `breathe` and `tremble` only when the line means it (a deep-sea piece, a word that shivers), inside a window, then let the title hold still.

```js
function wave(G, from, to, { amp = 18, length = 6, speed = 1.1, rot = 6, scale = 0, fade = 0.35, order: om = "index" } = {}) {
  const ord = order(G, om), n = G.units.length;
  return fx(G, { from, to }, (u, s, c) => {
    const env = smooth(s.lt / fade) * smooth((s.dur - s.lt) / fade);
    const ph = TAU * (s.lt * speed - ord[u.i] * (n / length)), v = Math.sin(ph) * env;
    c.y += -amp * v; c.r += rot * Math.cos(ph) * env;
    if (scale) { c.sx *= 1 + scale * v; c.sy *= 1 + scale * v; }
  });
}
function float(G, from, to, { amp = 12, speed = 0.35, rot = 5, fade = 0.6 } = {}) {
  return fx(G, { from, to }, (u, s, c) => {
    const env = smooth(s.lt / fade) * smooth((s.dur - s.lt) / fade), k = s.t * speed;
    c.x += amp * noise(k, u.i * 3.1, 1) * env; c.y += amp * noise(k, u.i * 3.1, 2) * env; c.r += rot * noise(k, u.i * 3.1, 3) * env;
  });
}
// a variable-font axis breathes along the text. Default the weight (Pretendard 45 to 920)
function breathe(G, from, to, { axis = "wght", min = 250, max = 900, rest, speed = 0.8, length = 8, fade = 0.4, order: om = "index" } = {}) {
  const ord = order(G, om), n = G.units.length, r0 = rest ?? (min + max) / 2;
  return fx(G, { from, to }, (u, s, c) => {
    const env = smooth(s.lt / fade) * smooth((s.dur - s.lt) / fade);
    const v = lerp(min, max, 0.5 + 0.5 * Math.sin(TAU * (s.lt * speed - (ord[u.i] * n) / length)));
    if (axis === "wght") c.w += (v - u.base.w) * env; else (c.vary ||= {})[axis] = lerp(r0, v, env);
  });
}
// squash-and-stretch jiggle after a hit; feet stay planted
function jelly(G, at, { amp = 0.32, freq = 3.2, decay = 4.2, stagger = 0.035, dur = 1.6, skew = 10, order: om = "center" } = {}) {
  const ord = order(G, om), n = G.units.length;
  return fx(G, { from: at, to: at + dur + stagger * n }, (u, s, c) => {
    const lt = s.lt - ord[u.i] * stagger * n, v = wobble(lt, freq, decay), sy = 1 - amp * v;
    c.sx *= 1 + amp * 0.75 * v; c.sy *= sy;
    c.y += ((1 - sy) * u.h) / 2;                          // keep the baseline on the floor
    c.kx += skew * wobble(lt - 0.04, freq * 0.5, decay) * (u.nx || 0.3);
  });
}
function pop(G, at, { stagger = 0.045, freq = 1.7, decay = 7, rise = 30, dur = 1.2, order: om = "index" } = {}) {
  const ord = order(G, om), n = G.units.length;
  return fx(G, { from: at, to: at + dur + stagger * n, fill: "backwards" }, (u, s, c) => {
    const lt = s.lt - ord[u.i] * stagger * n, k = spring(lt, freq, decay);
    c.sx *= Math.max(0, k); c.sy *= Math.max(0, k); c.y += rise * (1 - clamp(k)); c.o *= clamp(lt * 12);
  });
}
function drop(G, at, { height = 520, gravity = 3200, bounce: e = 0.38, stagger = 0.05, squash = 0.25, dur = 1.4, order: om = "random" } = {}) {
  const ord = order(G, om), n = G.units.length, t0 = Math.sqrt((2 * height) / gravity);
  return fx(G, { from: at, to: at + dur + stagger * n, fill: "backwards" }, (u, s, c) => {
    const lt = s.lt - ord[u.i] * stagger * n;
    c.y -= bounce(lt, height, gravity, e);
    c.o *= clamp(lt * 20 + (lt > 0 ? 1 : 0));
    const sq = squash * wobble(lt - t0, 4, 9);
    if (lt > t0) { c.sy *= 1 - sq; c.sx *= 1 + sq * 0.8; c.y += (sq * u.h) / 2; }
  });
}
function tremble(G, from, to, { amp = 3, rate = 30, rot = 1.5, fade = 0.15 } = {}) {
  return fx(G, { from, to }, (u, s, c) => {
    const env = smooth(s.lt / fade) * smooth((s.dur - s.lt) / fade), q = Math.floor(s.t * rate);
    c.x += (hash(G.seed + u.i, q, 1) - 0.5) * 2 * amp * env; c.y += (hash(G.seed + u.i, q, 2) - 0.5) * 2 * amp * env;
    c.r += (hash(G.seed + u.i, q, 3) - 0.5) * 2 * rot * env;
  });
}
function flip(G, at, { dur = 0.7, stagger = 0.05, axis = "x", turns = 1, ease: ez = "power3.inOut", order: om = "index" } = {}) {
  const ord = order(G, om), n = G.units.length, E = ease(ez);
  return fx(G, { from: at, to: at + dur + stagger * n }, (u, s, c) => {
    const k = E(clamp((s.lt - ord[u.i] * stagger * n) / dur)) * 360 * turns;
    if (axis === "x") c.rx += k; else c.ry += k;
  });
}
// units fly apart from a point (group coordinates) and fade; reverse plays the flight backwards into place
function scatter(G, at, { dur = 1.3, force = 900, gravity = 900, drag = 1.6, spin = 360, tumble = 0, lift = 0.25, z = 0, spread = 0.9,
  stagger = 0, from = [0, 0], fadeAt = 0.5, reverse = false, ease: ez = "power3.out", order: om } = {}) {
  const P = from, ord = order(G, om || P), R = Math.max(G.w, G.h, 1), E = ease(ez);
  const move = (u, lt, c) => {
    if (lt <= 0) return;
    const dx = u.x - P[0], dy = u.y - P[1], d = Math.hypot(dx, dy) || 1;
    const ang = Math.atan2(dy, dx) + (u.r(2) - 0.5) * TAU * spread * 0.5;
    const sp = (force * (0.45 + 0.9 * u.r(1))) / (1 + d / (0.7 * R));
    const vx = Math.cos(ang) * sp, vy = Math.sin(ang) * sp - force * lift * u.r(3);
    c.x += drift(lt, vx, drag); c.y += drift(lt, vy, drag) + 0.5 * gravity * lt * lt;
    c.z += drift(lt, z * (u.r(6) - 0.3), drag);
    c.r += (u.r(4) - 0.5) * 2 * spin * lt;
    if (tumble) { c.rx += (u.r(7) - 0.5) * 2 * tumble * lt; c.ry += (u.r(8) - 0.5) * 2 * tumble * lt; }
    c.o *= 1 - smooth((lt - dur * fadeAt) / (dur * (1 - fadeAt)));
  };
  return fx(G, { from: at, to: at + dur + stagger, fill: reverse ? "backwards" : "forwards" }, (u, s, c) => {
    const lt = s.lt - ord[u.i] * stagger;
    if (!reverse) return move(u, lt, c);
    move(u, dur * (1 - E(clamp(lt, 0, dur) / dur)), c);
  });
}
const assemble = (G, at, o = {}) => scatter(G, at, { fadeAt: 0.55, ...o, reverse: true });
// a vortex: units spiral into a point (radius > 0 leaves them on a ring); reverse spirals out into place
function swirl(G, at, { dur = 1.4, turns = 1.2, radius = 0, stagger = 0.3, reverse = false, ease: ez = "power2.in", order: om = "center" } = {}) {
  const ord = order(G, om), E = ease(ez), out = ease("power3.out");
  return fx(G, { from: at, to: at + dur + stagger, fill: reverse ? "backwards" : "forwards" }, (u, s, c) => {
    let k = clamp((s.lt - ord[u.i] * stagger) / dur);
    k = reverse ? 1 - out(k) : E(k);
    const a = Math.atan2(u.y, u.x) + TAU * turns * k, r = lerp(Math.hypot(u.x, u.y), radius, k);
    c.x += Math.cos(a) * r - u.x; c.y += Math.sin(a) * r - u.y; c.r += 360 * turns * k;
    c.o *= 1 - smooth((k - 0.6) / 0.4); c.sx *= 1 - 0.5 * k; c.sy *= 1 - 0.5 * k;
  });
}
// units are pulled toward a point (group coordinates) and swallowed
function magnet(G, at, { to: P = [0, 300], dur = 1.2, stagger = 0.4, shrink = 0.9, ease: ez = "power3.in", order: om } = {}) {
  const ord = order(G, om || [-P[0], -P[1]]), E = ease(ez);          // default order as in the source
  return fx(G, { from: at, to: at + dur + stagger, fill: "forwards" }, (u, s, c) => {
    const k = E(clamp((s.lt - ord[u.i] * stagger) / dur));
    c.x += (P[0] - u.x) * k; c.y += (P[1] - u.y) * k; c.sx *= 1 - shrink * k; c.sy *= 1 - shrink * k;
    c.r += (u.r(5) - 0.5) * 180 * k; c.o *= 1 - smooth((k - 0.75) / 0.25);
  });
}
```

## 7. Writing your own effects

Units carry their rest geometry and identity:

| Field | Meaning |
|---|---|
| `x, y` | centre relative to the group centre (px); `nx, ny` the same in -1 to 1 |
| `w, h` | size of the unit |
| `i, n, k` | index, count, `i/(n-1)` |
| `ch, word, line` | the character, word index, line index (split and glyphs) |
| `r(salt)` | a stable hash 0 to 1 for this unit; use different salts for independent values |
| `el` | the element the effects write (split: the inner `.tx-i`; copies: the clone; glyphs: the path or g) |

Channels are reset every frame. Add to `x y z r rx ry kx ky w blur`; multiply `sx sy o`. `vary` holds absolute axis values (the last writer per axis wins), `color` is a string, `css` is an escape hatch of `{ prop: value }`.

An effect is `fx(G, { from, to, fill }, (u, s, c, G) => { … }, (s, gc, G) => { … })` with `s = { t, lt, dur, p, inside }`. `lt` is seconds since `from`, clamped by the fill; `p` is `lt / dur`. The optional group function sets `gc.copies` (show the copies), `gc.hideOrig` (hide the original under them) and `gc.filter` (a CSS filter on the root). `{ static: true }` is always on.

A held value (outside the window, held by `fill`) should read `s.lt` or `s.p`, which are clamped, so a filled effect actually holds still. Something that keeps moving after its window (a hum, a flicker that never ends) keeps its window open to the scene's end.

Physics is closed forms of time (`drift`, `bounce`, `x = v*t + 0.5*g*t*t`), never stepped frame by frame, so any frame can be computed on its own. To make a reusable effect, write a function that takes a group and options and calls `fx`, `deform` or `warp`, as the presets do. Copy one and change it.

```js
// pressure crushes the letters (each buckles its own way), then they hold
fx(g, { from: at, to: at + 0.9, fill: "forwards" }, (u, s, c) => {
  const k = spring(s.lt - u.r(1) * 0.12, 2.2, 7);
  c.sy *= 1 - 0.45 * k; c.sx *= 1 + 0.18 * k; c.kx += (u.r(2) - 0.5) * 16 * k;
});

// sinking: letters fall slowly with drag and sway, the deeper the slower (a word dropped into the sea)
fx(g, { from: at, to: at + 3, fill: "forwards" }, (u, s, c) => {
  const lt = s.lt - u.r(3) * 0.4;
  c.y += drift(lt, 260, 0.9);                            // terminal-velocity fall, exact
  c.x += 14 * Math.sin(lt * 2.2 + u.i) * Math.min(1, lt);
  c.r += 9 * Math.sin(lt * 1.7 + u.r(4) * 6);
  c.o *= 1 - smooth((lt - 1.8) / 1.2);
});

// sonar reveal: letters pop in as a ring passes them (order by distance from a point)
const ord = order(g, [-300, 0]);
fx(g, { from: at, to: at + 1.2, fill: "backwards" }, (u, s, c) => {
  const k = spring(s.lt - ord[u.i] * 0.6, 2, 8);
  c.sx *= k; c.sy *= k; c.o *= clamp((s.lt - ord[u.i] * 0.6) * 10);
});

// glyph outlines breathe: each piece swells from its own centre (deformers get the piece)
deform(gp, { from: a, to: b }, (x, y, s, piece) => {
  const k = 0.06 * Math.sin(s.t * 3) * smooth(s.lt / 0.4);
  return [(x - piece.c[0]) * k, (y - piece.c[1]) * k];
});

// heat haze on raster type: rows shimmer with noise
warp(gr, { from: a, to: b, axis: "x" }, (v, s) => 4 * noise(v * 0.04, s.t * 3));
```

`hash(a, b, c)` gives stable flicker per frame (`Math.floor(t * 24)`) and glitch beats. `ease('expo.out')` turns any GSAP ease into a function from 0..1 to 0..1. `order(G, mode)` takes `'index' 'reverse' 'center' 'edges' 'random' 'x' 'y' 'line' 'word'`, a point `[x, y]` (distance from it) or `u => value`.

To aim an FXKit burst at an impact point, convert a point of an element to stage coordinates (layout, no transforms):

```js
function stageXY(sel, fx = 0.5, fy = 0.5) {
  const el = $(sel), S = $("#root"), a = el.getBoundingClientRect(), b = S.getBoundingClientRect(), k = S.offsetWidth / (b.width || 1);
  return [(a.left - b.left + fx * a.width) * k, (a.top - b.top + fy * a.height) * k];   // measure before tweens move it
}
```

## 8. Copies: shards, bands, layers

`copies(el, { cells | n, clip, tint, style, behind, depth3d, html, paintOrder })` puts N full clones of the element's content over it. Each clone is clipped to its cell or tinted, and together they rebuild the original exactly. While an effect sets `gc.copies` and `gc.hideOrig`, the copies stand in for the original. Because they are identical at rest, the swap is invisible.

- Your own cuts are polygons in the element's box (px). `shardCells(w, h, { pieces, impact, seed })` gives glass, denser near the impact; `bandCells` gives horizontal slices. Any polygons work: a grid for tiles, radial wedges for a pie burst, a single diagonal for a sword cut.
- Copies are snapshots of the content at build time. For content that changes (odometer, counter), pass `{ html: '10,935m' }` with the final text.
- The element must not sit inside an `overflow: hidden` box if pieces should fly out of it. Mark that box `data-layout-allow-overflow` for `check`.
- Each copy is a full text layer: keep shards at or under about 40. `motionBlur` multiplies that by its samples.

```js
function copies(sel, { n = 1, cells = null, clip, tint, style, behind = false, depth3d = false, html, paintOrder, seed, perspective } = {}) {
  const root = $(sel);
  if (getComputedStyle(root).position === "static") root.style.position = "relative";
  let orig = root.querySelector(":scope > .tx-o");
  if (!orig) {
    orig = document.createElement("span"); orig.className = "tx-o";
    [...root.childNodes].filter((x) => !(x.classList && x.classList.contains("tx-copies"))).forEach((x) => orig.appendChild(x));
    root.prepend(orig);
  }
  const st = getComputedStyle(root), box = { w: root.clientWidth, h: root.clientHeight };
  const wrap = document.createElement("div");
  wrap.className = "tx-copies"; wrap.setAttribute("aria-hidden", "true"); wrap.setAttribute("data-layout-ignore", "");
  // CSS size, not the measured px: a rounded width made a shrink-to-fit line wrap inside its copies in a HyperFrames render
  Object.assign(wrap.style, { width: "100%", height: "100%" });
  if (behind) wrap.style.zIndex = "-1";
  if (depth3d) wrap.style.transformStyle = root.style.transformStyle = "preserve-3d";
  else if (behind) root.style.isolation = "isolate";
  const layout = { display: st.display === "inline" ? "block" : st.display, flexDirection: st.flexDirection, flexWrap: st.flexWrap,
    alignItems: st.alignItems, justifyContent: st.justifyContent, gap: st.gap, padding: st.padding };
  const content = html ?? orig.innerHTML, N = cells ? cells.length : n, els = [], units = [];
  for (let i = 0; i < N; i++) {
    const d = document.createElement("div");
    d.className = "tx-copy" + (tint ? " tx-tint" : "");
    Object.assign(d.style, layout);
    d.innerHTML = content;
    d.querySelectorAll("[id],[data-var-text]").forEach((x) => { x.removeAttribute("id"); x.removeAttribute("data-var-text"); });
    let cx = box.w / 2, cy = box.h / 2, x0 = 0, y0 = 0, x1 = box.w, y1 = box.h;
    if (cells) {
      const P = cells[i];
      d.style.clipPath = `polygon(${P.map((p) => `${f(p[0], 1)}px ${f(p[1], 1)}px`).join(",")})`;
      [cx, cy] = centroid(P);
      x0 = Math.min(...P.map((p) => p[0])); x1 = Math.max(...P.map((p) => p[0]));
      y0 = Math.min(...P.map((p) => p[1])); y1 = Math.max(...P.map((p) => p[1]));
    } else if (clip) d.style.clipPath = clip(i, box);
    d.style.transformOrigin = `${f(cx, 1)}px ${f(cy, 1)}px`;
    if (tint) d.style.color = tint(i);
    if (style) Object.assign(d.style, style(i) || {});
    els.push(d);
    units.push({ el: d, bx: cx - (x1 - x0) / 2, by: cy - (y1 - y0) / 2, w: x1 - x0, h: y1 - y0, cell: cells && cells[i] });
  }
  (paintOrder ? paintOrder(els) : els).forEach((d) => wrap.appendChild(d));
  root.appendChild(wrap);
  const G = group("copies", units, { bx: 0, by: 0, w: box.w, h: box.h }, { root, orig, copyBox: wrap, seed, perspective });
  G.render = (t) => renderDom(G, t);
  return G;
}
function centroid(P) {
  let a = 0, x = 0, y = 0;
  for (let i = 0; i < P.length; i++) {
    const [x0, y0] = P[i], [x1, y1] = P[(i + 1) % P.length], k = x0 * y1 - x1 * y0;
    a += k; x += (x0 + x1) * k; y += (y0 + y1) * k;
  }
  if (Math.abs(a) < 1e-6) return [P.reduce((s, p) => s + p[0], 0) / P.length, P.reduce((s, p) => s + p[1], 0) / P.length];
  return [x / (3 * a), y / (3 * a)];
}
// Voronoi cells of pts inside [x0, y0, x1, y1] by half-plane clipping; fine for up to 80 cells
function voronoi(pts, [x0, y0, x1, y1]) {
  return pts.map((p, i) => {
    let poly = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
    for (let j = 0; j < pts.length && poly.length; j++) {
      if (j === i) continue;
      const q = pts[j], mx = (p[0] + q[0]) / 2, my = (p[1] + q[1]) / 2, nx = q[0] - p[0], ny = q[1] - p[1];
      const side = (v) => (v[0] - mx) * nx + (v[1] - my) * ny;                // <= 0: on p's side
      const out = [];
      for (let k = 0; k < poly.length; k++) {
        const a = poly[k], b = poly[(k + 1) % poly.length], sa = side(a), sb = side(b);
        if (sa <= 0) out.push(a);
        if ((sa <= 0) !== (sb <= 0)) { const tt = sa / (sa - sb); out.push([a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt]); }
      }
      poly = out;
    }
    return poly;
  }).filter((P) => P.length >= 3);
}
// glass: a share `focus` of the seed points cluster near the impact, so shards are smaller there
function shardCells(w, h, { pieces = 26, impact = [0.5, 0.5], margin, seed = 1, focus = 0.45 } = {}) {
  const m = margin ?? Math.max(24, 0.3 * h), ix = impact[0] * w, iy = impact[1] * h, R = Math.max(w, h), pts = [];
  for (let k = 0; k < pieces; k++) {
    if (k < pieces * focus) {
      const a = hash(seed, k, 1) * TAU, rr = Math.pow(hash(seed, k, 2), 1.5) * 0.38 * R;
      pts.push([ix + Math.cos(a) * rr, iy + Math.sin(a) * rr * 0.75]);
    } else pts.push([-m + hash(seed, k, 3) * (w + 2 * m), -m + hash(seed, k, 4) * (h + 2 * m)]);
  }
  return voronoi(pts, [-m, -m, w + m, h + m]);
}
// horizontal bands with a margin so glows are not cut
function bandCells(w, h, { bands = 7, margin, seed = 1 } = {}) {
  const m = margin ?? Math.max(24, 0.3 * h), ws = Array.from({ length: bands }, (_, i) => 0.35 + hash(seed, i, 5));
  const sum = ws.reduce((a, b) => a + b, 0), cells = [];
  let y = -m;
  ws.forEach((wt, i) => { const y2 = i === bands - 1 ? h + m : y + (wt / sum) * (h + 2 * m); cells.push([[-m, y], [w + m, y], [w + m, y2], [-m, y2]]); y = y2; });
  return cells;
}
```

### shatter

Glass break: the element cracks at an impact point, the shards part by a hairline (the background shows through the cuts) and twist a little, then burst outward with gravity, spin and tumble. The copies stand in from the impact on. Reverse: shards fly in and fuse. Defaults: `pieces` 26, `impact` [0.5, 0.5] (fractions of the box), `crack` 0.22 s, `gap` 3 px, `dur` 1.6 s, `force` 1100, `gravity` 1500, `drag` 1.3, `spin` 300, `tumble` 420, `z` 260, `lift` 0.3, `spread` 0.5, `fadeAt` 0.55, ease expo.out, `blur: true` adds ghosts (3 samples, 0.035 s shutter), `html` for changing content.

```js
function shatter(sel, at, o = {}) {
  const root = $(sel), seed = o.seed ?? (seedN += 7919), imp = o.impact || [0.5, 0.5];
  const G = copies(root, { cells: shardCells(root.clientWidth, root.clientHeight, { pieces: o.pieces ?? 26, impact: imp, seed, margin: o.margin }),
    seed, html: o.html, perspective: o.perspective });
  if (o.blur) motionBlur(G, typeof o.blur === "object" ? o.blur : { samples: 3, shutter: 0.035 });
  const P = [(imp[0] - 0.5) * G.w, (imp[1] - 0.5) * G.h], R = Math.max(G.w, G.h, 1);
  const { crack = 0.22, gap = 3, dur = 1.6, reverse: rev = false } = o, total = crack + dur;
  scatter(G, at + (rev ? 0 : crack), { dur, force: o.force ?? 1100, gravity: o.gravity ?? 1500, drag: o.drag ?? 1.3, spin: o.spin ?? 300,
    tumble: o.tumble ?? 420, z: o.z ?? 260, lift: o.lift ?? 0.3, spread: o.spread ?? 0.5, from: P, fadeAt: 0.55, reverse: rev, ease: o.ease || "expo.out" });
  fx(G, { from: rev ? at + dur : at, to: rev ? at + total : at + crack, fill: "both" }, (u, s, c) => {
    const k = rev ? 1 - smooth(s.p) : smooth(s.p);
    const dx = u.x - P[0], dy = u.y - P[1], d = Math.hypot(dx, dy) || 1;
    const g = gap * k * (0.6 + 0.8 * u.r(11)) * (1.4 - 0.8 * Math.min(1, d / R));
    c.x += (dx / d) * g; c.y += (dy / d) * g; c.r += (u.r(12) - 0.5) * 2.4 * k;
  }, (s, gc) => { gc.copies = gc.hideOrig = rev ? s.t < at + total : s.t >= at; });
  G.impact = P;
  return G;
}
```

Sell it at the impact point: `const [x, y] = stageXY('#s03-title', 0.62, 0.55)`, then `burst(x, y, at)`, `flash(at)`, `shake('#s03-world', at)` (section 12).

### glitch

Digital glitch: the element is sliced into bands that jump sideways on a hashed beat, a few skew, with an RGB split behind. Defaults: `bands` 7, `amount` 42 px, `rate` 24 beats/s, `density` 0.55 (share of beats that glitch), `rgb` true with `c1` rgb(255,48,96) and `c2` rgb(48,240,255), 0.08 s envelope at both window edges. A band jumps on 60% of glitching beats and skews (±15°) on 15%.

```js
function glitch(sel, from, to, { bands = 7, amount = 42, rate = 24, density = 0.55, rgb = true, c1 = "rgb(255,48,96)", c2 = "rgb(48,240,255)", html, seed } = {}) {
  const root = $(sel);
  seed = seed ?? (seedN += 7919);
  const G = copies(root, { cells: bandCells(root.clientWidth, root.clientHeight, { bands, seed }), seed, html });
  const burstAt = (t) => {
    const q = Math.floor(t * rate), env = smooth((t - from) / 0.08) * smooth((to - t) / 0.08);
    return hash(seed, q, 3) < density ? env * (0.35 + 0.65 * hash(seed, q, 4)) : 0;
  };
  fx(G, { from, to }, (u, s, c) => {
    const b = burstAt(s.t), q = Math.floor(s.t * rate);
    if (!b) return;
    if (hash(seed + u.i, q, 7) < 0.6) c.x += (hash(seed + u.i, q, 8) - 0.5) * 2 * amount * b;
    if (hash(seed + u.i, q, 9) < 0.15) c.kx += (hash(seed + u.i, q, 10) - 0.5) * 30 * b;
  }, (s, gc) => { gc.copies = gc.hideOrig = true; });
  if (rgb) {
    const T = copies(root, { n: 2, tint: (i) => [c1, c2][i], style: () => ({ mixBlendMode: "screen" }), seed: seed + 1, html });
    T.copyBox.style.zIndex = "-1";
    root.style.isolation = "isolate";
    fx(T, { from, to }, (u, s, c) => {
      const b = burstAt(s.t), q = Math.floor(s.t * rate);
      c.x += (u.i ? 1 : -1) * (4 + amount * 0.22 * b) * (0.6 + 0.4 * hash(seed, q, 11));
      c.y += (u.i ? -1 : 1) * 2 * b; c.o *= 0.25 + 0.75 * b;
    }, (s, gc) => { gc.copies = true; });
    G.rgb = T;
  }
  return G;
}
```

### extrude

Solid type: tinted copies stacked behind the face. `mode: 'offset'` gives poster block letters along `angle` (degrees, 90 = down); `mode: 'z'` gives true depth for 3D rotations of the element (tween `rotationY`/`rotationX` with `transformPerspective` on `tl`). Defaults: `layers` 14, `depth` 26 px, `angle` 125°, side colour = face mixed 55% toward black, end shade = side mixed 55% toward black, optional `edge` colour on the first layer. `G.state.depth` and `G.state.angle` can be tweened on `tl` (`tl.fromTo(G.state, { depth: 0 }, { depth: 26, … })`). Colours passed in must be `rgb()` strings.

```js
const parseRGB = (s) => { const m = String(s || "").match(/rgba?\(([^)]+)\)/); if (!m) return [255, 255, 255, 1]; const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p[3] ?? 1]; };
const rgba = (c, a = 1) => `rgba(${Math.round(c[0])},${Math.round(c[1])},${Math.round(c[2])},${f(clamp(a * (c[3] ?? 1)), 3)})`;
const mix = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k), lerp(a[3] ?? 1, b[3] ?? 1, k)];
function extrude(sel, { layers = 14, mode = "offset", depth = 26, angle = 125, side, shade, edge, html } = {}) {
  const root = $(sel), base = parseRGB(getComputedStyle(root).color);
  const sd = side ? parseRGB(side) : mix(base, [0, 0, 0, 1], 0.55), end = shade ? parseRGB(shade) : mix(sd, [0, 0, 0, 1], 0.55), ed = edge ? parseRGB(edge) : null;
  const G = copies(root, { n: layers, behind: true, depth3d: mode === "z", html, paintOrder: (els) => els.slice().reverse(),
    tint: (i) => rgba(ed && i === 0 ? ed : mix(sd, end, i / Math.max(1, layers - 1))) });
  G.state = { depth, angle };
  fx(G, { static: true }, (u, s, c) => {
    const d = (G.state.depth * (u.i + 1)) / layers;
    if (mode === "z") c.z -= d; else { const a = (G.state.angle * Math.PI) / 180; c.x += Math.cos(a) * d; c.y += Math.sin(a) * d; }
  }, (s, gc) => { gc.copies = G.state.depth > 0.3; });
  return G;
}
```

### motionBlur

Ghost copies of each unit, evaluated `shutter` seconds earlier, fade in only when the unit moved more than `threshold` px. Defaults: `samples` 4, `shutter` 0.04 s, `alpha` 0.5, `threshold` 1.5. HyperFrames also has render-time blur: `data-motion-blur="on"` on the composition root plus `data-motion-blur-events="on"`, because this motion is written from a timeline callback. Prefer that for a whole film with fast movers; keep the ghosts for one burst that must streak.

```js
function motionBlur(G, { samples = 4, shutter = 0.04, alpha = 0.5, threshold = 1.5 } = {}) {
  G.ghosts = { n: samples, shutter, alpha, threshold };
  for (const u of G.units) {
    u.ghosts = []; u.ghostLast = [];
    for (let k = 0; k < samples; k++) {
      const g = u.el.cloneNode(true);
      g.classList.add("tx-ghost"); g.setAttribute("aria-hidden", "true"); g.setAttribute("data-layout-ignore", ""); g.style.opacity = "0";
      u.el.parentNode.insertBefore(g, u.el);
      u.ghosts.push(g); u.ghostLast.push({ opacity: "0" });
    }
  }
  return G;
}
```

## 9. Neon

A neon sign: the text ignites with a hashed flicker (30 Hz beats whose chance of being lit grows over `ignite`), then hums on smooth noise. On a split group each letter flickers on its own and the glow is a `drop-shadow` pair on the root; on a plain element the whole element flickers through `brightness`. Defaults: `radius` 22 px, `ignite` 0.9 s, `hum` 0.06 (depth of the hum), `unlit` 0.12 (opacity of an unlit tube), colour from the element. The hum is a function of `t`, so the window stays open until `to` (default: the scene's end); after `to` the value at `to` holds.

```js
function neon(target, at, { color, radius = 22, ignite = 0.9, hum = 0.06, unlit = 0.12, to = Infinity } = {}) {
  const isG = !!(target && target.units);
  const G = isG ? target : group("root", [], { bx: 0, by: 0, w: 0, h: 0 }, { root: $(target) });
  if (!isG) G.render = (t) => applyGroupState(G, groupState(G, t));
  const col = parseRGB(color || getComputedStyle(G.root).color), seed = G.seed, end = Math.max(at, to);
  const glow = (k) => `drop-shadow(0 0 ${f(radius * 0.18)}px ${rgba(col, 0.95 * k)}) drop-shadow(0 0 ${f(radius)}px ${rgba(col, 0.75 * k)})`;
  const lit = (t, salt) => {
    t = Math.min(t, end);                                 // after `to`: the value at `to`
    if (t < at) return 0;
    const lt = t - at;
    if (lt >= ignite) return 1 - hum * (0.5 + 0.5 * noise(lt * 7, salt));
    const q = Math.floor(lt * 30), p = lt / ignite;
    return hash(seed + salt, q, 21) < Math.pow(p, 0.7) * 0.9 + 0.08 ? 0.75 + 0.25 * hash(seed, q, 22) : 0.06;
  };
  fx(G, { from: at, to: end, fill: "both" }, (u, s, c) => { c.o *= unlit + (1 - unlit) * lit(s.t, u.i + 1); },
    (s, gc) => { const k = lit(s.t, 0); gc.filter = `${glow(k)} brightness(${f(isG ? 1 : unlit + (1 - unlit) * k, 3)})`; });
  return G;
}
```

Don't tween `filter` on an element that neon writes; the two writers fight. Neon needs a reason in the story: night, a sign, retro, "turning on".

## 10. Glyph outlines

Outlines let the letter shapes move: Hangul splitting into its jamo, strokes bending, melting, drawing on, morphs and 3D extrusion. Outline only the lines the video shows. Under the OFL FAQ 1.1, outlines used for graphics and video titling are design use; never dump a character set.

### Making the outline data

The source's `text_to_paths.mjs` cannot run here. This Node script does the same work: lay out the line, flatten every contour, group contours into pieces (an outer contour with its holes), merge overlapping contours, and resample the rings for deformers. Install `opentype.js` and `polygon-clipping` in a tools folder outside the project's `assets/`.

```js
// make-glyphs.mjs: node make-glyphs.mjs <font.ttf|otf> <key> "<text, \n for lines>" [size=220] [step=3] [align=center] >> assets/glyphs.js
import fs from "node:fs";
import opentype from "opentype.js";
import polyclip from "polygon-clipping";

const [file, key, text, size = 220, step = 3, align = "center"] = process.argv.slice(2);
const buf = fs.readFileSync(file), font = opentype.parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
const S = +size, ST = +step, k = S / font.unitsPerEm, asc = font.ascender * k, desc = -font.descender * k, LH = 1.15 * S;
const r1 = (v) => Math.round(v * 10) / 10;
const area = (p) => { let a = 0; for (let i = 0; i < p.length; i += 2) { const j = (i + 2) % p.length; a += p[i] * p[j + 1] - p[j] * p[i + 1]; } return a / 2; };
const inside = (p, x, y) => { let c = false; for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) { const xi = p[i], yi = p[i + 1], xj = p[j], yj = p[j + 1]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; };

function flatten(cmds) {                                   // contours as flat [x, y, ...] at about 1 px
  const out = []; let cur = null, px = 0, py = 0;
  const seg = (len, fn) => { const n = Math.max(2, Math.ceil(len)); for (let i = 1; i <= n; i++) cur.push(...fn(i / n)); };
  for (const c of cmds) {
    if (c.type === "M") { if (cur && cur.length >= 6) out.push(cur); cur = [c.x, c.y]; }
    else if (c.type === "L") cur.push(c.x, c.y);
    else if (c.type === "Q") seg(Math.hypot(c.x1 - px, c.y1 - py) + Math.hypot(c.x - c.x1, c.y - c.y1),
      (t) => [(1 - t) ** 2 * px + 2 * (1 - t) * t * c.x1 + t * t * c.x, (1 - t) ** 2 * py + 2 * (1 - t) * t * c.y1 + t * t * c.y]);
    else if (c.type === "C") seg(Math.hypot(c.x1 - px, c.y1 - py) + Math.hypot(c.x2 - c.x1, c.y2 - c.y1) + Math.hypot(c.x - c.x2, c.y - c.y2),
      (t) => [(1 - t) ** 3 * px + 3 * (1 - t) ** 2 * t * c.x1 + 3 * (1 - t) * t * t * c.x2 + t ** 3 * c.x,
              (1 - t) ** 3 * py + 3 * (1 - t) ** 2 * t * c.y1 + 3 * (1 - t) * t * t * c.y2 + t ** 3 * c.y]);
    else if (c.type === "Z") { if (cur && cur.length >= 6) out.push(cur); cur = null; continue; }
    px = c.x; py = c.y;
  }
  if (cur && cur.length >= 6) out.push(cur);
  return out;
}
// pieces: an outer contour (even nesting depth) with the holes directly inside it, then overlapping pieces merged
function merged(contours) {
  const C = contours.map((pts) => ({ pts, a: area(pts), depth: 0, parent: -1 }));
  const contains = (B, A) => {
    if (Math.abs(A.a) >= Math.abs(B.a)) return false;
    const n = A.pts.length / 2, s = Math.max(1, Math.floor(n / 7)); let hit = 0, tot = 0;
    for (let i = 0; i < n; i += s) { tot++; if (inside(B.pts, A.pts[2 * i], A.pts[2 * i + 1])) hit++; }
    return hit >= tot * 0.85;
  };
  C.forEach((A, i) => C.forEach((B, j) => { if (i !== j && contains(B, A)) { A.depth++; if (A.parent < 0 || Math.abs(B.a) < Math.abs(C[A.parent].a)) A.parent = j; } }));
  const ring = (p) => { const r = []; for (let i = 0; i < p.length; i += 2) r.push([p[i], p[i + 1]]); r.push(r[0]); return r; };
  const polys = C.map((A, i) => (A.depth % 2 ? null : [A, ...C.filter((H) => H.depth % 2 && H.parent === i)].map((x) => ring(x.pts)))).filter(Boolean);
  return polys.length ? polyclip.union(...polys) : [];
}
function simplify(pts, tol) {                              // Ramer-Douglas-Peucker on a closed ring of [x, y]
  if (pts.length < 8) return pts;
  const keep = new Uint8Array(pts.length);
  const rdp = (a, b) => {
    let md = 0, mi = -1; const [ax, ay] = pts[a], [bx, by] = pts[b], dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1e-9;
    for (let i = a + 1; i < b; i++) { const d = Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / L; if (d > md) { md = d; mi = i; } }
    if (md > tol && mi > 0) { keep[mi] = 1; rdp(a, mi); rdp(mi, b); }
  };
  const half = Math.floor(pts.length / 2);
  keep[0] = keep[half] = keep[pts.length - 1] = 1; rdp(0, half); rdp(half, pts.length - 1);
  return pts.filter((_, i) => keep[i]);
}
function resample(r, step) {                               // points every `step` px along a closed flat ring, winding kept
  const n = r.length / 2; if (n < 3) return r;
  let per = 0; for (let i = 0; i < n; i++) { const j = (i + 1) % n; per += Math.hypot(r[2 * j] - r[2 * i], r[2 * j + 1] - r[2 * i + 1]); }
  const m = Math.max(6, Math.round(per / step)), segL = per / m, out = [];
  let i = 0, acc = 0, need = 0, ax = r[0], ay = r[1];
  while (out.length < m * 2) {
    const j = (i + 1) % n, bx = r[2 * j], by = r[2 * j + 1], L = Math.hypot(bx - ax, by - ay);
    if (acc + L >= need) { const t = L ? (need - acc) / L : 0; out.push(r1(ax + (bx - ax) * t), r1(ay + (by - ay) * t)); need += segL; continue; }
    acc += L; ax = bx; ay = by; i = j;
    if (i === 0 && acc > per + segL) break;
  }
  return out;
}
function piece(poly) {                                     // d, area-weighted centroid (holes subtract), bbox, rings
  const fine = poly.map((rg) => simplify(rg.slice(0, -1), 0.2).flat().map(r1));
  const d = fine.map((p) => { let s = ""; for (let i = 0; i < p.length; i += 2) s += (i ? "L" : "M") + p[i] + " " + p[i + 1]; return s + "Z"; }).join("");
  const s0 = Math.sign(area(fine[0])) || 1; let sx = 0, sy = 0, sa = 0;
  fine.forEach((p, ri) => {
    let x = 0, y = 0;
    for (let i = 0; i < p.length; i += 2) { const j = (i + 2) % p.length, cr = p[i] * p[j + 1] - p[j] * p[i + 1]; x += (p[i] + p[j]) * cr; y += (p[i + 1] + p[j + 1]) * cr; }
    const a = area(p), sg = ri === 0 ? 1 : Math.sign(a) === s0 ? -1 : 1;
    sx += (sg * x) / 6; sy += (sg * y) / 6; sa += sg * a;
  });
  const xs = fine[0].filter((_, i) => i % 2 === 0), ys = fine[0].filter((_, i) => i % 2 === 1);
  const b = [r1(Math.min(...xs)), r1(Math.min(...ys)), r1(Math.max(...xs)), r1(Math.max(...ys))];
  const c = Math.abs(sa) > 1e-3 ? [r1(sx / sa), r1(sy / sa)] : [r1((b[0] + b[2]) / 2), r1((b[1] + b[3]) / 2)];
  return { d, c, b, rings: fine.map((p) => resample(p, ST)) };
}

const lines = text.split(/\\n|\n/);
const laid = lines.map((line) => {
  const chars = [...line]; let x = 0;
  const items = chars.map((ch, i) => {
    const g = font.charToGlyph(ch);                        // per code point: no ligatures, so units match characters
    if (!g.index && ch.trim()) throw new Error(`${file} has no glyph for ${JSON.stringify(ch)}: change the text or the font (no fallback)`);
    const it = { g, ch, x };
    x += g.advanceWidth * k + (chars[i + 1] ? font.getKerningValue(g, font.charToGlyph(chars[i + 1])) * k : 0);
    return it;
  });
  return { items, width: x };
});
const w = Math.ceil(Math.max(1, ...laid.map((l) => l.width))), h = Math.ceil(LH * lines.length), glyphs = [];
let word = 0;
laid.forEach((L, li) => {
  const x0 = align === "center" ? (w - L.width) / 2 : align === "right" ? w - L.width : 0;
  const base = li * LH + (LH - (asc + desc)) / 2 + asc;
  for (const it of L.items) {
    if (!it.ch.trim()) { word++; continue; }
    glyphs.push({ ch: it.ch, line: li, word, x: r1(x0 + it.x), pieces: merged(flatten(it.g.getPath(x0 + it.x, base, S).commands)).map(piece) });
  }
  word++;
});
process.stdout.write(`window.GLYPHS = window.GLYPHS || {}; window.GLYPHS[${JSON.stringify(key)}] = ${JSON.stringify({ text, size: S, w, h, glyphs })};\n`);
```

Output per key: `{ text, size, w, h, glyphs: [{ ch, line, word, x, pieces: [{ d, c, b, rings }] }] }`. `d` is the outline of one piece, `rings` the same contours resampled every `step` px as flat `[x, y, x, y, …]`, `c` and `b` the centroid and bbox. Coordinates are px in the text block, origin top-left, y down. Use `step` 4 to 6 for 3D.

Load it in the scene with `<script src="assets/glyphs.js"></script>` before the scene script, or paste the line into the script. No fetch at render time.

Fonts and the outline data:

- opentype.js reads TTF, OTF and WOFF, not WOFF2, and does not instance variable fonts. Use the static instance at the weight you want (Pretendard ships static files per weight).
- A character the font lacks is an error; there is no fallback.
- Overlapping contours are merged by default. Pretendard's variable outlines keep strokes as overlapping shapes, which show as inner lines while drawing on, darker patches where fading pieces overlap, and seams on bevelled 3D. Union the pieces even for static files; it costs little.
- Merged, a Hangul piece is a jamo ("해연" became ㅎ ㅐ ㅇ ㅕ ㄴ in the source, from variable Pretendard at 800), and assembling a syllable from its jamo is something only Korean type can do. Piece boundaries follow the font's outlines, not Unicode: with this script and the static Pretendard ExtraBold OTF, ㅎ comes out as two pieces (the top strokes and the circle) and the ㅇ of 연 is joined to its ㅕ, because those outlines touch in that file. Group pieces into jamo by hand (by index) when the effect needs exact jamo. To keep the overlapping strokes as separate pieces (finer debris, letters coming apart stroke by stroke), skip `polyclip.union` and accept those artefacts. Look at the result before building on it: render the group with each piece in a different colour.
- Honk and Nabla are colour (COLRv1) fonts: outlines don't carry their colour layers.
- The outline layout and the browser's can differ by about 1 px. Don't expect a glyph group to sit pixel-exact on DOM text; swap during motion or behind a flash.

### The glyph group

`glyphs(container, key, { by: 'piece' | 'glyph', anchor, x, y, fill, stroke })` puts an SVG in an HTML container at its origin; `anchor` picks the point of the text block placed there. The fill defaults to `currentColor`, so CSS `color` styles it. Units are pieces (each outline with its holes) or whole glyphs.

```js
const SVGNS = "http://www.w3.org/2000/svg";
const svgEl = (tag, attrs, parent) => { const n = document.createElementNS(SVGNS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; };
function ringsToD(rings, disp) {
  let d = "";
  for (const R of rings) {
    for (let i = 0; i < R.length; i += 2) { let x = R[i], y = R[i + 1]; if (disp) { const v = disp(x, y); x += v[0]; y += v[1]; } d += (i ? "L" : "M") + f(x, 1) + " " + f(y, 1); }
    d += "Z";
  }
  return d;
}
function glyphs(container, key, { by = "piece", fill = "currentColor", stroke, strokeWidth = 2, anchor = [0, 0], x = 0, y = 0, seed } = {}) {
  const data = window.GLYPHS[key], host = $(container);
  if (getComputedStyle(host).position === "static") host.style.position = "relative";
  const svg = svgEl("svg", { class: "tx-svg", width: data.w, height: data.h, viewBox: `0 0 ${data.w} ${data.h}`, "aria-hidden": "true" }, host);
  svg.style.left = f(x - anchor[0] * data.w) + "px"; svg.style.top = f(y - anchor[1] * data.h) + "px";
  const g = svgEl("g", { fill, "fill-rule": "nonzero" }, svg);
  if (stroke) { g.setAttribute("stroke", stroke); g.setAttribute("stroke-width", strokeWidth); g.setAttribute("stroke-linejoin", "round"); }
  const units = [], paths = [];
  data.glyphs.forEach((gl, gi) => {
    const parent = by === "glyph" ? svgEl("g", {}, g) : g;
    const recs = gl.pieces.map((pc) => { const r = { el: svgEl("path", { d: pc.d }, parent), rings: pc.rings, d: pc.d, c: pc.c, b: pc.b, last: "" }; paths.push(r); return r; });
    const unit = (el, b, cx, cy, ps) => ({ el, ch: gl.ch, glyph: gi, line: gl.line, word: gl.word, bx: b[0], by: b[1], w: b[2] - b[0], h: b[3] - b[1], cx, cy, paths: ps });
    if (by === "piece") recs.forEach((r) => units.push(unit(r.el, r.b, r.c[0], r.c[1], [r])));
    else if (recs.length) {
      const b = [Math.min(...recs.map((r) => r.b[0])), Math.min(...recs.map((r) => r.b[1])), Math.max(...recs.map((r) => r.b[2])), Math.max(...recs.map((r) => r.b[3]))];
      units.push(unit(parent, b, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, recs));
    }
  });
  const G = group("glyphs", units, { bx: 0, by: 0, w: data.w, h: data.h }, { seed });
  Object.assign(G, { data, svg, g, paths });
  for (const u of units) for (const p of u.paths) p.unit = u;
  G.render = (t) => renderGlyphs(G, t);
  return G;
}
function renderGlyphs(G, t) {
  const active = G.deforms.map((e) => [e, local(e, t)]).filter((x) => x[1]);
  if (active.length || G._deformed) {                    // deformers bend every outline point
    for (const p of G.paths) {
      const d = active.length ? ringsToD(p.rings, (x, y) => { let dx = 0, dy = 0; for (const [e, s] of active) { const v = e.fn(x, y, s, p, p.unit); if (v) { dx += v[0]; dy += v[1]; } } return [dx, dy]; }) : p.d;
      if (d !== p.last) { p.el.setAttribute("d", d); p.last = d; }
    }
    G._deformed = active.length > 0;
  }
  G.svg.style.filter = groupState(G, t).filter;
  for (const u of G.units) {
    const c = evalUnit(G, u, t, C), L = u.last;
    const sx = c.sx * Math.cos((c.ry * Math.PI) / 180), sy = c.sy * Math.cos((c.rx * Math.PI) / 180);   // SVG has no 3D: tilt as foreshortening
    let tr = "";
    if (c.x || c.y || c.r || c.kx || Math.abs(sx - 1) > 1e-4 || Math.abs(sy - 1) > 1e-4) {
      tr = `translate(${f(u.cx + c.x)} ${f(u.cy + c.y)})`;
      if (c.r) tr += ` rotate(${f(c.r, 1)})`;
      if (c.kx) tr += ` skewX(${f(c.kx, 1)})`;
      if (Math.abs(sx - 1) > 1e-4 || Math.abs(sy - 1) > 1e-4) tr += ` scale(${f(sx, 4)} ${f(sy, 4)})`;
      tr += ` translate(${f(-u.cx)} ${f(-u.cy)})`;
    }
    if (tr !== L.t) { tr ? u.el.setAttribute("transform", tr) : u.el.removeAttribute("transform"); L.t = tr; }
    const op = c.o >= 0.999 ? "" : f(clamp(c.o), 3);
    if (op !== L.o) { op ? u.el.setAttribute("opacity", op) : u.el.removeAttribute("opacity"); L.o = op; }
    const col = c.color || "";
    if (col !== L.c) { col ? u.el.setAttribute("fill", col) : u.el.removeAttribute("fill"); L.c = col; }
  }
}
// bend outlines: fn(x, y, s, piece, unit) returns [dx, dy] in block px; piece.c centroid, piece.b bbox. Unit channels still apply on top.
const deform = (G, o, fn) => fx(G, { ...o, list: "deforms" }, fn);
// outlines as polygons for three.js ExtrudeGeometry: [{ outer, holes, glyph, ch }], y up, centred
function shapes(key, { flipY = true, center = true } = {}) {
  const data = window.GLYPHS[key], cx = center ? data.w / 2 : 0, cy = center ? data.h / 2 : 0, out = [];
  const ring = (R) => { const a = []; for (let i = 0; i < R.length; i += 2) a.push([R[i] - cx, flipY ? cy - R[i + 1] : R[i + 1] - cy]); return a; };
  data.glyphs.forEach((gl, gi) => gl.pieces.forEach((pc) => out.push({ outer: ring(pc.rings[0]), holes: pc.rings.slice(1).map(ring), glyph: gi, ch: gl.ch })));
  return out;
}
```

Strokes and jamo flying apart in 3D: one three.js mesh per piece from `shapes()`, driven from the same frame driver. Merged contours matter most there, because each piece's bevel ridge shows through an overlapping one.

### drawOn

Outlines draw on as strokes, then fill, then the stroke fades (signature, blueprint, neon tube). Defaults: `dur` 1.4 s, `stagger` 0.06, `fillDelay` 0.75 × dur, `fillDur` 0.5 s, `width` 2.5, `stroke` currentColor, ease power2.inOut, `keepStroke` false. The source used DrawSVGPlugin; this uses the `pathLength` dash trick, which needs no plugin. A gap longer than the path hides it cleanly. The dash restarts on each subpath, so a hole finishes at its own pace; load DrawSVGPlugin if that shows.

```js
function drawOn(G, at, { dur = 1.4, stagger = 0.06, fillDelay = dur * 0.75, fillDur = 0.5, stroke = "currentColor", width = 2.5, ease: ez = "power2.inOut", keepStroke = false } = {}) {
  const els = G.paths.map((p) => p.el);
  els.forEach((p) => { p.setAttribute("stroke", stroke); p.setAttribute("stroke-width", width); p.setAttribute("stroke-linejoin", "round");
    p.setAttribute("pathLength", "100"); p.setAttribute("stroke-dasharray", "100 120"); });
  tl.fromTo(els, { strokeDashoffset: 110 }, { strokeDashoffset: 0, duration: dur, ease: ez, stagger }, at);
  tl.fromTo(els, { fillOpacity: 0 }, { fillOpacity: 1, duration: fillDur, ease: "power1.out", stagger }, at + fillDelay);
  if (!keepStroke) tl.fromTo(els, { strokeOpacity: 1 }, { strokeOpacity: 0, duration: fillDur, stagger, immediateRender: false }, at + fillDelay + fillDur * 0.5);
  return G;
}
```

A morph between two outlines (`tl.to(path, { morphSVG: otherD })`) needs MorphSVGPlugin; on `tl`, it seeks.

### liquid, shockwave, melt

```js
// points flow on smooth noise (under water, heat, dream): amp 7 px, scale 0.014, speed 0.7, fade 0.5 s
function liquid(G, from, to, { amp = 7, scale = 0.014, speed = 0.7, fade = 0.5 } = {}) {
  return deform(G, { from, to }, (x, y, s) => {
    const env = smooth(s.lt / fade) * smooth((s.dur - s.lt) / fade), z = s.t * speed;
    return [amp * env * noise(x * scale, y * scale, z), amp * env * noise(x * scale + 31.7, y * scale, z + 9.1)];
  });
}
// a wave runs through the outlines from a point (default bottom centre): amp 14 px, speed 900 px/s, freq 6, decay 3.5, dur 1.6 s
function shockwave(G, at, { from: P = [G.w / 2, G.h], amp = 14, speed = 900, freq = 6, decay = 3.5, dur = 1.6 } = {}) {
  return deform(G, { from: at, to: at + dur }, (x, y, s) => {
    const dx = x - P[0], dy = y - P[1], d = Math.hypot(dx, dy) || 1, v = amp * wobble(s.lt - d / speed, freq, decay);
    return [(dx / d) * v, (dy / d) * v];
  });
}
// outlines sag and drip downward in uneven columns (heat, sadness, pressure): drop 200 px, dur 2.2 s, scale 0.018, power1.in
function melt(G, at, { dur = 2.2, drop = 200, scale = 0.018, ease: ez = "power1.in", reverse = false } = {}) {
  const E = ease(ez), out = ease("power3.out");
  return deform(G, { from: at, to: at + dur, fill: reverse ? "backwards" : "forwards" }, (x, y, s) => {
    const k = reverse ? 1 - out(s.p) : E(s.p);
    const low = clamp(y / G.h), col = 0.5 + 0.5 * noise(x * scale, 4.2), drip = 0.2 + 0.8 * col * col * col;
    return [noise(y * 0.03, x * 0.01, 7) * 5 * k, drop * k * drip * (0.15 + 0.85 * Math.pow(low, 1.6))];
  });
}
```

Melt puts most of its motion late in the window. Judge it over the whole window, not from one early frame.

## 11. Raster tiles

The text drawn once into an offscreen canvas, then cut into tiles. Tiles at home draw as one image, so the text stays crisp until a tile moves; moved tiles draw one by one. `mode: 'dot'` fills squares of the tile's colour, faster for 2 to 3 px particles. Sizes 2 to 4 read as particles, 6 to 14 as fragments.

Each tile group needs its own `<canvas width="1920" height="1080">` in the scene HTML: the group clears its whole canvas every frame.

```html
<canvas id="s13-dust" width="1920" height="1080" style="position:absolute; inset:0; width:100%; height:100%; pointer-events:none" data-layout-ignore></canvas>
```

```js
const R = await raster("흩어지는 글자", { family: '"Pretendard"', weight: 800, size: 170, color: "#eaf7ff" });
const g = tiles(R, { canvas: "#s13-dust", x: 960, y: 520, size: 5 });   // stage coordinates
ripple(g, a, b); dissolve(g, at, { sweep: 0.8 });
```

`raster` loads exactly these glyphs first. A canvas silently uses a system font when the family is missing or lacks a character, so run the probe in section 13. It also takes `gradient` (`[[0, '#fff'], [1, '#59f3e0']]`), `stroke`, `strokeWidth`, `tracking`, `lineHeight` and multi-line `\n`.

```js
async function raster(text, { family = '"Pretendard"', weight = 800, size = 160, color = "#ffffff", stroke, strokeWidth, gradient,
  tracking = 0, lineHeight = 1.15, align = "center", pad, scale = 2, italic = false } = {}) {
  const font = `${italic ? "italic " : ""}${weight} ${size}px ${family}`;
  await document.fonts.load(font, text);
  const p = pad ?? Math.round(size * 0.18), lh = lineHeight * size, lines = String(text).split("\n");
  const m = document.createElement("canvas").getContext("2d"); m.font = font;
  const widthOf = (s) => m.measureText(s).width + tracking * Math.max(0, [...s].length - 1);
  const ws = lines.map(widthOf), w = Math.ceil(Math.max(...ws, 1) + p * 2), h = Math.ceil(lh * lines.length + p * 2);
  const cv = document.createElement("canvas"); cv.width = Math.round(w * scale); cv.height = Math.round(h * scale);
  const c = cv.getContext("2d", { willReadFrequently: true });        // read back below: keep it on the CPU
  c.setTransform(scale, 0, 0, scale, 0, 0); c.font = font; c.textBaseline = "alphabetic";
  let fill = color;
  if (gradient) { fill = c.createLinearGradient(0, p, 0, h - p); for (const [k, col] of gradient) fill.addColorStop(k, col); }
  c.fillStyle = fill;
  lines.forEach((line, li) => {
    let x = align === "left" ? p : align === "right" ? w - p - ws[li] : (w - ws[li]) / 2;
    const y = p + li * lh + size * 0.86;
    const draw = (s, xx) => { if (stroke) { c.lineJoin = "round"; c.lineWidth = strokeWidth || size * 0.05; c.strokeStyle = stroke; c.strokeText(s, xx, y); } c.fillText(s, xx, y); };
    if (!tracking) draw(line, x); else for (const ch of line) { draw(ch, x); x += widthOf(ch) + tracking; }
  });
  return { canvas: cv, w, h, s: scale, data: c.getImageData(0, 0, cv.width, cv.height) };
}
// every tile with any visible pixel is a unit: a tile left out would stay behind when the others fly away
function tiles(R, { canvas, x, y, anchor = [0.5, 0.5], size = 6, mode = "image", threshold = 0, seed } = {}) {
  const cv = $(canvas), D = R.data, S = R.s, units = [];
  const ox = (x ?? cv.width / 2) - anchor[0] * R.w, oy = (y ?? cv.height / 2) - anchor[1] * R.h;
  for (let ty = 0; ty < R.h; ty += size) for (let tx = 0; tx < R.w; tx += size) {
    let a = 0, r = 0, g = 0, b = 0, n = 0;
    const x0 = Math.floor(tx * S), y0 = Math.floor(ty * S), x1 = Math.min(D.width, Math.floor((tx + size) * S)), y1 = Math.min(D.height, Math.floor((ty + size) * S));
    for (let yy = y0; yy < y1; yy++) for (let xx = x0; xx < x1; xx++) {
      const k = (yy * D.width + xx) * 4, al = D.data[k + 3] / 255;
      a += al; r += D.data[k] * al; g += D.data[k + 1] * al; b += D.data[k + 2] * al; n++;
    }
    if (!n || a * 255 < 0.5 || a / n < threshold) continue;
    units.push({ tx, ty, bx: tx, by: ty, w: Math.min(size, R.w - tx), h: Math.min(size, R.h - ty), a: a / n, rgb: [r / a, g / a, b / a] });
  }
  const scratch = document.createElement("canvas"); scratch.width = R.canvas.width; scratch.height = R.canvas.height;
  const G = group("tiles", units, { bx: 0, by: 0, w: R.w, h: R.h }, { seed });
  Object.assign(G, { R, canvas: cv, g2: cv.getContext("2d"), ox, oy, mode, scratch, sc: scratch.getContext("2d"), strip: 2 });
  G.render = (t) => renderTiles(G, t);
  return G;
}
function renderTiles(G, t) {
  const { g2, R, ox, oy, sc } = G, S = R.s, moved = [];
  g2.setTransform(1, 0, 0, 1, 0, 0); g2.clearRect(0, 0, G.canvas.width, G.canvas.height);
  for (const u of G.units) { const c = evalUnit(G, u, t, C); if (!isIdentity(c)) moved.push([u, { ...c }]); }
  // base image minus the tiles that left home
  sc.globalCompositeOperation = "source-over"; sc.clearRect(0, 0, G.scratch.width, G.scratch.height); sc.drawImage(R.canvas, 0, 0);
  if (moved.length) {
    sc.globalCompositeOperation = "destination-out"; sc.fillStyle = "#000";
    for (const [u] of moved) sc.fillRect(u.tx * S - 0.5, u.ty * S - 0.5, u.w * S + 1, u.h * S + 1);
    sc.globalCompositeOperation = "source-over";
  }
  g2.globalAlpha = 1;
  const warps = G.warps.map((e) => [e, local(e, t)]).filter((x) => x[1]);
  if (!warps.length) g2.drawImage(G.scratch, 0, 0, G.scratch.width, G.scratch.height, ox, oy, R.w, R.h);
  else {                                                   // rows shift sideways (axis x) or columns shift vertically (axis y)
    const st = G.strip, xs = warps.filter(([e]) => e.axis !== "y"), ys = warps.filter(([e]) => e.axis === "y");
    const off = (list, v, other) => { let d = 0; for (const [e, s] of list) d += e.fn(v, s, other) || 0; return d; };
    if (!ys.length) for (let yy = 0; yy < R.h; yy += st) g2.drawImage(G.scratch, 0, yy * S, G.scratch.width, st * S, ox + off(xs, yy - R.h / 2, 0), oy + yy, R.w, st);
    else for (let xx = 0; xx < R.w; xx += st) {
      const dy = off(ys, xx - R.w / 2, 0), dx = xs.length ? off(xs, 0, xx - R.w / 2) : 0;
      g2.drawImage(G.scratch, xx * S, 0, st * S, G.scratch.height, ox + xx + dx, oy + dy, st, R.h);
    }
  }
  for (const [u, c] of moved) {                            // the tiles that moved
    if (c.o <= 0.004) continue;
    g2.globalAlpha = clamp(c.o);
    const cx = ox + u.bx + u.w / 2 + c.x, cy = oy + u.by + u.h / 2 + c.y;
    const sx = c.sx * Math.cos((c.ry * Math.PI) / 180), sy = c.sy * Math.cos((c.rx * Math.PI) / 180);
    if (G.mode === "dot") {
      g2.fillStyle = c.color || `rgb(${u.rgb.map(Math.round).join(",")})`;
      const rw = u.w * Math.abs(sx) * Math.sqrt(u.a), rh = u.h * Math.abs(sy) * Math.sqrt(u.a);
      g2.fillRect(cx - rw / 2, cy - rh / 2, rw, rh);
    } else {
      g2.save(); g2.translate(cx, cy); if (c.r) g2.rotate((c.r * Math.PI) / 180); g2.scale(sx || 1e-4, sy || 1e-4);
      g2.drawImage(R.canvas, u.tx * S, u.ty * S, u.w * S, u.h * S, -u.w / 2, -u.h / 2, u.w, u.h); g2.restore();
    }
  }
  g2.globalAlpha = 1;
}
// bend pixels: fn(v, s, other) returns px. axis 'x': each row shifts sideways (v = row y from centre); 'y': each column shifts down
function warp(G, o, fn) { const e = fx(G, { ...o, list: "warps" }, fn); e.axis = o.axis || "x"; if (o.strip) G.strip = o.strip; return e; }
```

```js
// rows ripple sideways (under water, mirage, signal): amp 10 px, length 90 px, speed 1.4, fade 0.4 s
function ripple(G, from, to, { amp = 10, length = 90, speed = 1.4, fade = 0.4, axis = "x" } = {}) {
  return warp(G, { from, to, axis }, (v, s) => {
    const env = smooth(s.lt / fade) * smooth((s.dur - s.lt) / fade);
    return amp * env * (Math.sin(TAU * (v / length - s.lt * speed)) + 0.35 * noise(v * 0.05, s.t * 2));
  });
}
// the text crumbles into dust that drifts away (reverse: gathers from dust). dur 1.6 s, sweep 0.9 s left to right,
// rise 120 px, wind 140 px, turbulence 50 px, power2.in; 15% of each tile's start is random so the edge is ragged
function dissolve(G, at, { dur = 1.6, sweep = 0.9, rise = 120, wind = 140, turbulence = 50, reverse = false, ease: ez = "power2.in", order: om = "x" } = {}) {
  const ord = order(G, om), E = ease(ez), out = ease("power3.out");
  return fx(G, { from: at, to: at + dur + sweep, fill: reverse ? "backwards" : "forwards" }, (u, s, c) => {
    let k = clamp((s.lt - (ord[u.i] * 0.85 + u.r(1) * 0.15) * sweep) / dur);
    k = reverse ? 1 - out(k) : E(k);
    if (k <= 0) return;
    c.x += wind * k * (0.5 + u.r(2)) + turbulence * noise(u.x * 0.02, u.y * 0.02, k * 3) * k;
    c.y += -rise * k * (0.4 + u.r(3)) + turbulence * noise(u.x * 0.02 + 9, u.y * 0.02, k * 3) * k;
    c.r += (u.r(4) - 0.5) * 240 * k; c.sx *= 1 - 0.6 * k; c.sy *= 1 - 0.6 * k;
    c.o *= 1 - smooth((k - 0.35) / 0.65);
  });
}
```

Cost grows with the number of moving tiles. In the source's gallery, size 5 over a full line had p95 about 5 ms per frame and dot tiles of size 3 peaked at 15 ms. Use size 4 or more for whole lines.

## 12. FXKit effects

The impact kit and its relatives, drawn on one canvas and a few layers written in the scene HTML. Particles are closed form, flares follow a source formula, and every DOM effect is a pair of `fromTo` tweens.

### When to use what

One primary effect per beat, chosen because it says what the line says. The impact kit (burst, flash, shake, punch) belongs only on the moments that truly peak in the story, not everywhere and not to fill a count. The source production's viewer preferred it calm: no expanding rings, flashes at most 0.08 peak over at least 0.7 s, and no punch zoom at all.

| Effect | Use it for | Avoid |
|---|---|---|
| `burst` spark, ember | a reveal, an arrival, a number landing; embers for heat, volcanoes, danger | every entrance (noise) |
| `burst` bubble, dust, debris | underwater moves, landings on a floor, impacts on a surface | dust in mid-water with no floor |
| `burst` converge | light gathering into a logo, a dot, a final symbol | |
| `burst` warp | zoom-through transitions, sudden speed | static holds |
| `ping`, `pingWipe` | the signature section change (sonar, radar, ripples, detection) | more than one transition family per piece |
| `flare`, `flareSource` | a light source a lens would see: the sun in the sky, a lamp facing camera, a hero glow | underwater or "inside" a scene with no camera logic (reads as a cross on nothing) |
| `leak` | a soft scene change, a warm or cool mood turn | over text that must be read |
| `sfx` | a comic beat: 쿵!, 콩!, 휙! at a physical impact | serious or sad lines |
| `punch` (0.02 to 0.05) | the single hit of a big beat | more than about 10 per 3 minutes |
| `shake` (6 to 12 px) | an impact on that element or scene | text that must stay readable for long |
| `odometer`, `rollTo` | hero numbers that count (depth, money, years) | numbers that don't change |
| `glintOver` | the moment a hero number or title settles | moving text |
| `kick` | mono kickers, codes, coordinates (deterministic scramble) | Korean body text |
| `wipe` | labels and captions-as-design that write on | headlines (use the split rise) |
| split rise (section 5) | kinetic headlines | long body text (over about 250 characters) |

### Layers and setup

```html
<div id="s04-world" class="fx-world">…the scene's content…</div>
<div id="s04-rings" class="fx-layer" data-layout-ignore></div>
<canvas id="s04-fx" class="fx-canvas" width="1920" height="1080" data-layout-ignore></canvas>
<div id="s04-over" class="fx-layer" data-layout-ignore></div>
<div id="s04-flash" class="fx-layer" data-layout-ignore></div>
```

Stack them by `z-index` in that order (the source used rings 31, canvas 32, SFX and leaks 34, flash 60). Give persistent HUD layers a higher `z-index` if they must stay on top.

```css
.fx-layer { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
.fx-canvas { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
.fx-flash { position: absolute; inset: 0; pointer-events: none; opacity: 0; }
/* a 200px circle scaled by GSAP (size 1 = 200px diameter) */
.fx-ring { position: absolute; left: 0; top: 0; width: 200px; height: 200px; margin: -100px 0 0 -100px; border-radius: 50%; box-sizing: border-box;
           border: 3px solid var(--fx-ring, rgb(var(--fx-accent-rgb, 89, 243, 224))); opacity: 0; }
/* comic SFX word: display font with a white outline */
.fx-sfx { position: absolute; left: 0; top: 0; font-family: var(--display); font-weight: 900; font-size: 130px; line-height: 1; white-space: nowrap;
          color: var(--fx-sfx, var(--accent-2, #ff7a45));
          text-shadow: 5px 0 0 #fff, -5px 0 0 #fff, 0 5px 0 #fff, 0 -5px 0 #fff, 4px 4px 0 #fff, -4px 4px 0 #fff, 4px -4px 0 #fff, -4px -4px 0 #fff, 0 12px 0 rgba(0,0,0,.35); }
/* light leak: a huge soft blob swept across the frame */
.fx-leak { position: absolute; left: -20%; top: -20%; width: 140%; height: 140%; mix-blend-mode: screen; pointer-events: none; opacity: 0;
           background: radial-gradient(closest-side at 50% 50%, rgba(190,255,248,.6), rgba(89,243,224,.18) 45%, rgba(0,0,0,0) 100%); }
.fx-leak.warm { background: radial-gradient(closest-side at 50% 50%, rgba(255,226,170,.6), rgba(255,140,90,.18) 45%, rgba(0,0,0,0) 100%); }
/* odometer: each digit a column clipped to 1em. No text-shadow on digits: the glow is a filter on the wrapper */
.fx-odo { display: inline-block; white-space: nowrap; text-shadow: none; filter: var(--fx-odo-glow, drop-shadow(0 8px 18px rgba(0,6,18,.5))); }
.fx-od { display: inline-block; height: 1em; overflow: hidden; vertical-align: -0.145em; line-height: 1;
         -webkit-mask-image: linear-gradient(180deg, transparent 0%, #000 7%, #000 93%, transparent 100%);
         mask-image: linear-gradient(180deg, transparent 0%, #000 7%, #000 93%, transparent 100%); }
.fx-odo-mono .fx-od { vertical-align: -0.2em; }
.fx-odsep { display: inline-block; overflow: hidden; vertical-align: top; }
.fx-ods { display: block; }
.fx-ods i { display: block; height: 1em; line-height: 1; font-style: normal; }
/* glint: an overlay copy of the text painted only inside a moving light band (tween --gx) */
.fx-glo { position: absolute; left: 0; right: 0; top: 0; white-space: nowrap; pointer-events: none; text-shadow: none; text-align: inherit;
          color: transparent; -webkit-text-fill-color: transparent;
          background-image: linear-gradient(105deg, rgba(255,255,255,0) 0%, rgba(255,255,255,0) 42%, rgba(255,255,255,.95) 48%, rgba(220,255,250,.9) 51%, rgba(255,255,255,0) 57%, rgba(255,255,255,0) 100%);
          background-size: 300% 100%; background-position: var(--gx, 100%) 0; -webkit-background-clip: text; background-clip: text; }
```

Colours: the kit does not read your palette. Pass the accent as an `r,g,b` triplet, or every effect stays cyan:

```js
const hex = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();   // '#ff5a36'
const ACCENT = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(",");          // '255,90,54'
$("#root").style.setProperty("--fx-accent-rgb", ACCENT);
```

Per call: `burst(…, { color: 'r,g,b' })`, `ring(…, { color })`, `pingWipe(…, { color, rgb })`. Per element: `--fx-ring` (ring border), `--fx-sfx` (SFX colour; falls back to `--accent-2`, then orange), `--fx-odo-glow` (odometer filter).

```js
const FXC = $("#s04-fx"), fctx = FXC.getContext("2d"), W = FXC.width, H = FXC.height;
const RINGS = $("#s04-rings"), OVER = $("#s04-over"), FLASH = $("#s04-flash"), WORLD = $("#s04-world");
const rand = (seed) => mulberry32(seed);
const mk = (tag, cls, parent) => { const d = document.createElement(tag); if (cls) d.className = cls; parent.appendChild(d); return d; };
// a position: seconds, or a GSAP label ('c03', 'c03+=0.2', 'c03_end-=0.4'). 'c03' + 0.05 is the string 'c030.05', which GSAP puts at the end
function at(pos) {
  if (typeof pos === "number") return pos;
  const m = String(pos).match(/^([\w-]+?)(?:([+-])=([\d.]+))?$/);
  if (!m || tl.labels[m[1]] == null) throw new Error(`can't resolve position "${pos}": use seconds or a label`);
  return tl.labels[m[1]] + (m[2] ? (m[2] === "-" ? -1 : 1) * +m[3] : 0);
}
// soft round glow sprite, pre-rendered once
function sprite(rgb, size = 128) {
  const cv = document.createElement("canvas"); cv.width = cv.height = size;
  const c = cv.getContext("2d"), g = c.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  g.addColorStop(0, `rgba(${rgb},1)`); g.addColorStop(0.55, `rgba(${rgb},.55)`); g.addColorStop(1, `rgba(${rgb},0)`);
  c.fillStyle = g; c.fillRect(0, 0, size, size);
  return cv;
}
const SP = { white: sprite("235,248,255"), accent: sprite(ACCENT), orange: sprite("255,170,120"), dust: sprite("205,228,242") };
```

Relative GSAP positions (`'<'`, `'+=1'`) have no fixed time; the effects that add offsets need `at()` first. Coordinates are stage px.

### Entrances, exits, flash

```js
// fade + move in from `from` to neutral (expo.out 0.8 s); out: to hidden, faster (power2.in 0.45 s). Animate a child of a .clip, never the clip
const inn = (el, pos, from = { y: 40 }, dur = 0.8, ez = "expo.out") =>
  tl.fromTo(el, { opacity: 0, ...from }, { opacity: 1, ...Object.fromEntries(Object.keys(from).map((k) => [k, /scale/.test(k) ? 1 : 0])), duration: dur, ease: ez }, pos);
const out = (el, pos, to = { y: -30 }, dur = 0.45, ez = "power2.in") =>
  tl.fromTo(el, { opacity: 1 }, { opacity: 0, ...to, duration: dur, ease: ez, immediateRender: false }, pos);
// full-frame flash: rises in 0.05 s, fades over `dur`. Keep peaks at or under 0.35 and use it on 1 to 3 beats per minute
function flash(pos, { peak = 0.3, dur = 0.45, color = "#ffffff" } = {}) {
  pos = at(pos);
  const el = mk("div", "fx-flash", FLASH); el.style.background = color;
  tl.fromTo(el, { opacity: 0 }, { opacity: peak, duration: 0.05, ease: "none" }, pos);
  tl.fromTo(el, { opacity: peak }, { opacity: 0, duration: dur, ease: "power2.out", immediateRender: false }, pos + 0.05);
  return el;
}
```

### Shake, handheld, punch, push-in

Shakes and handheld drift are closed-form offsets added on the CSS `translate` property, separate from GSAP's `transform`, so they compose with any x/y tween of the same element and look the same however the playhead got there. Punch zoom writes the CSS `scale` property on the scene's world wrapper. In HyperFrames a scene can't reach elements outside its file, so punch and handheld act on a wrapper inside each scene, never on the timed clip.

```js
const OFFS = new Map();
function addOffset(el, fn) { el = $(el); if (!OFFS.has(el)) OFFS.set(el, { fns: [], last: null }); OFFS.get(el).fns.push(fn); }
onFrame((t) => {
  for (const [el, rec] of OFFS) {
    let x = 0, y = 0;
    for (const fn of rec.fns) { const v = fn(t); if (v) { x += v[0]; y += v[1]; } }
    const s = Math.abs(x) < 0.01 && Math.abs(y) < 0.01 ? "" : `${x.toFixed(2)}px ${y.toFixed(2)}px`;
    if (s !== rec.last) { el.style.translate = s; rec.last = s; }
  }
});
let shakeSeed = 0;
// decaying wiggle: amp 10 px, dur 0.55 s, 7 wiggles, y at 0.6 of x and 1.13x the frequency, envelope (1-p)^2
function shake(target, pos, { amp = 10, dur = 0.55, wiggles = 7, ratio = 0.6 } = {}) {
  const t0 = at(pos), k = ++shakeSeed, ph1 = rand(911 + k)() * TAU, ph2 = rand(1733 + k)() * TAU;
  document.querySelectorAll(target).forEach((el) => addOffset(el, (t) => {
    const p = (t - t0) / dur;
    if (p <= 0 || p >= 1) return null;
    const env = (1 - p) * (1 - p);
    return [amp * env * Math.sin(TAU * wiggles * p + ph1), amp * ratio * env * Math.sin(TAU * wiggles * 1.13 * p + ph2)];
  }));
}
// gentle handheld drift on the world wrapper (adds to shakes)
const handheld = ({ amp = 4, el = WORLD, i = 0 } = {}) => addOffset(el, (t) => [amp * Math.sin(t * 0.5 + i), amp * 0.75 * Math.sin(t * 0.7 + i * 2)]);
// zoom kick: up to 1 + amt in 0.07 s power2.out, back in 0.5 s power3.out
const PUNCH = { v: 0 };
let punchOn = false;
function punch(pos, amt = 0.035) {
  pos = at(pos);
  if (!punchOn) { punchOn = true; let last = ""; onFrame(() => { const s = (1 + PUNCH.v).toFixed(4); if (s !== last) { WORLD.style.scale = s; last = s; } }); }
  tl.fromTo(PUNCH, { v: 0 }, { v: amt, duration: 0.07, ease: "power2.out", immediateRender: false }, pos);
  tl.fromTo(PUNCH, { v: amt }, { v: 0, duration: 0.5, ease: "power3.out", immediateRender: false }, pos + 0.07);
}
// slow push-in that keeps a hold alive (linear to 1.035); the source called it drift, renamed so it doesn't shadow the physics drift()
const pushIn = (sel, from, to, s = 1.035) => tl.fromTo(sel, { scale: 1 }, { scale: s, duration: Math.max(0.01, at(to) - at(from)), ease: "none", immediateRender: false }, at(from));
```

HyperFrames' motion guide warns that a slow creeping scale on a title, or a slow push late in a scene, looks generated. Use `pushIn` on a world or a photo, early in a hold. Don't use `x: '+=10'` relative tweens on moving elements: they read their base when first rendered, and after a seek that base is another moment of the moving camera.

### Counters, kick, wipe

```js
// text written every frame from obj[key], only when the string changes
function counter(el, obj, key, format = (v) => Math.round(v).toLocaleString("en-US")) {
  el = $(el); let last = null;
  onFrame(() => { const s = format(obj[key]); if (s !== last) { el.textContent = s; last = s; } });
}
// mono kicker decodes in: the scrambled tail grows to 1.6x the progress, letters resolve left to right after 15%.
// Scramble letters come from a hash of (char index, frame), a pure function of t. GSAP's ScrambleText uses Math.random: avoid it on tl.
function kick(sel, pos, { dur = 0.75, chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", fps = 20 } = {}) {
  document.querySelectorAll(sel).forEach((n, idx) => {
    const txt = n.textContent, len = txt.length, st = { p: 0 };
    tl.fromTo(n, { opacity: 0 }, { opacity: 1, duration: 0.12 }, pos);
    tl.fromTo(st, { p: 0 }, { p: 1, duration: dur, ease: "none", immediateRender: false }, pos);
    let last = null;
    onFrame((t) => {
      let s;
      if (st.p >= 1) s = txt; else if (st.p <= 0) s = "";
      else {
        const shown = Math.min(len, Math.ceil(st.p * 1.6 * len)), fixed = Math.floor((Math.max(0, st.p - 0.15) / 0.85) * len), frame = Math.floor(t * fps);
        s = "";
        for (let i = 0; i < shown; i++) {
          const ch = txt[i];
          if (i < fixed || ch === " " || ch === "·") { s += ch; continue; }
          let h = Math.imul(i + 1, 0x9e3779b1) ^ Math.imul(frame + 7 * idx + 1, 0x85ebca6b);
          h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d); h ^= h >>> 13;
          s += chars[(h >>> 0) % chars.length];
        }
      }
      if (s !== last) { n.textContent = s; last = s; }
    });
  });
}
// label writes on left to right (clip-path inset, 0.65 s power3.inOut)
const wipe = (sel, pos, { dur = 0.65 } = {}) => tl.fromTo(sel, { opacity: 0, clipPath: "inset(-30% 110% -30% -10%)" },
  { opacity: 1, clipPath: "inset(-30% -10% -30% -10%)", duration: dur, ease: "power3.inOut" }, pos);
```

### Odometer, rollTo, glintOver

The odometer builds one rolling column per digit of `sample` (for example `'10,935'`). A column carries to the next digit only while every lower digit passes 9, eased with smoothstep, so a number at rest never shows a half-rolled digit. Unused leading digits hide with width and opacity, never `display`.

```js
function odometer(el, sample, { decimals = 0, mono = false } = {}) {
  const host = $(el); host.textContent = ""; host.classList.add("fx-odo"); if (mono) host.classList.add("fx-odo-mono");
  const cols = [], seps = []; let j = sample.replace(/\D/g, "").length - 1;
  for (const ch of sample) {
    if (/\d/.test(ch)) {
      const wrap = mk("span", "fx-od", host), strip = mk("span", "fx-ods", wrap);
      strip.innerHTML = "01234567890".split("").map((d) => `<i>${d}</i>`).join("");
      cols.push({ wrap, strip, j: j--, last: "", shown: null });
    } else { const s = mk("span", "fx-odsep", host); s.textContent = ch; seps.push({ s, left: cols[cols.length - 1], shown: null }); }
  }
  const show = (n, on) => { n.style.width = on ? "" : "0px"; n.style.opacity = on ? "" : "0"; };
  return (v) => {
    const q = Math.round(Math.max(0, v) * Math.pow(10, decimals) * 1e4) / 1e4;
    const nd = Math.max(1 + decimals, Math.floor(Math.log10(Math.max(1, q))) + 1);
    for (const c of cols) {
      const P = Math.pow(10, c.j);
      let p;
      if (c.j === 0) p = q % 10;
      else { const rem = q % P, k = rem > P - 1 ? Math.min(1, rem - (P - 1)) : 0; p = (Math.floor(q / P) % 10) + k * k * (3 - 2 * k); }
      const tr = `translateY(${(-p).toFixed(4)}em)`;
      if (tr !== c.last) { c.strip.style.transform = tr; c.last = tr; }
      const on = c.j < nd;
      if (on !== c.shown) { show(c.wrap, on); c.shown = on; }
    }
    for (const s of seps) { const on = !s.left || s.left.shown; if (on !== s.shown) { show(s.s, on); s.shown = on; } }
  };
}
// odometer + tween: rolls from `from` to `to` (1.2 s power3.out)
function rollTo(el, pos, { from = 0, to, dur = 1.2, ez = "power3.out", sample, decimals = 0, mono = false } = {}) {
  const set = odometer(el, sample || to.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals }), { decimals, mono });
  const v = { v: from };
  tl.fromTo(v, { v: from }, { v: to, duration: dur, ease: ez, immediateRender: false }, pos);
  onFrame(() => set(v.v));
  return v;
}
// light sweep across settled text: an overlay copy of the FINAL text, visible only inside a moving band (1.0 s power2.inOut)
function glintOver(el, pos, { text, html, dur = 1.0 } = {}) {
  const host = $(el); pos = at(pos);
  if (getComputedStyle(host).position === "static") host.style.position = "relative";
  const g = mk("span", "fx-glo", host); g.setAttribute("aria-hidden", "true"); g.setAttribute("data-layout-ignore", "");
  if (html != null) g.innerHTML = html; else g.textContent = text ?? host.textContent;
  tl.fromTo(g, { opacity: 0 }, { opacity: 1, duration: 0.05 }, pos);
  tl.fromTo(g, { "--gx": "100%" }, { "--gx": "-30%", duration: dur, ease: "power2.inOut", immediateRender: false }, pos);
  tl.fromTo(g, { opacity: 1 }, { opacity: 0, duration: 0.05, immediateRender: false }, pos + dur);
  return g;
}
```

A count-up runs 1.2 to 1.6 s, then holds, landing on a downbeat or a hard stop. Use Pretendard with `font-variant-numeric: tabular-nums` for numbers, or `mono: true`.

`npx hyperframes check` reads the hidden digits of each strip as text: it reports `container_overflow`, `canvas_overflow` and a `line_unread` warning per rolling digit. Put `data-layout-allow-overflow` on the number's wrapper; the `line_unread` warnings on single digits are expected.

### Rings, ping, pingWipe

```js
// expanding circle: size 6 (x 200 px), 1.1 s expo.out, border 3 px, starts at opacity 0.95. flat: a surface ripple (y squashed to 0.28)
function ring(x, y, pos, { size = 6, dur = 1.1, color, width = 3, ez = "expo.out", peak = 0.95, flat = false } = {}) {
  const r = mk("div", "fx-ring", RINGS), sy = flat ? 0.28 : 1;
  r.style.borderWidth = width + "px"; if (color) r.style.borderColor = color;
  gsap.set(r, { x, y });
  tl.fromTo(r, { scaleX: 0.05, scaleY: 0.05 * sy, opacity: peak }, { scaleX: size, scaleY: size * sy, opacity: 0, duration: dur, ease: ez, immediateRender: false }, pos);
  return r;
}
const ping = (x, y, pos, o = {}) => { pos = at(pos); for (let i = 0; i < (o.n || 2); i++) ring(x, y, pos + i * (o.gap || 0.2), o); };
// sonar reveal of the scene's world through an expanding circle, with two rings, a spark ring and warp lines
function pingWipe(x, y, pos, { dur = 0.95, color, sparks = true, rgb } = {}) {
  const R = Math.hypot(Math.max(x, W - x), Math.max(y, H - y)) + 40;
  pos = at(pos);
  tl.fromTo(WORLD, { clipPath: `circle(0px at ${x}px ${y}px)` }, { clipPath: `circle(${R.toFixed(0)}px at ${x}px ${y}px)`, duration: dur, ease: "power2.inOut" }, pos);
  tl.set(WORLD, { clipPath: "none" }, pos + dur + 0.01);
  ring(x, y, pos, { size: R / 100, dur, ez: "power2.inOut", width: 5, color, peak: 1 });
  ring(x, y, pos + 0.12, { size: R / 100, dur, ez: "power2.inOut", width: 2, color, peak: 0.6 });
  if (sparks) {
    const c = rgb || ACCENT;
    burst(x, y, pos + 0.05, { n: 80, speed: R * 1.15, drag: 1.4, life: 0.85, size: 2.6, color: c });
    burst(x, y, pos + 0.02, { kind: "warp", n: 36, speed: R * 0.8, drag: 1.2, life: 0.6, size: 2, color: c });
  }
}
```

`pingWipe` in HyperFrames: start the incoming scene's host at the wipe time on a higher `z-index` while the outgoing host still runs, and call `pingWipe` at 0 inside the incoming scene. HyperFrames' measured "iris from the click" opens in 0.15 s; the source's sonar wipe takes 0.95 s. Pick by what causes it: a click is fast, a sonar ping is slow.

### Particle bursts

Closed form: `pos = origin + v*(1 - exp(-drag*a))/drag + 0.5*g*a*a` with `a = t - t0 - delay`. Nothing accumulates between frames, so any seek is exact. Defaults: `n` 20, `speed` 260 px/s (each particle 0.35 to 1.0 of it), `dir` -π/2 (up), `spread` 2π, `life` 1.0 s (each 0.55 to 1.0 of it), `size` 3 (each 0.5 to 1.5 of it), `drag` 2.2, `g` 0, `area`/`areaY` 0 (spawn box), `delay` 0 (random start spread), `seed` (a per-call counter otherwise).

| kind | Look |
|---|---|
| `spark` (default) | additive streak along the velocity plus a shrinking square |
| `ember` | a spark that flickers (0.6 + 0.4 sin(22a)) |
| `bubble` | a ring with a highlight that wobbles sideways and grows 25% |
| `dust` | soft sprite clouds that grow 3.5x and fade, peak alpha 0.42 |
| `debris` | spinning rectangular chips (7 rad/s) that fade late |
| `converge` | particles start spread over `area` and gather into x, y with smoothstep |
| `warp` | radial speed lines from the centre, length 50 + 0.28 r |

```js
const BURSTS = [];
let bseed = 7919;
function burst(x, y, t0, b = {}) {
  t0 = at(t0);
  const n = b.n || 20, life = b.life || 1.0, r = rand(b.seed || (bseed += 7));
  const dir = b.dir ?? -Math.PI / 2, spread = b.spread ?? TAU, speed = b.speed ?? 260, area = b.area || 0, areaY = b.areaY ?? area, ps = [];
  for (let i = 0; i < n; i++) {
    const a = dir + (r() - 0.5) * spread, sp = speed * (0.35 + r() * 0.65);
    ps.push({ vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: life * (0.55 + r() * 0.45), sz: (b.size || 3) * (0.5 + r()), ph: r() * TAU,
      dx: (r() - 0.5) * area, dy: (r() - 0.5) * areaY, d: (b.delay || 0) * r() });
  }
  const rec = { x, y, t0, kind: b.kind || "spark", ps, g: b.g || 0, drag: b.drag ?? 2.2, color: b.color || ACCENT, end: t0 + life + (b.delay || 0) + 0.05 };
  BURSTS.push(rec);
  return rec;
}
function drawBurst(b, t) {
  for (const p of b.ps) {
    const a = t - b.t0 - p.d;
    if (a < 0 || a > p.life) continue;
    const u = a / p.life, k = b.drag, fk = k ? (1 - Math.exp(-k * a)) / k : a;
    let x = b.x + p.dx + p.vx * fk, y = b.y + p.dy + p.vy * fk + 0.5 * b.g * a * a;
    if (b.kind === "spark" || b.kind === "ember") {
      fctx.globalCompositeOperation = "lighter";
      const al = Math.pow(1 - u, 1.4) * (b.kind === "ember" ? 0.6 + 0.4 * Math.sin(a * 22 + p.ph) : 1);
      fctx.strokeStyle = fctx.fillStyle = `rgba(${b.color},${al.toFixed(3)})`;
      const e = Math.exp(-k * a), ivx = p.vx * e, ivy = p.vy * e + b.g * a;      // instantaneous velocity for the streak
      fctx.lineWidth = Math.max(1, p.sz * 0.7);
      fctx.beginPath(); fctx.moveTo(x, y); fctx.lineTo(x - ivx * 0.035, y - ivy * 0.035); fctx.stroke();
      const rr = p.sz * (1 - u * 0.6); fctx.fillRect(x - rr, y - rr, rr * 2, rr * 2);
    } else if (b.kind === "bubble") {
      fctx.globalCompositeOperation = "source-over";
      x += 5 * Math.sin(a * 7 + p.ph);
      const al = Math.min(1, u * 6) * Math.pow(1 - u, 0.7) * 0.9, rr = p.sz * (1 + 0.25 * u);
      fctx.strokeStyle = `rgba(225,248,255,${al.toFixed(3)})`; fctx.lineWidth = 1.6;
      fctx.beginPath(); fctx.arc(x, y, rr, 0, TAU); fctx.stroke();
      fctx.fillStyle = `rgba(255,255,255,${(al * 0.8).toFixed(3)})`;
      fctx.beginPath(); fctx.arc(x - rr * 0.35, y - rr * 0.35, rr * 0.28, 0, TAU); fctx.fill();
    } else if (b.kind === "dust") {
      fctx.globalCompositeOperation = "source-over";
      const rr = p.sz * (1 + 2.5 * u);
      fctx.globalAlpha = 0.42 * (1 - u) * Math.min(1, u * 5); fctx.drawImage(SP.dust, x - rr, y - rr, rr * 2, rr * 2); fctx.globalAlpha = 1;
    } else if (b.kind === "debris") {
      fctx.globalCompositeOperation = "source-over";
      fctx.fillStyle = `rgba(${b.color},${(1 - Math.pow(u, 3)).toFixed(3)})`;
      fctx.save(); fctx.translate(x, y); fctx.rotate(p.ph + a * 7); fctx.fillRect(-p.sz, -p.sz * 0.6, p.sz * 2, p.sz * 1.2); fctx.restore();
    } else if (b.kind === "warp") {
      fctx.globalCompositeOperation = "lighter";
      const ang = Math.atan2(p.vy, p.vx), rr = 40 + Math.hypot(p.vx, p.vy) * fk, L = 50 + rr * 0.28;
      fctx.strokeStyle = `rgba(${b.color},${(Math.pow(1 - u, 1.2) * Math.min(1, u * 8)).toFixed(3)})`; fctx.lineWidth = p.sz;
      const cx = Math.cos(ang), cy = Math.sin(ang);
      fctx.beginPath(); fctx.moveTo(b.x + cx * (rr - L), b.y + cy * (rr - L)); fctx.lineTo(b.x + cx * rr, b.y + cy * rr); fctx.stroke();
    } else if (b.kind === "converge") {
      fctx.globalCompositeOperation = "lighter";
      const e = u * u * (3 - 2 * u);
      x = b.x + p.dx * (1 - e); y = b.y + p.dy * (1 - e);
      fctx.strokeStyle = fctx.fillStyle = `rgba(${b.color},${(Math.min(1, u * 4) * (1 - Math.pow(u, 6))).toFixed(3)})`;
      fctx.lineWidth = Math.max(1, p.sz * 0.6);
      fctx.beginPath(); fctx.moveTo(x, y); fctx.lineTo(x + p.dx * 0.06 * (1 - u), y + p.dy * 0.06 * (1 - u)); fctx.stroke();
      fctx.fillRect(x - p.sz / 2, y - p.sz / 2, p.sz, p.sz);
    }
  }
}
```

`converge` needs `area` so the particles start spread out.

### Lens flares

Only for light sources a camera lens would see (the sun in the sky, a lamp facing camera). A flare is a core glow (180 px), a horizontal streak (`len` × 14 px), a vertical streak (16 × 320 px), and five ghosts along the line from the source through the frame centre at 0.45, 0.8, 1.25, 1.6 and 1.9 of that vector. Tie the flare to the source's own formula (`x`, `y` as functions of `t`), or the halo drifts off the sun during a camera move.

```js
const FLARES = [];
function flareSource({ x, y, len = 1000, tint = "accent" } = {}) { const fl = { k: 0, x, y, len, tint }; FLARES.push(fl); return fl; }   // tween fl.k 0..1 on tl
function flare(x, y, pos, { peak = 0.9, hold = 0.4, dur = 0.8, len = 1000 } = {}) {   // rise 0.15 s, hold, fade
  pos = at(pos);
  const fl = flareSource({ x, y, len });
  tl.fromTo(fl, { k: 0 }, { k: peak, duration: 0.15, ease: "power2.out", immediateRender: false }, pos);
  tl.fromTo(fl, { k: peak }, { k: 0, duration: dur, ease: "power2.in", immediateRender: false }, pos + 0.15 + hold);
  return fl;
}
function drawFlare(x, y, a, len, tint) {
  const main = SP.white, ghost = SP[tint] || SP.accent;
  if (a < 0.01) return;
  fctx.globalCompositeOperation = "lighter";
  fctx.globalAlpha = Math.min(1, 0.6 * a); fctx.drawImage(main, x - 90, y - 90, 180, 180);
  fctx.globalAlpha = Math.min(1, 0.5 * a); fctx.drawImage(main, x - len / 2, y - 7, len, 14);
  fctx.globalAlpha = Math.min(1, 0.25 * a); fctx.drawImage(main, x - 8, y - 160, 16, 320);
  const vx = W / 2 - x, vy = H / 2 - y;
  [[0.45, 22, ghost], [0.8, 12, main], [1.25, 46, ghost], [1.6, 18, SP.orange], [1.9, 30, main]].forEach(([k, r, g]) => {
    fctx.globalAlpha = Math.min(1, 0.13 * a); fctx.drawImage(g, x + vx * k - r, y + vy * k - r, r * 2, r * 2);
  });
  fctx.globalAlpha = 1; fctx.globalCompositeOperation = "source-over";
}
// the canvas renderer: clears only when something was drawn
let dirty = false;
onFrame((t) => {
  const active = BURSTS.filter((b) => t >= b.t0 && t <= b.end), lit = FLARES.filter((fl) => fl.k > 0.01);
  if (!active.length && !lit.length) { if (dirty) { fctx.clearRect(0, 0, W, H); dirty = false; } return; }
  dirty = true; fctx.clearRect(0, 0, W, H);
  for (const b of active) drawBurst(b, t);
  fctx.globalCompositeOperation = "source-over"; fctx.globalAlpha = 1;
  for (const fl of lit) drawFlare(typeof fl.x === "function" ? fl.x(t) : fl.x, typeof fl.y === "function" ? fl.y(t) : fl.y, fl.k, fl.len, fl.tint);
});
```

```js
const sun = flareSource({ x: (t) => 1180 - 20 * t, y: 300 });        // follows the sun disc's own formula
tl.fromTo(sun, { k: 0.85 }, { k: 0, duration: 1.2, immediateRender: false }, 4.2);
```

Underwater, use a soft glow sprite (`SP.accent` drawn at low alpha) instead of a flare.

### SFX words and light leaks

```js
// outlined comic word: pops to 1.18 in 0.12 s, settles with back.out(3) in 0.3 s, leaves up 50 px in 0.35 s after `dur`. rot -8 deg
function sfx(text, x, y, pos, { rot = -8, color, size = 0, dur = 0.9 } = {}) {
  pos = at(pos);
  const w = mk("div", "fx-sfx", OVER); w.textContent = text;
  if (color) w.style.color = color; if (size) w.style.fontSize = size + "px";
  tl.fromTo(w, { x, y, xPercent: -50, yPercent: -50, rotation: rot, opacity: 0, scale: 0.3 }, { opacity: 1, scale: 1.18, duration: 0.12, ease: "power2.out" }, pos);
  tl.fromTo(w, { scale: 1.18 }, { scale: 1, duration: 0.3, ease: "back.out(3)", immediateRender: false }, pos + 0.12);
  tl.fromTo(w, { opacity: 1, y }, { opacity: 0, y: y - 50, duration: 0.35, ease: "power2.in", immediateRender: false }, pos + dur);
  return w;
}
// soft light leak sweeping across the frame: x from -900 to 900 over 1.1 s, opacity up to 0.6 in 40% of it, down in the rest
function leak(pos, { warm = false, from = -900, to = 900, y = 0, dur = 1.1, peak = 0.6 } = {}) {
  pos = at(pos);
  const l = mk("div", "fx-leak" + (warm ? " warm" : ""), OVER);
  tl.fromTo(l, { x: from, y }, { x: to, duration: dur, ease: "power1.inOut" }, pos);
  tl.fromTo(l, { opacity: 0 }, { opacity: peak, duration: dur * 0.4, ease: "power2.out" }, pos);
  tl.fromTo(l, { opacity: peak }, { opacity: 0, duration: dur * 0.6, ease: "power2.in", immediateRender: false }, pos + dur * 0.4);
  return l;
}
```

The SFX word draws in `var(--display)`; define it with a display font whose `@font-face` is in the scene, or the stage font draws it.

### A worked beat

```js
const hit = word("w58");                                // "1만m"
burst(1250, 800, hit, { n: 50, speed: 620 });            // impact kit, on a moment that truly peaks
flash(hit, { peak: 0.15 }); punch(hit, 0.04); shake("#s04-chart", hit, { amp: 8 });
rollTo("#s04-num .v", hit - 0.6, { to: 10935, dur: 1.3 });
glintOver("#s04-num", hit + 0.6, { html: '10,935<span class="u">m</span>' });
```

## 13. Fonts for Hangul and display

HyperFrames bundles only Latin families. Every Korean font needs `@font-face` in the scene file that uses it, pointing at a file in `assets/fonts/`; a `local()`-only face fails in a cloud render.

```css
@font-face { font-family: "Pretendard"; src: url("assets/fonts/PretendardVariable.woff2") format("woff2"); font-weight: 45 920; font-display: block; }
```

The source allowed only SIL OFL 1.1 fonts, unmodified (no subsetting, renaming or conversion), each family's `OFL.txt` travelling with it. Outlines and raster type of an OFL font are design use. Keep the same rule here. Copying the project keeps `assets/fonts/`, so a render on another machine draws the same glyphs.

### How to choose

- One workhorse plus at most one or two character fonts per piece. Pretendard stays the default for body, numbers and UI; a character font carries the titles and the hero lines.
- Pick by what the piece says: calm and editorial, a serif; urgent, a heavy sans; playful, rounded; personal, handwriting; tech, mono or geometric.
- Look before you commit. Install two or three candidates, set them on the actual hero lines, and look at them in a snapshot. Many display fonts have quirks (missing syllables, odd numerals) that only show on the real words.
- Hangul coverage: many Korean display and handwriting fonts carry only the 2,350 common syllables (KS X 1001). A rare syllable then falls back to another font mid-word. Rephrase the line or choose another font if a fallback shows.
- Latin-only fonts draw Hangul with the fallback. Use them for English words, numbers and labels, not for Korean lines.
- Weights above 800 looked crude on screen at video sizes and were rejected by the source's viewer; keep display weights at or under 800.

The source's core catalogue, with Hangul syllables covered:

| Font | Role (CSS token in the source) | Hangul syllables |
|---|---|---|
| Pretendard | sans workhorse (`--font`) | 11,172 |
| D2Coding | monospace (`--mono`) | 11,172 |
| Noto Sans KR | captions (`--caption-font`) | 11,172 |
| Gowun Batang | serif (`--serif`) | 11,172 |
| Black Han Sans | display (`--display`) | 2,581 |
| Jua | display (`--display`) | 2,367 |
| Nanum Pen Script | handwriting (`--hand`) | 11,172 |

### Korean families (all in google/fonts `ofl/`)

Notes describe use, not quality. Check the look on your own words.

| Tone | Families |
|---|---|
| clean sans (body, UI, data) | Noto Sans KR (variable 100 to 900), Gothic A1 (9 weights), IBM Plex Sans KR (corporate, technical), Nanum Gothic, Asta Sans (variable 300 to 800), Gowun Dodum (soft), Sunflower, Stylish |
| serif, 명조 (editorial, story, history, quotes) | Noto Serif KR (variable 200 to 900), Hahmlet (variable 100 to 900), Nanum Myeongjo, Gowun Batang, Song Myung (traditional, brush-like), Diphylleia, Grandiflora One |
| heavy display (headlines, promos, warnings) | Black Han Sans, Do Hyeon (bold, signage-like), Gasoek One, Bagel Fat One (fat, bubbly) |
| friendly, rounded (education, kids, casual) | Jua, Dongle, Cute Font, Poor Story |
| retro, decorative (titles with character) | Black And White Picture, Yeon Sung, Gugi, Kirang Haerang, Moirai One, Single Day, Orbit |
| handwriting, brush (notes, asides, emotion) | East Sea Dokdo (the source user's choice for every handwritten touch: memos, pen notes, chapter numbers, used as `--hand`), Nanum Pen Script, Nanum Brush Script, Dokdo (rough brush), Gaegu, Gamja Flower, Hi Melody |
| code, mono | D2Coding, Nanum Gothic Coding: code only. Never for Hangul display text (it spaces it out), and not for prices (its slashed zero reads like code). Numbers use Pretendard with `font-variant-numeric: tabular-nums` |

Korean static fonts are large (Gothic A1 400 plus 800 is about 4.4 MB). Ship only the weights you use. Handwriting fonts only for handwritten things; mono only for code.

East Sea Dokdo has only about 1,300 glyphs: common Hangul and Latin, few symbols. Keep `'East Sea Dokdo', 'Pretendard', cursive` as the stack, check handwritten lines for fallbacks, and draw symbols (✦, ✓, arrows) as SVG.

### Latin display (google/fonts `ofl/`)

| Feel | Families |
|---|---|
| condensed impact, posters, sports | Bebas Neue, Anton, Oswald (variable), Big Shoulders (variable) |
| wide, geometric headline | Unbounded (variable), Syne (variable), Righteous, Bungee |
| elegant serif display | Playfair Display (variable), DM Serif Display, Instrument Serif, Fraunces |
| neon, lines, retro | Monoton (multi-line neon), Shrikhand, Major Mono Display |
| glitch, digital | Rubik Glitch, Bitcount, Sixtyfour, Workbench |
| neutral modern sans | Inter (variable), Space Grotesk (variable), Montserrat (variable), Rubik (variable), Archivo |

### Variable fonts with expressive axes

A variable font's axes can be animated per letter, as a pure function of time: type that changes its own shape, not just its position. The `vary` channel writes them (`font-variation-settings`); a variable file declares its weight range in `@font-face` and needs no CSS for other axes.

```js
const g = split("#s03-title");
breathe(g, a, b, { axis: "wdth", min: 50, max: 150, rest: 100 });       // letters stretch and squeeze in a wave
fx(g, { from: a, to: b }, (u, s, c) => {                                 // or any axis, any shape
  c.vary = Object.assign(c.vary || {}, { XROT: 40 * Math.sin(s.t * 2 + u.i * 0.6) });
});
```

| Family | Axes (range) | What it can say |
|---|---|---|
| Anybody | wdth 50 to 150, wght 100 to 900 | stretch, squeeze, pressure, breath |
| Roboto Flex | wdth 25 to 151, wght 100 to 1000, slnt, opsz, GRAD, XTRA and more | precise width, weight and slant on a neutral sans |
| Bricolage Grotesque | opsz, wdth 75 to 100, wght 200 to 800 | lively editorial sans |
| Archivo | wdth 62 to 125, wght 100 to 900 | condensed to wide data headlines |
| Big Shoulders | opsz, wght 100 to 900 | industrial condensed, signage |
| Recursive | CASL 0 to 1, CRSV 0 to 1, MONO 0 to 1, slnt, wght 300 to 1000 | code that relaxes into casual handwriting |
| Fraunces | SOFT 0 to 100, WONK 0 to 1, opsz, wght | a serif that softens, wobbles, gets heavier |
| Tilt Warp, Tilt Neon | XROT -45 to 45, YROT -45 to 45 | letters tilting in 3D on their own, signage |
| Kablammo | MORF 0 to 60 | cartoon letters that wobble and morph |
| Honk | MORF 0 to 45, SHLN 0 to 100 | inflated 3D colour letters, shine |
| Nabla | EDPT 0 to 200, EHLT 0 to 24 | isometric 3D colour letters whose depth can grow |
| Climate Crisis | YEAR 1979 to 2050 | letters that melt away with a year: data as type |
| Handjet | ELGR, ELSH, wght | letters built from elements (dots, shapes) |
| Bitcount | ELSH, ELXP, CRSV, slnt, wght | pixel or LED type |
| Sixtyfour, Workbench | BLED 0 to 100, SCAN -53 to 100 | CRT scanlines and bleed |

These are Latin-only. Use them on English or number lines. Honk and Nabla are colour (COLRv1) fonts: they work as DOM text, but outlines don't carry their colour layers.

### Checking coverage

The source's `check_fonts.mjs` asked Chromium which font drew every glyph. Here, look at a snapshot of every line, and probe canvas text before `raster()`, because a canvas falls back to a system font silently. A character the family lacks measures the same as the bare fallback in two different fallbacks:

```js
// shortcut: width heuristic; a glyph whose width matches both fallbacks by chance is missed. Confirm in a snapshot.
function missingGlyphs(text, family, weight = 800) {
  const c = document.createElement("canvas").getContext("2d");
  const wd = (font, ch) => { c.font = font; return c.measureText(ch).width; };
  return [...new Set([...text])].filter((ch) => ch.trim() &&
    wd(`${weight} 100px ${family}, monospace`, ch) === wd(`${weight} 100px monospace`, ch) &&
    wd(`${weight} 100px ${family}, serif`, ch) === wd(`${weight} 100px serif`, ch));
}
// after `await document.fonts.load(...)`: if (missingGlyphs(line, '"Pretendard"').length) throw new Error(...)
```

A font stack that starts with a generic family (`48px sans-serif, 'Pretendard'`) is drawn by a system font. Put the family first.

## 14. Craft rules

- Reading comes first. The line must sit still and readable while it is spoken: hold at least 0.6 to 1 s before breaking it, or let it form first. Effects go around the reading moment, not in place of it. HyperFrames' hold guide (about 0.5 s plus 0.3 s a word) gives the length for longer lines.
- One primary type effect per beat, chosen because it says what the line says (section 6). Keep breaks, shatters and dissolves for the moments that truly peak in the story. If everything breaks, nothing does.
- Land effects on the stressed syllable (the word's start from the transcript). A break that lands after the word is wasted.
- Material consistency. In a deep-sea piece, type sinks, floats, ripples, is crushed by pressure and lights up like bioluminescence. A neon sign or a glitch needs a reason.
- Leftovers. Shards and dust leave the frame or fade; don't leave a dirty frame for the next line.
- Body text stays real text. Use outlines and raster for display lines only.
- One transition family per piece for the signature section change (`ping`, `pingWipe`).
- A landed title is dead still in HyperFrames' motion guide. After an effect resolves, move the motion to the next element, the camera or the world behind.

## 15. Determinism, cost, verification

- Effects run from `renderAt(tl.time())` as closed forms of `t`. Randomness is `u.r(salt)`, `hash()` or `mulberry32(seed)`, never `Math.random`. Nothing carries between frames. Writers compare against what they last wrote, and they own their elements.
- Transient DOM effects are `fromTo` pairs; later tweens on the same target take `immediateRender: false`. Both restore their start state when the playhead moves back before them.
- No `display` toggling: the odometer hides unused digits with width and opacity.
- Seek order: snapshot the same instant reached two ways and compare the images, for example `npx hyperframes snapshot --at 3.2` and `--at 5,1,3.2`. Any difference is accumulated state.
- One-frame pops (the swap from the original to copies, a unit reset at a window edge) show only frame by frame: `npx hyperframes snapshot --range a,b --frames N` across every break, swap and landing.
- Motion paths: `npx hyperframes keyframes --shot motion.png --selector '#id'` (`--ghost` for a canvas).
- Cost: painting many large copies or blurred units costs GPU time. Keep shards at or under about 40, tile sizes at 4 or more for whole lines, and watch the render time of the heaviest beat.
- Layout checks: `data-layout-ignore` on decorative copies, ghosts, glints and fx layers; `data-layout-allow-overlap` on the block whose units cross each other; `data-layout-allow-overflow` on the smallest wrapper that pieces fly out of. Then `npx hyperframes check --json`.

## 16. Pitfalls that were actually hit

| Symptom | Cause | Fix |
|---|---|---|
| extrusion layers had the face's colour (blob letters) | the writer reset `color` to `''` after the first frame, wiping the tint | writers return to the inline rest state the representation set (`u.base.color`) |
| a shattered number showed "00,000m" | copies cloned the odometer's columns at build time | `shatter(el, at, { html: '10,935m' })` |
| Pretendard outlines drew inner lines, fading pieces showed darker patches, bevels had seams | the variable font's overlapping contours (4 overlapping piece pairs in "심해 10,935m", 9 in "깊은 바다") | merge overlapping contours (union); keep strokes separate only on purpose |
| after scrubbing, a world or camera sat 3 to 5 px off | relative `x: '+=10'` shakes read their base when first rendered | shake is a closed-form offset on the CSS `translate` property |
| the screen jumped to another station during a shake | absolute shake values on an element whose `y` was also tweened | shake on a separate channel (`translate`), never on the tweened x/y |
| melt looked like nothing in a filmstrip | the ease puts most of the motion late in the window | shoot the whole window; `melt` uses `power1.in` and uneven drips |
| swirl threw letters off-screen | radius grew outward | `radius` is the end radius (0 = centre) |
| fused text looked broken for half a second (reverse shatter) | slow `power3.out` settle | reverse uses `expo.out` |
| a neon sign stopped humming after it lit, and showed a different brightness at the same t depending on the seek path | the hum read `t` outside its window, where the source rendered only at window edges | the hum reads `min(t, to)` and its window stays open to `to` |
| faint coloured rectangles behind each character or digit | `text-shadow` on text inside a clipping box (masked split, odometer columns) is cut per box | glow is `filter: drop-shadow()` on the wrapper, blur about 0.4 × the text-shadow blur |
| a number showed a half-rolled digit at rest (10,935 with a 0/1 between) | the carry started before the lower digits reached 9 | a column carries only while every lower digit passes 9 |
| a cross-shaped light where the sun "was" underwater | a lens flare drawn where no lens sees a light | flares only for visible light sources; underwater use a soft glow sprite |
| halo and flare drifted away from the sun during a camera move | each element computed its own position formula | attach the flare to the source's own formula (`x`/`y` functions) or put it in the same group |
| punch zoom fought a scene's own transform | both written to `transform` | `punch` and `handheld` use the separate CSS `scale` and `translate` properties |
| a flash on `'c03'` lit up and never faded; the fade landed at the very end of the video | `'c03' + 0.05` is the string `'c030.05'`, an unknown label GSAP places at the end of the timeline | resolve positions with `at()` before adding offsets, or use seconds |
| a kicker showed different letters at the same t after each seek | GSAP's ScrambleTextPlugin picks its random characters with `Math.random` | `kick()` scrambles from a hash of (char index, frame) |
