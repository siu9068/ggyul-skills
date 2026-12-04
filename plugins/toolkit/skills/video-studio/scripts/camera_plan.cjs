#!/usr/bin/env node
'use strict';
// camera_plan.cjs: Screen Studio style virtual camera for one screen-recording clip.
//
//   node camera_plan.cjs --video <clip.mp4> --out <base> [--steps <flow.json> --in <s> --speed <x>]
//        [--taps <taps.json>]  (taps: [{"t": clip seconds, "x": 0..1, "y": 0..1, "w"?, "h"?}], weighted like
//                               steps; with w and h the entry is a focus box centred on x, y, so the camera
//                               frames that region instead of a tap-sized square around the touch point)
//        [--max-zoom 1.3] [--retime <factor>] [--emit-gsap <selector>] [--preview <out.mp4>]
//
// Writes <base>.camera.json. Keys interpolate pairwise: scale = zoom and translate = -zoom*(c-0.5)
// of the element size (x and y) both follow springEase between consecutive keys, and two equal
// consecutive keys are a hold. Interpolating in transform space keeps the frame edges covered,
// because "edge hidden" is linear in (scale, translate). Needs ffmpeg and ffprobe on PATH.

const fs = require('fs');
const path = require('path');
const { spawnSync, spawn } = require('child_process');

// activity map
const SAMPLE_FPS = 10;        // activity samples per second
const ANALYSIS_W = 192;       // analysis frame width in px; height keeps the aspect
const PIXEL_DIFF = 18;        // gray-level change that marks a pixel changed
const CELL = 4;               // blob grid cell size in analysis px
const CELL_MIN_PX = 2;        // changed px a cell needs to count (drops compression speckle)
const MIN_BLOB = 0.0006;      // blobs under this fraction of the frame are noise (caret, clock digit)
const STATUS_BAR = 0.04;      // top band ignored on portrait footage (status bar clock, battery)
const FULL_FRAC = 0.2;        // changed fraction above which a sample is a full-screen change
const AMBIENT_FRAC = 0.05;    // scattered change under this fraction ...
const AMBIENT_AREA = 0.5;     // ... spread over more than this of the frame ...
const AMBIENT_MIN = 1.5;      // ... for this long without a break is ambient (confetti, shimmer), not action (s)
// events and clusters
const STEP_READ = 1.2;        // a step's result stays worth watching this long after its t (s)
const WEAK_READ = 0.5;        // same for pixel activity, after the change stops (s)
const RUN_GAP = 0.15;         // activity samples closer than this form one run (s)
const CLUSTER_GAP = 0.6;      // events closer than this in time may share a cluster (s)
const CLUSTER_DIST = 0.25;    // ... when their boxes are closer than this (normalized)
// camera
const ZOOM_MAX_AREA = 0.2;    // zoom only on clusters covering less than this of the frame
const MARGIN = 1.6;           // view size = region size * MARGIN
const MIN_ZOOM_GAIN = 1.15;   // targets under this zoom stay wide
const MIN_FOCUS = 1.0;        // a pixel-only cluster must last this long to earn a zoom (s)
const REGION_JOIN = 0.04;     // change blobs closer than this form one region inside a cluster
const FIRST_BONUS = 3;        // a region opening a burst of change scores this many plain hits
const FOCUS_PAD = 0.02;       // space kept between the focus region and the view edge
const TAP_SIZE = 0.3;         // tap hint box width; height matches it in pixels
const LEAD = 0.6;             // the move toward a cluster starts this long before it (s)
const TRANSITION = 0.8;       // duration of one camera move (s)
const MIN_HOLD = 1.0;         // shortest hold after a move lands (s); full-screen changes may cut it
const MAX_ZOOM_INS = 1;       // zoom-ins per clip; more reads as a busy camera, so later clusters stay in the current view
const SAME_ZOOM = 0.12;       // hysteresis: a new target closer than this in zoom ...
const SAME_DIST = 0.06;       // ... and this in centre keeps the current view
const SPRING_OMEGA = 6;       // stiffness of the critically damped ease
// idle and retime
const IDLE_MIN = 0.7;         // shortest idle span (s)
const IDLE_EDGE = 0.25;       // normal-speed time kept at each edge of an idle span (s)
const STEP_GUARD = 0.6;       // never idle this long before a step (pointer travel)
// preview
const PREVIEW_MAX_W = 960;    // preview render width cap in px

