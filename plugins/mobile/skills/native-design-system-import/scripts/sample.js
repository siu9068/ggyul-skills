#!/usr/bin/env node
// Reads exact pixel colors out of a PNG screenshot, so a color taken from a screenshot is a
// measurement and not a reading by eye. No dependencies (node's zlib only).
//
//   node sample.js size <png>                       width x height in px
//   node sample.js at <png> x,y [x,y ...]           #RRGGBB per point: the most frequent color in the
//                                                   5x5 px around it, so an anti-aliased edge cannot win
//   node sample.js px <png> x,y [x,y ...]           #RRGGBB of exactly that pixel (edges, corner radius)
//   node sample.js top <png> [x,y,w,h] [n]          the n (default 12) most frequent colors in a region
//   node sample.js --selftest
//
// 8-bit, non-interlaced PNGs (what simulators, adb screencap and sips write). Convert a JPEG first:
// `sips -s format png in.jpg --out in.png`. A Display P3 screenshot (most iPhone device captures)
// must be converted to sRGB first, or every value is off; this script warns when the PNG carries
// a non-sRGB profile.

const fs = require("fs");
const zlib = require("zlib");

function decode(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error("not a PNG");
  let pos = 8, w, h, depth, type, interlace, palette = null, profile = null, srgb = false;
  const idat = [];
  while (pos < buf.length) {
    const len = buf.readUInt32BE(pos), kind = buf.toString("latin1", pos + 4, pos + 8);
    const data = buf.subarray(pos + 8, pos + 8 + len);
    if (kind === "IHDR") {
      [w, h] = [data.readUInt32BE(0), data.readUInt32BE(4)];
      [depth, type, interlace] = [data[8], data[9], data[12]];
    } else if (kind === "PLTE") palette = data;
    else if (kind === "IDAT") idat.push(data);
    else if (kind === "iCCP") profile = data.toString("latin1", 0, data.indexOf(0));
    else if (kind === "sRGB") srgb = true;
    else if (kind === "IEND") break;
    pos += 12 + len;
  }
  const channels = { 0: 1, 2: 3, 3: 1, 4: 2, 6: 4 }[type];
  if (depth !== 8 || interlace !== 0 || !channels)
    throw new Error(`unsupported PNG (bit depth ${depth}, color type ${type}, interlace ${interlace}): re-save with sips -s format png`);
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = w * channels, px = Buffer.alloc(w * h * 3);
  let prev = Buffer.alloc(stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], row = Buffer.from(raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1)));
    for (let i = 0; i < stride; i++) {
      const a = i >= channels ? row[i - channels] : 0, b = prev[i], c = i >= channels ? prev[i - channels] : 0;
      const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
      const pred = [0, a, b, (a + b) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? b : c][f];
      if (pred === undefined) throw new Error(`bad filter ${f} in row ${y}`);
      row[i] = (row[i] + pred) & 0xff;
    }
    for (let x = 0; x < w; x++) {
      const s = row.subarray(x * channels, x * channels + channels);
      const rgb = type === 3 ? palette.subarray(s[0] * 3, s[0] * 3 + 3) : channels < 3 ? [s[0], s[0], s[0]] : s;
      px.set([rgb[0], rgb[1], rgb[2]], (y * w + x) * 3);
    }
    prev = row;
  }
  return { w, h, px, profile, srgb };
}

const hexAt = (img, x, y) => {
  const i = (y * img.w + x) * 3;
  return "#" + [0, 1, 2].map((k) => img.px[i + k].toString(16).padStart(2, "0")).join("").toUpperCase();
};
function tally(img, x0, y0, rw, rh) {
  const m = new Map();
  for (let y = Math.max(0, y0); y < Math.min(img.h, y0 + rh); y++)
    for (let x = Math.max(0, x0); x < Math.min(img.w, x0 + rw); x++) {
      const k = hexAt(img, x, y);
      m.set(k, (m.get(k) ?? 0) + 1);
    }
  return [...m].sort((a, b) => b[1] - a[1]);
}
function load(file) {
  const img = decode(fs.readFileSync(file));
  if (img.profile && !/srgb/i.test(img.profile))
    console.error(`warning: ${file} carries the "${img.profile}" profile; values are not sRGB. Convert first:\n` +
      `  sips --matchTo '/System/Library/ColorSync/Profiles/sRGB Profile.icc' "${file}" --out <srgb>.png`);
  return img;
}

