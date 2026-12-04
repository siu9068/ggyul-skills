#!/usr/bin/env node
// Color arithmetic for the mobile design system, so no value is converted or derived by eye.
//
//   node to-oklch.js "#3B5BDB" ["#..."]           hex to oklch(L C H), one line per color
//   node to-oklch.js --tones "#3B5BDB" [chroma]   a tone ladder in the brand's hue
//   node to-oklch.js --selftest
//
// The hex to oklch part is the inline script from frontend:design-system-import's synthesis.md
// (Ottosson's sRGB to Oklab, the same math browsers use for oklch()).
//
// --tones derives Material 3 roles from one brand color without an HCT library. Tone means CIE L*,
// the lightness M3 tones are defined on, so the M3 role recipe (primary = tone 40, onPrimary = 100,
// ...) keeps its contrast behavior: tones 40 and 100 always clear 4.5:1. Hue stays the brand's
// OKLCH hue; chroma is the brand's (or the one given, for neutrals: 0 for gray, 0.01 to 0.03
// tinted) and is lowered only as far as needed to stay inside sRGB. Values are proposals: measure
// them with contrast.js.

const hex2rgb = (s) => {
  const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(s.trim());
  if (!m) throw new Error(`not a hex colour: ${s}`);
  const h = m[1].length === 3 ? m[1].replace(/./g, (c) => c + c) : m[1];
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
};
const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const enc = (c) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);

function lch(hex) {
  const [r, g, b] = hex2rgb(hex).map(lin);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  const L = 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s;
  const A = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s;
  const B = 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s;
  const C = Math.hypot(A, B);
  let H = C < 1e-4 ? 0 : (Math.atan2(B, A) * 180) / Math.PI; // achromatic: hue is noise
  if (H < 0) H += 360;
  return [L, C, H];
}
const oklch = (hex) => {
  const [L, C, H] = lch(hex);
  return `oklch(${L.toFixed(4)} ${C.toFixed(4)} ${H.toFixed(2)})`;
};

// oklch to linear sRGB, unclipped, so the caller can tell whether it is in gamut.
function linear(L, C, H) {
  const h = (H * Math.PI) / 180, a = C * Math.cos(h), b = C * Math.sin(h);
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ];
}
const inGamut = (rgb) => rgb.every((c) => c >= -1e-9 && c <= 1 + 1e-9);
// the most chroma up to C that lightness L at hue H can carry inside sRGB
function fit(L, C, H) {
  if (inGamut(linear(L, C, H))) return linear(L, C, H);
  let lo = 0, hi = C;
  for (let i = 0; i < 30; i++) {
    const mid = (lo + hi) / 2;
    if (inGamut(linear(L, mid, H))) lo = mid; else hi = mid;
  }
  return linear(L, lo, H);
}
const hexOf = (rgb) =>
  "#" + rgb.map((c) => Math.round(Math.min(1, Math.max(0, enc(c))) * 255).toString(16).padStart(2, "0")).join("").toUpperCase();
const lstarOfY = (y) => (y > 216 / 24389 ? 116 * Math.cbrt(y) - 16 : (y * 24389) / 27);
const yOf = (rgb) => 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];

function tone(T, C, H) {
  if (T <= 0) return "#000000";
  if (T >= 100) return "#FFFFFF";
  let lo = 0, hi = 1;
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2;
    if (lstarOfY(yOf(fit(mid, C, H))) < T) lo = mid; else hi = mid;
  }
  return hexOf(fit((lo + hi) / 2, C, H));
}

// The tones M3 color roles use (surface containers need the odd ones: 4, 6, 12, 17, 22, 24, 87 ...).
const TONES = [0, 4, 6, 10, 12, 17, 20, 22, 24, 30, 40, 50, 60, 70, 80, 87, 90, 92, 94, 95, 96, 98, 99, 100];

function main(args) {
  if (args[0] === "--tones") {
    if (!args[1]) throw new Error("--tones needs a color");
    const [, srcC, H] = lch(args[1]);
    const C = args[2] === undefined ? srcC : Number(args[2]);
    if (!(C >= 0)) throw new Error(`chroma must be a number >= 0: ${args[2]}`);
    console.log(`# tones for ${args[1]}, OKLCH hue ${H.toFixed(2)}, chroma up to ${C.toFixed(4)}`);
    for (const t of TONES) {
      const hex = tone(t, C, H);
      console.log(`${String(t).padStart(3)}  ${hex}  ${oklch(hex)}`);
    }
    return;
  }
  if (!args.length) {
    console.error('usage: node to-oklch.js "#RRGGBB" [...]  |  --tones "#RRGGBB" [chroma]  |  --selftest');
    process.exit(2);
  }
  for (const a of args) console.log(`${a}  ${oklch(a)}`);
}

// ponytail: one self-check instead of a test file
function selftest() {
  const assert = (cond, msg) => { if (!cond) throw new Error(`selftest: ${msg}`); };
  const wcag = (x, y) => {
    const Y = (h) => yOf(hex2rgb(h).map(lin));
    const [hi, lo] = [Y(x), Y(y)].sort((a, b) => b - a);
    return (hi + 0.05) / (lo + 0.05);
  };
  assert(oklch("#FFFFFF") === "oklch(1.0000 0.0000 0.00)", "white is L 1, no chroma");
  assert(oklch("#000000") === "oklch(0.0000 0.0000 0.00)", "black is L 0");
  assert(tone(50, 0, 0) === "#777777", "neutral tone 50 is #777777 (L* 50)");
  assert(tone(0, 0.2, 268) === "#000000" && tone(100, 0.2, 268) === "#FFFFFF", "tone 0 and 100 are black and white");
  const [, C, H] = lch("#3B5BDB");
  for (const t of TONES.slice(1, -1)) {
    const got = lstarOfY(yOf(hex2rgb(tone(t, C, H)).map(lin)));
    assert(Math.abs(got - t) < 0.6, `tone ${t} lands on L* ${got.toFixed(2)}`);
  }
  for (const t of [30, 40, 50, 60, 70, 80, 90]) {
    const h = lch(tone(t, C, H))[2];
    assert(Math.abs(h - H) < 3, `tone ${t} keeps the hue (${h.toFixed(2)} vs ${H.toFixed(2)})`);
  }
  assert(wcag(tone(40, C, H), "#FFFFFF") >= 4.5, "tone 40 on white clears 4.5:1");
  assert(wcag(tone(10, C, H), tone(90, C, H)) >= 4.5, "tone 10 on tone 90 clears 4.5:1");
  assert(wcag(tone(20, C, H), tone(80, C, H)) >= 4.5, "tone 20 on tone 80 clears 4.5:1");
  console.log("selftest: pass");
}

try {
  if (process.argv[2] === "--selftest") selftest();
  else main(process.argv.slice(2));
} catch (e) {
  console.error(`to-oklch.js: ${e.message}`);
  process.exit(e.message.startsWith("selftest") ? 1 : 2);
}