const WIDE = { zoom: 1, cx: 0.5, cy: 0.5 };

function die(msg) {
  process.stderr.write(`✗ ${msg}\n`);
  process.exit(1);
}

function parseArgs(argv) {
  const a = {};
  for (let i = 0; i < argv.length; i += 2) {
    if (!argv[i].startsWith('--') || argv[i + 1] === undefined) die(`bad argument near "${argv[i]}"`);
    a[argv[i].slice(2)] = argv[i + 1];
  }
  const known = ['video', 'out', 'steps', 'in', 'speed', 'max-zoom', 'retime', 'emit-gsap', 'preview', 'taps'];
  for (const k of Object.keys(a)) if (!known.includes(k)) die(`unknown option --${k}`);
  if (!a.video || !a.out) die('usage: --video <clip.mp4> --out <base> [--steps f.json --in s --speed x] [--taps t.json] [--max-zoom 1.3] [--retime f] [--emit-gsap sel] [--preview out.mp4]');
  const num = (k, def, min) => {
    if (a[k] === undefined) return def;
    const v = Number(a[k]);
    if (!Number.isFinite(v) || v < min) die(`--${k} must be a number >= ${min}, got "${a[k]}"`);
    return v;
  };
  return {
    video: a.video, out: a.out, steps: a.steps, taps: a.taps, gsap: a['emit-gsap'], preview: a.preview,
    in: num('in', 0, 0), speed: num('speed', 1, 0.01), maxZoom: num('max-zoom', 1.3, 1),
    retime: a.retime === undefined ? null : num('retime', 1, 1.01),
  };
}

function probe(video) {
  if (!fs.existsSync(video)) die(`video not found: ${video}`);
  const r = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries',
    'stream=width,height,r_frame_rate:format=duration', '-of', 'json', video], { encoding: 'utf8' });
  if (r.error) die('ffprobe not found on PATH');
  let j;
  try { j = JSON.parse(r.stdout); } catch { j = {}; }
  const s = j.streams && j.streams[0];
  if (r.status !== 0 || !s || !s.width) die(`not a readable video: ${video}`);
  const [n, d] = s.r_frame_rate.split('/').map(Number);
  return { width: s.width, height: s.height, fps: Math.round((n / (d || 1)) * 1000) / 1000, duration: Number(j.format.duration) };
}

// ---------- activity map ----------

function decodeGray(video, aw, ah) {
  const r = spawnSync('ffmpeg', ['-v', 'error', '-i', video, '-vf',
    `fps=${SAMPLE_FPS},scale=${aw}:${ah}:flags=area,format=gray`, '-f', 'rawvideo', '-'], { maxBuffer: 1 << 30 });
  if (r.error || r.status !== 0) die(`ffmpeg could not decode ${video}: ${String(r.stderr || r.error).trim()}`);
  return r.stdout;
}

// 8-connected components over active grid cells; returns [{px, x0, y0, x1, y1}] in cell units.
function findBlobs(cells, gw, gh) {
  const seen = new Uint8Array(cells.length);
  const blobs = [];
  for (let k = 0; k < cells.length; k++) {
    if (seen[k] || cells[k] < CELL_MIN_PX) continue;
    const b = { px: 0, x0: gw, y0: gh, x1: 0, y1: 0 };
    const stack = [k];
    seen[k] = 1;
    while (stack.length) {
      const c = stack.pop(), cx = c % gw, cy = (c - cx) / gw;
      b.px += cells[c];
      b.x0 = Math.min(b.x0, cx); b.x1 = Math.max(b.x1, cx);
      b.y0 = Math.min(b.y0, cy); b.y1 = Math.max(b.y1, cy);
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const nx = cx + dx, ny = cy + dy, n = ny * gw + nx;
        if (nx < 0 || ny < 0 || nx >= gw || ny >= gh || seen[n] || cells[n] < CELL_MIN_PX) continue;
        seen[n] = 1;
        stack.push(n);
      }
    }
    blobs.push(b);
  }
  return blobs;
}

