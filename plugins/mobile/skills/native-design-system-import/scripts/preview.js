#!/usr/bin/env node
// Renders the phase 4 approval page from the proposal: one self-contained HTML file, light and dark
// side by side, every role with its hex and the symbols of the platforms served (Compose, SwiftUI,
// macOS), every contrast pair measured by contrast.js, the type ramp, spacing and radius.
//
//   node preview.js <proposal.json> <out.html>
//   node preview.js --selftest
//
// proposal.json (write it in the scratchpad; it is the proposal, not a deliverable):
// {
//   "name": "Acme", "references": ["refs/brand.md"], "platforms": ["android", "ios"],   default; ["macos"] for a Mac
//   "colors": { "primary": { "light": "#2F6B4F", "dark": "#96D4B3", "swiftui": "Color.dsPrimary + AccentColor",
//                            "macos": "Color.dsPrimary + AccentColor (Multicolor only)",   only when macos is served
//                            "origin": "sourced: brand.md" }, ... },
//   "typography": [ { "role": "Body", "compose": "bodyLarge", "ios": ".body", "family": "system",
//                     "android": "16/24", "iosSize": "17/22", "macosSize": "13/16", "weight": "400" } ],   weight may be "500 / semibold"
//   "spacing": { "xs": 4, "sm": 8 }, "radius": { "sm": 8, "md": 12 }
// }
// Roles that are not Material 3 roles are shown as AppTheme.extendedColors.<role>.

const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const CONTRAST = path.join(__dirname, "..", "assets", "template-design-system", "contrast.js");
const M3 = new Set(("primary onPrimary primaryContainer onPrimaryContainer inversePrimary secondary onSecondary " +
  "secondaryContainer onSecondaryContainer tertiary onTertiary tertiaryContainer onTertiaryContainer error onError " +
  "errorContainer onErrorContainer background onBackground surface onSurface surfaceVariant onSurfaceVariant " +
  "surfaceTint inverseSurface inverseOnSurface outline outlineVariant scrim surfaceBright surfaceDim " +
  "surfaceContainerLowest surfaceContainerLow surfaceContainer surfaceContainerHigh surfaceContainerHighest").split(" "));
