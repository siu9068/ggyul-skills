#!/usr/bin/env node
// Writes asset-catalog colorsets (Any + Dark appearance) from one JSON map, so twenty Contents.json
// files are not typed by hand.
//
//   node colorsets.js [--check] <path/to/Colors.xcassets> <colors.json>
//   colors.json: { "Primary": ["#3B5BDB", "#B0C6FF"], "AccentColor": ["#3B5BDB", "#B0C6FF"] }
//                name: [light, dark], #RRGGBB or #AARRGGBB (alpha first, as tokens.md writes it)
//   node colorsets.js --selftest
//
// Components are written the way Xcode writes 8-bit hex ("0x3B"), which actool reads as sRGB.
// Prints one line per colorset: created, updated or unchanged. Writes the catalog's own
// Contents.json only if it is missing. --check writes nothing: it prints missing, differs or
// unchanged per colorset and exits 1 unless every one is unchanged (the re-run check before
// approval). Colorsets in the catalog that the map does not name are not compared.

const fs = require("fs");
const path = require("path");

const parse = (s) => {
  const m = /^#([0-9a-f]{6}|[0-9a-f]{8})$/i.exec(String(s).trim());
  if (!m) throw new Error(`not #RRGGBB or #AARRGGBB: ${s}`);
  const h = m[1].toUpperCase();
  const [a, rgb] = h.length === 8 ? [parseInt(h.slice(0, 2), 16) / 255, h.slice(2)] : [1, h];
  return { alpha: a.toFixed(3), red: `0x${rgb.slice(0, 2)}`, green: `0x${rgb.slice(2, 4)}`, blue: `0x${rgb.slice(4, 6)}` };
};
const entry = (hex, dark) => ({
  ...(dark ? { appearances: [{ appearance: "luminosity", value: "dark" }] } : {}),
  color: { "color-space": "srgb", components: parse(hex) },
  idiom: "universal",
});
const info = { author: "xcode", version: 1 };
const contents = ([light, dark]) =>
  JSON.stringify({ colors: [entry(light, false), entry(dark, true)], info }, null, 2) + "\n";

function write(catalog, map, check = false) {
  const out = [];
  const top = path.join(catalog, "Contents.json");
  if (!check && !fs.existsSync(top)) {
    fs.mkdirSync(catalog, { recursive: true });
    fs.writeFileSync(top, JSON.stringify({ info }, null, 2) + "\n");
  }
  for (const [name, pair] of Object.entries(map)) {
    if (!/^[A-Za-z][A-Za-z0-9]*$/.test(name)) throw new Error(`colorset name must be alphanumeric: ${name}`);
    if (!Array.isArray(pair) || pair.length !== 2) throw new Error(`${name}: expected [light, dark]`);
    const file = path.join(catalog, `${name}.colorset`, "Contents.json");
    const next = contents(pair);
    const prev = fs.existsSync(file) ? fs.readFileSync(file, "utf8") : null;
    if (!check && prev !== next) {
      fs.mkdirSync(path.dirname(file), { recursive: true });
      fs.writeFileSync(file, next);
    }
    const state = prev === next ? "unchanged" : prev === null ? (check ? "missing" : "created") : check ? "differs" : "updated";
    out.push(`${state.padEnd(9)} ${file}`);
  }
  return out;
}

function selftest() {
  const assert = (c, m) => { if (!c) throw new Error(`selftest: ${m}`); };
  const os = require("os");
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "colorsets-"));
  try {
    const cat = path.join(dir, "Colors.xcassets");
    const r1 = write(cat, { Primary: ["#3b5bdb", "#B0C6FF"], Scrim: ["#52000000", "#52000000"] });
    assert(r1.every((l) => l.startsWith("created")), "first run creates");
    const j = JSON.parse(fs.readFileSync(path.join(cat, "Primary.colorset", "Contents.json"), "utf8"));
    assert(j.colors[0].color.components.red === "0x3B" && j.colors[0].color.components.alpha === "1.000", "light is 0x3B, opaque");
    assert(j.colors[1].appearances[0].value === "dark" && j.colors[1].color.components.blue === "0xFF", "dark entry has the luminosity appearance");
    const s = JSON.parse(fs.readFileSync(path.join(cat, "Scrim.colorset", "Contents.json"), "utf8"));
    assert(s.colors[0].color.components.alpha === "0.322" && s.colors[0].color.components.red === "0x00", "#AARRGGBB puts alpha first");
    assert(write(cat, { Primary: ["#3B5BDB", "#B0C6FF"] })[0].startsWith("unchanged"), "same values are unchanged");
    const before = fs.readFileSync(path.join(cat, "Primary.colorset", "Contents.json"), "utf8");
    const dry = write(cat, { Primary: ["#3B5BDC", "#B0C6FF"], Outline: ["#6F7A73", "#88938D"] }, true);
    assert(dry[0].startsWith("differs") && dry[1].startsWith("missing"), "--check reports differs and missing");
    assert(fs.readFileSync(path.join(cat, "Primary.colorset", "Contents.json"), "utf8") === before && !fs.existsSync(path.join(cat, "Outline.colorset")), "--check writes nothing");
    assert(write(path.join(dir, "None.xcassets"), { Primary: ["#3B5BDB", "#B0C6FF"] }, true)[0].startsWith("missing") && !fs.existsSync(path.join(dir, "None.xcassets")), "--check on no catalog creates none");
    assert(write(cat, { Primary: ["#3B5BDC", "#B0C6FF"] })[0].startsWith("updated"), "new values update");
    let threw = false;
    try { write(cat, { Bad: ["blue", "#000000"] }); } catch { threw = true; }
    assert(threw, "a non-hex value is an error");
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log("selftest: pass");
}

try {
  if (process.argv[2] === "--selftest") selftest();
  else {
    const check = process.argv[2] === "--check";
    const [catalog, json] = process.argv.slice(check ? 3 : 2);
    if (!catalog || !json) {
      console.error("usage: node colorsets.js [--check] <Colors.xcassets> <colors.json>  |  --selftest");
      process.exit(2);
    }
    const lines = write(catalog, JSON.parse(fs.readFileSync(json, "utf8")), check);
    for (const line of lines) console.log(line);
    if (check && !lines.every((l) => l.startsWith("unchanged"))) process.exitCode = 1;
  }
} catch (e) {
  console.error(`colorsets.js: ${e.message}`);
  process.exit(e.message.startsWith("selftest") ? 1 : 2);
}