function union(a, b) {
  if (!a || !b) return a || b;
  const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y);
  return { x, y, w: Math.max(a.x + a.w, b.x + b.w) - x, h: Math.max(a.y + a.h, b.y + b.h) - y };
}

// One sample per 1/SAMPLE_FPS: {t, frac, box|null}; t is the end of the diffed interval.
function activityMap(video, meta) {
  const aw = ANALYSIS_W, ah = Math.max(2, Math.round((aw * meta.height) / meta.width / 2) * 2);
  const raw = decodeGray(video, aw, ah), size = aw * ah, n = Math.floor(raw.length / size);
  const top = meta.height > meta.width ? Math.round(STATUS_BAR * ah) : 0;
  const gw = Math.ceil(aw / CELL), gh = Math.ceil(ah / CELL), minPx = MIN_BLOB * size;
  const samples = [];
  for (let i = 1; i < n; i++) {
    const a = raw.subarray((i - 1) * size, i * size), b = raw.subarray(i * size, (i + 1) * size);
    const cells = new Uint16Array(gw * gh);
    for (let y = top; y < ah; y++) {
      const row = ((y / CELL) | 0) * gw;
      for (let x = 0; x < aw; x++) if (Math.abs(a[y * aw + x] - b[y * aw + x]) > PIXEL_DIFF) cells[row + ((x / CELL) | 0)]++;
    }
    let px = 0, box = null;
    const blobs = [];
    for (const bl of findBlobs(cells, gw, gh)) {
      if (bl.px < minPx) continue;
      px += bl.px;
      blobs.push({
        x: (bl.x0 * CELL) / aw, y: (bl.y0 * CELL) / ah,
        w: Math.min((bl.x1 + 1) * CELL, aw) / aw - (bl.x0 * CELL) / aw,
        h: Math.min((bl.y1 + 1) * CELL, ah) / ah - (bl.y0 * CELL) / ah,
      });
      box = union(box, blobs[blobs.length - 1]);
    }
    samples.push({ t: i / SAMPLE_FPS, frac: px / size, box, blobs });
  }
  return dropAmbient(samples);
}

// Long unbroken stretches of sparse, frame-wide change are background animation: clear their box.
function dropAmbient(samples) {
  const isAmb = (s) => s.box && s.frac < AMBIENT_FRAC && s.box.w * s.box.h > AMBIENT_AREA;
  for (let i = 0; i < samples.length;) {
    let j = i;
    while (j < samples.length && isAmb(samples[j])) j++;
    if ((j - i) / SAMPLE_FPS >= AMBIENT_MIN) for (let k = i; k < j; k++) Object.assign(samples[k], { box: null, blobs: [], ambient: true });
    i = Math.max(j, i + 1);
  }
  return samples;
}

// ---------- events and clusters ----------

function rectGap(a, b) {
  const dx = Math.max(0, a.x - (b.x + b.w), b.x - (a.x + a.w));
  const dy = Math.max(0, a.y - (b.y + b.h), b.y - (a.y + a.h));
  return Math.hypot(dx, dy);
}

// Greedy merge of events {t0, t1, box, full, strong} that are close in time and space.
function mergeEvents(evs, gap, dist) {
  const out = [];
  for (const e of [...evs].sort((a, b) => a.t0 - b.t0)) {
    let c = null;
    for (let i = out.length - 1; i >= 0 && !c; i--) {
      const o = out[i];
      if (o.full === e.full && e.t0 - o.t1 <= gap && rectGap(o.box, e.box) <= dist) c = o;
    }
    const sbox = e.strong && !e.full ? e.box : null;
    const st = sbox ? e.t0 : Infinity;
    if (!c) { out.push({ ...e, sbox, st }); continue; }
    c.t1 = Math.max(c.t1, e.t1);
    c.box = union(c.box, e.box);
    c.sbox = union(c.sbox, sbox);
    c.st = Math.min(c.st, st);
    c.strong = c.strong || e.strong;
  }
  return out;
}