const compose = (role) => (M3.has(role) ? `MaterialTheme.colorScheme.${role}` : `AppTheme.extendedColors.${role}`);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function measure(fg, bg) {
  const out = execFileSync("node", [CONTRAST, fg, bg], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
  return Number(out.split(":")[0]);
}
// fallthrough exit code 1 (below 3:1) still prints the ratio
function ratio(fg, bg) {
  try { return measure(fg, bg); } catch (e) { return Number(String(e.stdout).split(":")[0]); }
}

// The phase 3 pair list (synthesis.md), row by row, plus one pair it does not require, labeled.
// [fg, bg, bar, note]
function pairs(colors) {
  const list = [];
  const add = (f, b, bar) => {   // once per pair: onSurface on surface comes from the on- regex and the text loop
    if (colors[f] && colors[b] && !list.some(([x, y]) => x === f && y === b))
      list.push([f, b, bar, f === "onSurfaceVariant" && b === "surfaceVariant" ? "extra, not in the phase 3 list" : ""]);
  };
  const extra = Object.keys(colors).filter((r) => !M3.has(r));
  for (const r of Object.keys(colors)) {   // every on-role on its base or container (extra roles too)
    const m = /^on([A-Z]\w*)$/.exec(r);
    if (m) add(r, m[1][0].toLowerCase() + m[1].slice(1), 4.5);
  }
  for (const text of ["onSurface", "onSurfaceVariant"])
    for (const s of ["surface", "surfaceContainerLowest", "surfaceContainerLow", "surfaceContainer", "surfaceContainerHigh", "surfaceContainerHighest"])
      add(text, s, 4.5);
  add("inverseOnSurface", "inverseSurface", 4.5);   // the on- regex cannot see it: the "On" is inside
  add("inversePrimary", "inverseSurface", 4.5);
  add("primary", "surface", 4.5);
  add("error", "surface", 4.5);
  for (const r of extra) if (!/^on[A-Z]|Container$/.test(r)) add(r, "surface", 4.5);   // success as text
  add("outline", "surface", 3);
  return list;
}

function column(p, mode) {
  const c = (r) => p.colors[r]?.[mode], on = new Set(p.platforms ?? ["android", "ios"]);
  const bg = c("surface") ?? (mode === "light" ? "#FFFFFF" : "#000000");
  const fg = c("onSurface") ?? (mode === "light" ? "#000000" : "#FFFFFF");
  const swatches = Object.entries(p.colors).map(([role, v]) => {
    const onc = p.colors["on" + role[0].toUpperCase() + role.slice(1)]?.[mode];
    const sym = [on.has("android") && compose(role), on.has("ios") && v.swiftui, on.has("macos") && `macOS: ${v.macos ?? ""}`];
    return `<div class="sw"><div class="chip" style="background:${esc(v[mode])};color:${esc(onc ?? fg)}">${onc ? "Aa" : ""}</div>
      <div><b>${esc(role)}</b> ${esc(v[mode])}${sym.filter(Boolean).map((x) => `<br><code>${esc(x)}</code>`).join("")}
      <br><small>${esc(v.origin)}</small></div></div>`;
  }).join("");
  const rows = pairs(p.colors).map(([f, b, bar, note]) => {
    const r = ratio(c(f), c(b)), ok = r >= bar;
    return `<tr><td><span class="pair" style="background:${esc(c(b))};color:${esc(c(f))}">Aa</span> ${esc(f)} on ${esc(b)}${note ? ` <small>(${esc(note)})</small>` : ""}</td>
      <td>${esc(c(f))} on ${esc(c(b))}</td><td>${r.toFixed(2)}:1</td><td class="${ok ? "ok" : "bad"}">${ok ? "pass" : "FAIL"} (${bar})</td></tr>`;
  }).join("");
  const type = (p.typography ?? []).map((t) => {
    const px = Number(String((on.has("ios") || on.has("android") ? t.iosSize ?? t.android : t.macosSize) ?? "16").split("/")[0]);
    const size = [on.has("android") && `${t.compose} ${t.android} sp`, on.has("ios") && `${t.ios} ${t.iosSize} pt`,
      on.has("macos") && `macOS ${t.ios} ${t.macosSize} pt`, t.family].filter(Boolean).join(", ");
    return `<p style="font-size:${px}px;font-weight:${Number.parseInt(t.weight, 10) || 400};margin:.3em 0"><b>${esc(t.role)}</b>
      <small>${esc(size)}</small><br>
      The quick brown fox jumps over the lazy dog.</p>`;
  }).join("");
  const spacing = Object.entries(p.spacing ?? {}).map(([k, v]) =>
    `<div class="bar"><span style="width:${Number(v) * 4}px;background:${esc(c("primary") ?? fg)}"></span> ${esc(k)} ${esc(v)}</div>`).join("");
  const radius = Object.entries(p.radius ?? {}).map(([k, v]) =>
    `<div class="rad" style="border-radius:${Number(v)}px;background:${esc(c("surfaceContainerHigh") ?? c("primaryContainer") ?? "#888888")}">${esc(k)} ${esc(v)}</div>`).join("");
  return `<section style="background:${esc(bg)};color:${esc(fg)}"><h2>${mode}</h2>
    <h3>Color roles</h3><div class="grid">${swatches}</div>
    <h3>Contrast (contrast.js)</h3><table>${rows}</table>
    <h3>Type ramp</h3>${type}<h3>Spacing</h3>${spacing}<h3>Radius</h3><div class="rads">${radius}</div></section>`;
}

function render(p) {
  for (const [role, v] of Object.entries(p.colors ?? {}))
    for (const mode of ["light", "dark"])
      if (!/^#[0-9A-F]{6}$/i.test(v?.[mode] ?? "")) throw new Error(`${role}.${mode} must be #RRGGBB (dark is mandatory), got ${v?.[mode]}`);
  return `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>${esc(p.name)} mobile tokens</title>
<style>
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,Roboto,"Segoe UI",sans-serif;background:#808080}
header{padding:16px;background:#FFFFFF;color:#000000}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,520px),1fr))}
section{padding:16px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}
.sw{display:flex;gap:8px;font-size:12px;align-items:flex-start}
.chip{flex:0 0 48px;height:48px;border-radius:8px;display:grid;place-items:center;font-weight:600;box-shadow:0 0 0 1px #8888}
code{font-size:11px;word-break:break-all}
table{border-collapse:collapse;font-size:12px;width:100%}td{padding:4px;border-bottom:1px solid #8884}
.pair{display:inline-block;padding:2px 6px;border-radius:4px;font-weight:600}
.ok{color:inherit}.bad{color:#FFFFFF;background:#B3261E;font-weight:700}
.bar{font-size:12px;margin:4px 0}.bar span{display:inline-block;height:10px;vertical-align:middle}
section p small{font-size:12px;font-weight:400}
.rads{display:flex;gap:10px;flex-wrap:wrap}.rad{width:96px;height:64px;display:grid;place-items:center;font-size:12px}
</style></head><body>
<header><h1>${esc(p.name)}: proposed mobile tokens</h1><p>References: ${(p.references ?? []).map(esc).join(", ")}.
Review aid only, not a deliverable. Real components render after the theme is applied.</p></header>
<main>${column(p, "light")}${column(p, "dark")}</main></body></html>
`;
}

function selftest() {
  const assert = (c, m) => { if (!c) throw new Error(`selftest: ${m}`); };
  const colors = {
    primary: { light: "#2F6B4F", dark: "#96D4B3", swiftui: "Color.dsPrimary", origin: "sourced" },
    onPrimary: { light: "#FFFFFF", dark: "#003823", swiftui: "Color.dsOnPrimary", origin: "derived" },
    surface: { light: "#FFFFFF", dark: "#0E1511", swiftui: "systemBackground", origin: "default" },
    onSurface: { light: "#161D19", dark: "#DCE5DF", swiftui: "label", origin: "default" },
    outline: { light: "#8A9A92", dark: "#83958B", swiftui: "Color.dsOutline", origin: "sourced" },
    success: { light: "#2D694D", dark: "#96D4B3", swiftui: "Color.dsSuccess", origin: "derived" },
    surfaceVariant: { light: "#D9E5DE", dark: "#2D3732", swiftui: "Color.dsSurfaceVariant", origin: "sourced" },
    onSurfaceVariant: { light: "#3F4943", dark: "#BDC9C2", swiftui: "Color.dsOnSurfaceVariant", origin: "sourced" },
    inverseSurface: { light: "#2B322E", dark: "#DCE5DF", swiftui: "not mapped", origin: "derived" },
    inverseOnSurface: { light: "#EAF3EE", dark: "#2B322E", swiftui: "not mapped", origin: "derived" },
  };
  const got = pairs(colors).map(([f, b, , note]) => `${f}/${b}${note ? "*" : ""}`).sort().join(" ");
  const want = ["onPrimary/primary", "onSurface/surface", "onSurfaceVariant/surface", "onSurfaceVariant/surfaceVariant*", "inverseOnSurface/inverseSurface",
    "primary/surface", "success/surface", "outline/surface"].sort().join(" ");
  assert(got === want, `pair list is the phase 3 list (* = labeled extra): got ${got}`);
  const html = render({
    name: "T", references: ["brand.md"], colors,
    typography: [{ role: "Body", compose: "bodyLarge", ios: ".body", android: "16/24", iosSize: "17/22", family: "system" }],
    spacing: { sm: 8 }, radius: { md: 12 },
  });
  assert(html.includes("6.29:1") && html.includes("#FFFFFF on #2F6B4F"), "onPrimary on primary is measured, 6.29:1");
  assert(html.includes("2.95:1") && html.includes("FAIL (3)"), "outline below 3:1 is shown as a failure");
  assert(html.includes("MaterialTheme.colorScheme.primary") && html.includes("AppTheme.extendedColors.success"), "symbols");
  assert((html.match(/<section/g) || []).length === 2, "light and dark side by side");
  assert(/onSurfaceVariant on surfaceVariant <small>\(extra/.test(html), "the one pair outside the phase 3 list is labeled");
  const mac = render({
    name: "T", references: ["brand.md"], platforms: ["macos"],
    colors: { surface: { ...colors.surface, macos: "Color.dsSurface (windowBackgroundColor)" } },
    typography: [{ role: "Body", ios: ".body", macosSize: "13/16", family: "system" }],
  });
  assert(!mac.includes("MaterialTheme") && !mac.includes(" sp,") && !mac.includes("systemBackground"), "a Mac-only preview shows no Compose or iOS label");
  assert(mac.includes("macOS: Color.dsSurface (windowBackgroundColor)") && mac.includes("macOS .body 13/16 pt"), "a Mac-only preview shows the macOS symbols and sizes");
  console.log("selftest: pass");
}

try {
  if (process.argv[2] === "--selftest") selftest();
  else {
    const [input, out] = process.argv.slice(2);
    if (!input || !out) { console.error("usage: node preview.js <proposal.json> <out.html>  |  --selftest"); process.exit(2); }
    fs.writeFileSync(out, render(JSON.parse(fs.readFileSync(input, "utf8"))));
    console.log(`preview: ${path.resolve(out)}`);
  }
} catch (e) {
  console.error(`preview.js: ${e.message}`);
  process.exit(e.message.startsWith("selftest") ? 1 : 2);
}
