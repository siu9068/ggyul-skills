#!/usr/bin/env node
// Copied verbatim (below this note) from plugins/frontend/skills/screen-creator-bootstrap/
// assets/template-design-system/contrast.js on 2026-10-17, because the mobile plugin may be installed
// without the frontend one. Keep the two in sync. In a mobile repo it lives at
// docs/design-system/mobile/contrast.js.
//
// WCAG 2.x contrast ratio for a foreground/background pair.
//
//   node docs/design-system/contrast.js "#616e7c" "#ffffff"
//   → 5.21:1  AA body text: pass  ·  AA large/focus: pass
//
// Exists because a contrast ratio is arithmetic, and an estimated one reads exactly like a measured
// one. Every ratio recorded in tokens.md must come from here.

const hex = (s) => {
  const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(s.trim());
  if (!m) throw new Error(`not a hex colour: ${s}`);
  const h = m[1].length === 3 ? m[1].replace(/./g, (c) => c + c) : m[1];
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
};

// oklch(L C H [/ alpha]) with L as 0–1 or a percentage, clipped into sRGB. Lets a shadcn token be
// measured as written, so "adjust lightness, keep hue and chroma" needs no round trip through hex.
// A translucent foreground (shadcn's dark `--input: oklch(1 0 0 / 15%)`) is composited over the
// background first; measuring it as opaque would report a hairline border as 19.8:1.
const oklch = (s) => {
  const m = /^oklch\(\s*([\d.]+)(%?)\s+([\d.]+)\s+([\d.]+)(?:deg)?\s*(?:\/\s*([\d.]+)(%?)\s*)?\)$/i.exec(s.trim());
  if (!m) return null;
  const alpha = m[5] === undefined ? 1 : m[6] ? m[5] / 100 : +m[5];
  const L = m[2] ? m[1] / 100 : +m[1], C = +m[3], h = (m[4] * Math.PI) / 180;
  const a = C * Math.cos(h), b = C * Math.sin(h);
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const mm = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s3 = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  const lin = [
    4.0767416621 * l - 3.3077115913 * mm + 0.2309699292 * s3,
    -1.2684380046 * l + 2.6097574011 * mm - 0.3413193965 * s3,
    -0.0041960863 * l - 0.7034186147 * mm + 1.707614701 * s3,
  ];
  const enc = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
  return [...lin.map((c) => Math.round(Math.min(1, Math.max(0, enc(c))) * 255)), alpha];
};
const rgbaOf = (s) => oklch(s) ?? [...hex(s), 1];

const luminance = (rgb) =>
  rgb
    .map((c) => c / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((sum, c, i) => sum + c * [0.2126, 0.7152, 0.0722][i], 0);

// fg as it renders over an opaque bg: [fgRgb, bgRgb]. bg may be omitted only for an opaque fg.
const composite = (fg, bg) => {
  const f = rgbaOf(fg);
  if (f[3] === 1 && bg === undefined) return [f.slice(0, 3), null];
  if (bg === undefined) throw new Error(`translucent ${fg}: pass the opaque background it sits on`);
  const b = rgbaOf(bg);
  if (b[3] < 1) throw new Error(`translucent background ${bg}: measure against the opaque surface it sits on`);
  // rounded to 0-255 like --hex prints it, so an oklch pair and its --hex pair measure the same ratio
  return [f.slice(0, 3).map((c, i) => Math.round(c * f[3] + b[i] * (1 - f[3]))), b.slice(0, 3)];
};

const ratio = (fg, bg) => {
  const [over, b] = composite(fg, bg);
  const [hi, lo] = [luminance(over), luminance(b)].sort((a, b) => b - a);
  return (hi + 0.05) / (lo + 0.05);
};

// `--hex <color> [<opaque background>]`: the #rrggbb a doc can cite beside an oklch value, so the ratio
// it states is one check-contrast.sh can recompute.
const toHex = (c, bg) => "#" + composite(c, bg)[0].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");

function main([fg, bg]) {
  if (fg === "--hex") {
    try {
      console.log(toHex(bg, process.argv[4]));
    } catch (e) {
      console.error(`contrast.js: ${e.message}`);
      process.exit(2);
    }
    process.exit(0);
  }
  if (!fg || !bg) {
    console.error('usage: node contrast.js "#foreground|oklch(L C H)" "#background|oklch(L C H)"  |  --hex <color> [<background>]');
    process.exit(2);
  }
  let r;
  try {
    r = ratio(fg, bg);
  } catch (e) {
    console.error(`contrast.js: ${e.message}`);
    process.exit(2);
  }
  const verdict = (min) => (r >= min ? "pass" : "FAIL");
  console.log(
    `${r.toFixed(2)}:1  AA body text: ${verdict(4.5)}  ·  AA large/focus: ${verdict(3)}`
  );
  process.exit(r >= 3 ? 0 : 1);
}

// ponytail: one self-check instead of a test file — `node contrast.js --selftest`
function selftest() {
  const near = (a, b) => Math.abs(a - b) < 0.01;
  const assert = (cond, msg) => {
    if (!cond) throw new Error(`selftest: ${msg}`);
  };
  assert(near(ratio("#000000", "#ffffff"), 21), "black on white is 21:1");
  assert(near(ratio("#ffffff", "#ffffff"), 1), "white on white is 1:1");
  assert(near(ratio("#616e7c", "#ffffff"), 5.21), "known pair 5.21:1");
  assert(near(ratio("#ffffff", "#616e7c"), 5.21), "order does not change the ratio");
  assert(near(ratio("#fff", "#000"), 21), "3-digit hex expands");
  assert(near(ratio("oklch(1 0 0)", "oklch(0 0 0)"), 21), "oklch white on black is 21:1");
  assert(near(ratio("oklch(50% 0 0)", "#636363"), 1), "oklch L=0.5 grey is #636363");
  assert(near(ratio("oklch(0.5 0 0)", "oklch(50% 0 0)"), 1), "L as fraction or percent");
  assert(near(ratio("oklch(1 0 0 / 0%)", "#000000"), 1), "a fully transparent foreground is the background");
  assert(Math.abs(ratio("oklch(1 0 0 / 50%)", "#000000") - 5.28) < 0.05, "50% white over black composites to mid grey");
  assert(near(ratio("oklch(1 0 0 / 1)", "#000000"), 21), "alpha 1 is opaque");
  assert(toHex("oklch(1 0 0)") === "#ffffff" && toHex("#FFF") === "#ffffff", "--hex prints #rrggbb for oklch and hex");
  assert(toHex("oklch(50% 0 0)") === "#636363", "--hex of oklch L=0.5 grey");
  assert(toHex("oklch(1 0 0 / 50%)", "#000000") === "#808080", "--hex composites a translucent color over its background");
  let threw = false;
  try { toHex("oklch(1 0 0 / 50%)"); } catch { threw = true; }
  assert(threw, "--hex of a translucent color with no background is an error, not a guess");
  for (const [fg, bg] of [["oklch(1 0 0 / 10%)", "oklch(0.21 0.006 285.885)"], ["oklch(1 0 0 / 15%)", "#191f28"]])
    assert(ratio(fg, bg) === ratio(toHex(fg, bg), bg), `${fg} on ${bg} measures the same as its --hex`);
  console.log("selftest: pass");
}

if (process.argv[2] === "--selftest") selftest();
else main(process.argv.slice(2));