// Clusters with a focus box (the region to frame), a start (the first step or tap when the focus
// is their box, so a tap inside a long animated stretch is not framed early) and a readable flag,
// all judged in source time so a retimed plan makes the same choices.
function clustersOf(events, samples) {
  return mergeEvents(events, CLUSTER_GAP, CLUSTER_DIST).map((c) => {
    const focus = focusBox(c, samples);
    return { ...c, focus, start: focus === c.sbox ? c.st : c.t0, readable: c.strong || c.t1 - c.t0 >= MIN_FOCUS };
  });
}

// A cluster too large to zoom is often separate regions (a chip row reacting to an input field).
// Prefer step/tap boxes; else the change region that changes most often, where opening a burst of
// change (the sample before was quiet) counts FIRST_BONUS times: that is where the user acted.
function focusBox(c, samples) {
  if (c.full || c.box.w * c.box.h <= ZOOM_MAX_AREA) return c.box;
  if (c.sbox) return c.sbox;
  let regions = [];
  samples.forEach((s, i) => {
    if (s.t <= c.t0 || s.t > c.t1 || s.frac > FULL_FRAC) return;
    const lead = i === 0 || !samples[i - 1].blobs.length;
    for (const b of s.blobs) regions.push({ box: b, hits: new Set([s.t]), leads: new Set(lead ? [s.t] : []) });
    regions = joinRegions(regions);
  });
  if (!regions.length) return c.box;
  const score = (r) => r.hits.size + FIRST_BONUS * r.leads.size;
  return regions.reduce((best, r) => (score(r) > score(best) ? r : best)).box;
}

// Merges regions whose boxes touch until none do.
function joinRegions(regions) {
  for (let i = 0; i < regions.length; i++) {
    for (let j = i + 1; j < regions.length; j++) {
      const a = regions[i], b = regions[j];
      if (rectGap(a.box, b.box) > REGION_JOIN) continue;
      regions[i] = { box: union(a.box, b.box), hits: new Set([...a.hits, ...b.hits]), leads: new Set([...a.leads, ...b.leads]) };
      regions.splice(j, 1);
      i = -1;
      break;
    }
  }
  return regions;
}