function main([cmd, file, ...rest]) {
  if (cmd === "size") {
    const img = load(file);
    console.log(`${img.w}x${img.h}`);
  } else if (cmd === "at" || cmd === "px") {
    const img = load(file);
    for (const p of rest) {
      const [x, y] = p.split(",").map(Number);
      if (!(x >= 0 && x < img.w && y >= 0 && y < img.h)) throw new Error(`point outside the image: ${p}`);
      console.log(`${p}  ${cmd === "px" ? hexAt(img, x, y) : tally(img, x - 2, y - 2, 5, 5)[0][0]}`);
    }
  } else if (cmd === "top") {
    const img = load(file);
    const region = rest[0] && rest[0].includes(",") ? rest.shift().split(",").map(Number) : [0, 0, img.w, img.h];
    const n = Number(rest[0] ?? 12), t = tally(img, ...region), total = t.reduce((s, [, c]) => s + c, 0);
    for (const [hex, c] of t.slice(0, n)) console.log(`${hex}  ${String(c).padStart(8)}  ${((100 * c) / total).toFixed(1)}%`);
  } else {
    console.error("usage: node sample.js size <png> | at|px <png> x,y [...] | top <png> [x,y,w,h] [n] | --selftest");
    process.exit(2);
  }
}

// ponytail: one self-check instead of a test file. Encodes small PNGs with every filter type.
function selftest() {
  const assert = (c, m) => { if (!c) throw new Error(`selftest: ${m}`); };
  const crc = (b) => { let c = ~0; for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = c & 1 ? (c >>> 1) ^ 0xedb88320 : c >>> 1; } return ~c >>> 0; };
  const chunk = (t, d) => {
    const head = Buffer.alloc(8); head.writeUInt32BE(d.length); head.write(t, 4, "latin1");
    const tail = Buffer.alloc(4); tail.writeUInt32BE(crc(Buffer.concat([Buffer.from(t, "latin1"), d])));
    return Buffer.concat([head, d, tail]);
  };
  const png = (w, h, rows, extra = []) => {
    const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 2;
    const raw = [];
    rows.forEach((row, y) => {
      const f = y % 5, prev = y ? rows[y - 1] : Buffer.alloc(row.length), out = Buffer.alloc(row.length);
      for (let i = 0; i < row.length; i++) {
        const a = i >= 3 ? row[i - 3] : 0, b = prev[i], c = i >= 3 ? prev[i - 3] : 0;
        const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
        out[i] = (row[i] - [0, a, b, (a + b) >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? b : c][f]) & 0xff;
      }
      raw.push(Buffer.from([f]), out);
    });
    return Buffer.concat([Buffer.from("89504e470d0a1a0a", "hex"), chunk("IHDR", ihdr), ...extra,
      chunk("IDAT", zlib.deflateSync(Buffer.concat(raw))), chunk("IEND", Buffer.alloc(0))]);
  };
  const W = 7, H = 6, rows = [];
  for (let y = 0; y < H; y++) {
    const r = Buffer.alloc(W * 3);
    for (let x = 0; x < W; x++) r.set(x < 5 ? [0x3b, 0x5b, 0xdb] : [(x * 37 + y * 11) & 0xff, y * 40, 0xff], x * 3);
    rows.push(r);
  }
  const img = decode(png(W, H, rows));
  assert(img.w === W && img.h === H, "size");
  assert(hexAt(img, 0, 0) === "#3B5BDB" && hexAt(img, 4, 5) === "#3B5BDB", "flat region decodes through every filter");
  for (let y = 0; y < H; y++) for (let x = 5; x < W; x++)
    assert(hexAt(img, x, y) === "#" + [(x * 37 + y * 11) & 0xff, y * 40, 0xff].map((v) => v.toString(16).padStart(2, "0")).join("").toUpperCase(), `pixel ${x},${y}`);
  assert(tally(img, 4, 2, 5, 5)[0][0] === "#3B5BDB", "at takes the 5x5 mode, not the edge pixel");
  assert(hexAt(img, 5, 2) !== "#3B5BDB", "px reads the edge pixel itself");
  assert(tally(img, 0, 0, W, H)[0][1] === 30, "top counts the flat color 30 times");
  const p3 = decode(png(W, H, rows, [chunk("iCCP", Buffer.concat([Buffer.from("Display P3\0\0", "latin1"), zlib.deflateSync(Buffer.alloc(4))]))]));
  assert(p3.profile === "Display P3", "reads the embedded profile name");
  console.log("selftest: pass");
}

try {
  if (process.argv[2] === "--selftest") selftest();
  else main(process.argv.slice(2));
} catch (e) {
  console.error(`sample.js: ${e.message}`);
  process.exit(e.message.startsWith("selftest") ? 1 : 2);
}