function tapEvents(file, meta) {
  let j;
  try { j = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { die(`cannot read taps ${file}: ${e.message}`); }
  if (!Array.isArray(j)) die(`${file} must be a JSON array of {t, x, y}`);
  const tw = TAP_SIZE, th = (TAP_SIZE * meta.width) / meta.height;
  return j.filter((p) => {
    if (![p.t, p.x, p.y].every(Number.isFinite) || p.x < 0 || p.x > 1 || p.y < 0 || p.y > 1) die(`${file}: bad tap ${JSON.stringify(p)}`);
    return p.t >= 0 && p.t <= meta.duration;
  }).map((p) => {
    const focus = Number.isFinite(p.w) && Number.isFinite(p.h);
    const w = focus ? clamp(p.w, 0.01, 1) : tw, h = focus ? clamp(p.h, 0.01, 1) : th;
    return {
      t0: p.t, t1: p.t + STEP_READ, full: false, strong: true, label: focus ? 'focus' : 'tap',
      box: { x: clamp(p.x - w / 2, 0, 1 - w), y: clamp(p.y - h / 2, 0, 1 - h), w, h },
    };
  });
}

function stepEvents(file, opt, duration) {
  let j;
  try { j = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { die(`cannot read steps ${file}: ${e.message}`); }
  if (!j || !Array.isArray(j.steps)) die(`${file} has no "steps" array`);
  const evs = [];
  for (const s of j.steps) {
    if (!Number.isFinite(s.t)) die(`${file}: step ${s.i} has no numeric t`);
    const t = (s.t - opt.in) / opt.speed;
    if (t < 0 || t > duration) continue;
    const b = s.box;
    if (b && ![b.x, b.y, b.w, b.h].every(Number.isFinite)) die(`${file}: step ${s.i} has a malformed box`);
    const box = b ? clampBox(b) : { x: 0, y: 0, w: 1, h: 1 };
    evs.push({ t0: t, t1: t + STEP_READ, box, full: !b, strong: true, label: s.label || s.action || '' });
  }
  return evs;
}

function clampBox(b) {
  const x = clamp(b.x, 0, 1), y = clamp(b.y, 0, 1);
  return { x, y, w: clamp(b.w, 0, 1 - x), h: clamp(b.h, 0, 1 - y) };
}

function activityEvents(samples) {
  const dt = 1 / SAMPLE_FPS;
  const weak = samples.filter((s) => s.box)
    .map((s) => ({ t0: s.t - dt, t1: s.t, box: s.box, full: s.frac > FULL_FRAC, strong: false }));
  return mergeEvents(weak, RUN_GAP, CLUSTER_DIST).map((e) => ({ ...e, t1: e.t1 + WEAK_READ }));
}

// Spans with no kept blob and no nearby step, at least IDLE_MIN long.
function idleSpans(samples, steps, duration) {
  const busy = samples.filter((s) => s.box).map((s) => [s.t - 1 / SAMPLE_FPS, s.t])
    .concat(steps.map((e) => [e.t0 - STEP_GUARD, e.t0 + STEP_READ]))
    .sort((a, b) => a[0] - b[0]);
  const idle = [];
  let cur = 0;
  for (const [a, b] of busy.concat([[duration, duration]])) {
    if (a - cur >= IDLE_MIN) idle.push([Math.max(0, cur), Math.min(a, duration)]);
    cur = Math.max(cur, b);
  }
  return idle;
}

// ---------- camera ----------

function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }

// On portrait footage a full-width row (phone UI) is fitted by its height alone.
function targetFor(c, maxZoom, portrait) {
  const f = c.focus || c.box;
  if (c.full || f.w * f.h > ZOOM_MAX_AREA) return WIDE;
  const band = portrait && f.w * MARGIN * MIN_ZOOM_GAIN > 1;
  const zoom = Math.min(maxZoom, 1 / Math.max(band ? 0 : f.w * MARGIN, f.h * MARGIN, 1e-6));
  if (zoom < MIN_ZOOM_GAIN) return WIDE;
  const half = 0.5 / zoom;
  return { zoom, cx: aim(f.x, f.w, c.box.x, c.box.w, half), cy: aim(f.y, f.h, c.box.y, c.box.h, half) };
}

// View centre on one axis: keep the focus in view, lean toward the whole cluster when the cluster
// fits the view on this axis, hide frame edges.
function aim(f0, fl, u0, ul, half) {
  const lo = f0 + fl + FOCUS_PAD - half, hi = f0 - FOCUS_PAD + half;
  const c = lo <= hi && ul <= 2 * half ? clamp(u0 + ul / 2, lo, hi) : f0 + fl / 2;
  return clamp(c, half, 1 - half);
}

function near(a, b) {
  return Math.abs(a.zoom - b.zoom) < SAME_ZOOM && Math.hypot(a.cx - b.cx, a.cy - b.cy) < SAME_DIST;
}

// Shots in time order to keys [{t, zoom, cx, cy}]: moves of TRANSITION, holds of at least MIN_HOLD.
function planKeys(clusters, duration, maxZoom, portrait) {
  const shots = clusters
    .map((c) => ({ start: c.start - LEAD, end: c.t1, full: c.full, target: targetFor(c, maxZoom, portrait), keep: c.readable }))
    .filter((s) => s.keep || s.target === WIDE)
    .sort((a, b) => a.start - b.start);
  const keys = [{ t: 0, ...WIDE }];
  let cur = WIDE, lastEnd = 0, free = 0, zoomIns = 0;
  const moveTo = (t, target, force, until) => {
    if (near(cur, target)) return;
    // 한 번 들어간 뒤에는 옮기거나 다시 나오지 않는다(들어갔다 나오는 반복이 산만하다). 화면 전체가 바뀔 때만 와이드로 돌아간다
    if (cur !== WIDE && !(target === WIDE && force)) return;
    if (target !== WIDE && zoomIns >= MAX_ZOOM_INS) return;
    const earliest = force ? lastEnd : free;
    t = Math.min(Math.max(t, earliest), duration - TRANSITION);
    if (t < earliest || t > until) return;
    if (t <= 0 && keys.length === 1) {
      keys[0] = { t: 0, ...target };
    } else {
      if (keys[keys.length - 1].t < t - 1e-6) keys.push({ t, ...cur });
      keys.push({ t: t + TRANSITION, ...target });
    }
    if (target !== WIDE) zoomIns++;
    cur = target;
    lastEnd = keys[keys.length - 1].t;
    free = lastEnd + MIN_HOLD;
  };
  shots.forEach((s) => {
    moveTo(s.start, s.target, s.full, s.target === WIDE ? Infinity : s.end - MIN_HOLD);
  });
  return keys.map(roundKey);
}

// Rounds to 3 decimals without letting the rounded centre expose an edge.
function roundKey(k) {
  const zoom = r3(k.zoom), lo = Math.ceil((500 / zoom) - 1e-9) / 1000, hi = r3(1 - lo);
  return { t: r3(k.t), zoom, cx: clamp(r3(k.cx), lo, hi), cy: clamp(r3(k.cy), lo, hi) };
}

function springEase(p) {
  if (p <= 0) return 0;
  if (p >= 1) return 1;
  const w = SPRING_OMEGA;
  return (1 - (1 + w * p) * Math.exp(-w * p)) / (1 - (1 + w) * Math.exp(-w));
}

// Transform at time t: {zoom, tx, ty}, tx/ty as fractions of the element size.
function cameraAt(keys, t) {
  const tf = (k) => ({ zoom: k.zoom, tx: -k.zoom * (k.cx - 0.5), ty: -k.zoom * (k.cy - 0.5) });
  let i = 0;
  while (i + 1 < keys.length && keys[i + 1].t <= t) i++;
  const a = tf(keys[i]);
  if (i + 1 >= keys.length) return a;
  const b = tf(keys[i + 1]), s = springEase((t - keys[i].t) / (keys[i + 1].t - keys[i].t));
  return { zoom: a.zoom + s * (b.zoom - a.zoom), tx: a.tx + s * (b.tx - a.tx), ty: a.ty + s * (b.ty - a.ty) };
}

// ---------- retime ----------

// Segments [a, b, speed] covering [0, duration]; idle interiors run `factor` times faster.
function retimeSegments(idle, duration, factor) {
  const segs = [];
  let cur = 0;
  for (const [a, b] of idle) {
    const f0 = a + IDLE_EDGE, f1 = b - IDLE_EDGE;
    if (f1 - f0 < 0.1) continue;
    if (f0 > cur) segs.push([cur, f0, 1]);
    segs.push([f0, f1, factor]);
    cur = f1;
  }
  if (duration > cur) segs.push([cur, duration, 1]);
  return segs;
}

function timeMap(segs) {
  return (t) => {
    let out = 0;
    for (const [a, b, sp] of segs) {
      if (t <= a) break;
      out += (Math.min(t, b) - a) / sp;
    }
    return out;
  };
}

function writeRetimed(video, segs, fps, out) {
  const n = segs.length;
  const parts = segs.map(([a, b, sp], i) => `[s${i}]trim=start=${a.toFixed(4)}:end=${b.toFixed(4)},setpts=(PTS-STARTPTS)/${sp}[v${i}]`);
  const graph = `[0:v]split=${n}${segs.map((_, i) => `[s${i}]`).join('')};${parts.join(';')};` +
    `${segs.map((_, i) => `[v${i}]`).join('')}concat=n=${n}:v=1:a=0,fps=${fps}[out]`;
  const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-i', video, '-filter_complex', graph, '-map', '[out]', '-an',
    '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', out], { encoding: 'utf8' });
  if (r.error || r.status !== 0) die(`retime render failed: ${String(r.stderr || r.error).trim()}`);
}

// ---------- outputs ----------

function r3(v) { return Math.round(v * 1000) / 1000; }

function cameraJson(meta, video, maxZoom, keys, idle, events) {
  return {
    video, fps: meta.fps, size: { width: meta.width, height: meta.height }, duration: r3(meta.duration),
    max_zoom: maxZoom, ease: `spring omega ${SPRING_OMEGA} on scale and translate (-zoom*(c-0.5))`,
    keys, idle: idle.map(([a, b]) => [r3(a), r3(b)]),
    events: events.map((e) => ({
      t: r3(e.t0), x: r3(e.box.x), y: r3(e.box.y), w: r3(e.box.w), h: r3(e.box.h),
      source: e.strong ? 'step' : 'activity', ...(e.label ? { label: e.label } : {}), ...(e.full ? { full: true } : {}),
    })),
  };
}

function gsapSource(cam, selector, key) {
  const st = (k) => `scale: ${r3(k.zoom)}, xPercent: ${r3(-100 * k.zoom * (k.cx - 0.5))}, yPercent: ${r3(-100 * k.zoom * (k.cy - 0.5))}`;
  const lines = [`  tl.to(el, { ${st(cam.keys[0])}, transformOrigin: "50% 50%", duration: 0 }, 0);`];
  for (let i = 0; i + 1 < cam.keys.length; i++) {
    const a = cam.keys[i], b = cam.keys[i + 1];
    if (a.zoom === b.zoom && a.cx === b.cx && a.cy === b.cy) continue;
    lines.push(`  tl.fromTo(el, { ${st(a)} }, { ${st(b)}, duration: ${r3(b.t - a.t)}, ease: cameraEase, immediateRender: false }, ${a.t});`);
  }
  return `// Generated by camera_plan.cjs for ${cam.video}. Do not edit; re-run the script.
// Apply it to a wrapper div around the <video> (never the timed media element itself); the wrapper must
// fill a parent with overflow: hidden, and its transform belongs to this camera. Scoped in an IIFE so
// several cameras can share one page: call window.__vsCamera[${JSON.stringify(key)}](tl, el).
(function () {
function cameraEase(p) {
  if (p <= 0) return 0;
  if (p >= 1) return 1;
  return (1 - (1 + ${SPRING_OMEGA} * p) * Math.exp(-${SPRING_OMEGA} * p)) / (1 - ${1 + SPRING_OMEGA} * Math.exp(-${SPRING_OMEGA}));
}
function applyCamera(tl, el = ${JSON.stringify(selector)}) {
${lines.join('\n')}
  return tl;
}
if (typeof window !== "undefined") (window.__vsCamera = window.__vsCamera || {})[${JSON.stringify(key)}] = applyCamera;
if (typeof module !== "undefined") module.exports = { applyCamera, cameraEase };
})();
`;
}

// Renders the clip through the camera (bilinear crop and scale in JS) for visual checks.
async function renderPreview(video, meta, keys, out) {
  const pw = Math.min(PREVIEW_MAX_W, meta.width) & ~1;
  const ph = Math.round((pw * meta.height) / meta.width / 2) * 2;
  const dec = spawn('ffmpeg', ['-v', 'error', '-i', video, '-vf', `scale=${pw}:${ph}`, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { stdio: ['ignore', 'pipe', 'inherit'] });
  const enc = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', `${pw}x${ph}`, '-r', String(meta.fps),
    '-i', '-', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'ignore', 'inherit'] });
  const fsize = pw * ph * 3;
  let buf = Buffer.alloc(0), n = 0;
  for await (const chunk of dec.stdout) {
    buf = Buffer.concat([buf, chunk]);
    while (buf.length >= fsize) {
      const frame = warp(buf.subarray(0, fsize), pw, ph, cameraAt(keys, n++ / meta.fps));
      buf = buf.subarray(fsize);
      if (!enc.stdin.write(frame)) await new Promise((r) => enc.stdin.once('drain', r));
    }
  }
  enc.stdin.end();
  const code = await new Promise((r) => enc.on('close', r));
  if (code !== 0) die('preview encode failed');
}

// Source sample positions for one axis; -1 marks a pixel outside the source (a camera bug).
function axis(len, zoom, shift) {
  const i0 = new Int32Array(len), f = new Float32Array(len);
  for (let o = 0; o < len; o++) {
    const raw = (0.5 + ((o + 0.5) / len - 0.5 - shift) / zoom) * len - 0.5;
    const s = clamp(raw, 0, len - 1);
    i0[o] = Math.abs(raw - s) > 1 ? -1 : Math.min(len - 2, Math.floor(s));
    f[o] = s - i0[o];
  }
  return { i0, f };
}

// Bilinear crop and scale of one rgb24 frame; uncovered pixels are painted magenta.
function warp(src, w, h, cam) {
  const out = Buffer.alloc(w * h * 3), X = axis(w, cam.zoom, cam.tx), Y = axis(h, cam.zoom, cam.ty);
  for (let y = 0; y < h; y++) {
    const r0 = Y.i0[y] * w, fy = Y.f[y];
    for (let x = 0; x < w; x++) {
      const p = (r0 + X.i0[x]) * 3, fx = X.f[x], o = (y * w + x) * 3;
      if (Y.i0[y] < 0 || X.i0[x] < 0) { out[o] = 255; out[o + 1] = 0; out[o + 2] = 255; continue; }
      for (let c = 0; c < 3; c++) {
        const top = src[p + c] + fx * (src[p + 3 + c] - src[p + c]);
        const bot = src[p + w * 3 + c] + fx * (src[p + w * 3 + 3 + c] - src[p + w * 3 + c]);
        out[o + c] = top + fy * (bot - top);
      }
    }
  }
  return out;
}

// ---------- main ----------

async function main() {
  const opt = parseArgs(process.argv.slice(2));
  const meta = probe(opt.video);
  if (!(meta.duration > 0)) die(`video has no duration: ${opt.video}`);
  const steps = (opt.steps ? stepEvents(opt.steps, opt, meta.duration) : [])
    .concat(opt.taps ? tapEvents(opt.taps, meta) : []);
  const portrait = meta.height > meta.width;
  const samples = activityMap(opt.video, meta);
  const events = steps.concat(activityEvents(samples)).sort((a, b) => a.t0 - b.t0);
  const idle = idleSpans(samples, steps, meta.duration);
  const clusters = clustersOf(events, samples);
  const keys = planKeys(clusters, meta.duration, opt.maxZoom, portrait);
  const cam = cameraJson(meta, opt.video, opt.maxZoom, keys, idle, events);
  const summary = { ok: true, camera: `${opt.out}.camera.json`, keys: keys.length,
    zoom_moves: keys.filter((k, i) => i && k.zoom !== keys[i - 1].zoom).length, max_used: Math.max(...keys.map((k) => k.zoom)),
    events: events.length, idle_s: r3(idle.reduce((s, [a, b]) => s + b - a, 0)) };
  fs.writeFileSync(summary.camera, JSON.stringify(cam, null, 1) + '\n');
  if (opt.gsap) fs.writeFileSync((summary.gsap = `${opt.out}.gsap.js`), gsapSource(cam, opt.gsap, path.basename(opt.out)));

  let final = { video: opt.video, meta, keys };
  if (opt.retime) {
    const segs = retimeSegments(idle, meta.duration, opt.retime), T = timeMap(segs);
    const rmeta = { ...meta, duration: T(meta.duration) };
    const rvideo = `${opt.out}.retimed.mp4`;
    writeRetimed(opt.video, segs, meta.fps, rvideo);
    const mapEv = (e) => ({ ...e, t0: T(e.t0), t1: T(e.t1) });
    const rkeys = planKeys(clusters.map((c) => ({ ...mapEv(c), start: T(c.start) })), rmeta.duration, opt.maxZoom, portrait);
    const rcam = cameraJson(rmeta, rvideo, opt.maxZoom, rkeys, idle.map(([a, b]) => [T(a), T(b)]), events.map(mapEv));
    fs.writeFileSync(`${opt.out}.retimed.camera.json`, JSON.stringify(rcam, null, 1) + '\n');
    if (opt.gsap) fs.writeFileSync(`${opt.out}.retimed.gsap.js`, gsapSource(rcam, opt.gsap, `${path.basename(opt.out)}.retimed`));
    const real = probe(rvideo).duration;
    Object.assign(summary, { retimed: rvideo, retimed_keys: rkeys.length, retimed_duration: r3(rmeta.duration),
      retimed_probe: r3(real), saved_s: r3(meta.duration - rmeta.duration) });
    final = { video: rvideo, meta: rmeta, keys: rkeys };
  }
  if (opt.preview) {
    await renderPreview(final.video, final.meta, final.keys, opt.preview);
    summary.preview = opt.preview;
  }
  process.stdout.write(JSON.stringify(summary) + '\n');
}

if (require.main === module) main().catch((e) => die(e.stack || String(e)));
module.exports = { probe, activityMap, clustersOf, springEase, cameraAt, targetFor, planKeys, mergeEvents, retimeSegments, timeMap };
