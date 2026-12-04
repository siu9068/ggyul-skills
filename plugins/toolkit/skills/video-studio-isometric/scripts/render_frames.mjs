#!/usr/bin/env node
// Renders an HTML scene to a video clip by stepping a virtual clock one frame at a time in headless Chrome
// (CDP, no dependencies) and piping each screenshot to ffmpeg.
// Chrome discovery and the idea of a clock shim installed before page scripts come from anatomy
// scripts/drive.mjs (MIT, Copyright (c) 2026 Ryan, see licenses/anatomy-LICENSE.txt).
//
//   node render_frames.mjs <page.html> --out clip.mp4|clip.webm --fps 30 --size 1920x1080 --duration 6
//        [--check-frame N | --no-check] [--keep-frames <dir>]
//   node render_frames.mjs <page.html> --stills 0.5,2,4.2 --out <dir> --fps 30 --size 1920x1080
//   node render_frames.mjs --self-test
//
// .mp4 is opaque h264 (bt709); .webm is VP9 with alpha (yuva420p), the page background forced transparent.
// Prints one JSON line: {"ok","frames","duration","deterministic","out","ms_per_frame","solids",...}.
import { chromePort } from "./chrome-port.mjs";
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

// Installed before any page script. Time moves only when the renderer calls __clock.advanceTo(ms).
const CLOCK = `(() => {
  let now = 0, seq = 0, frames = [], seed = 0x2545f491;
  const timers = new Map();
  const EPOCH = 1767225600000;
  Math.random = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  performance.now = () => now;
  Date.now = () => EPOCH + now;
  window.requestAnimationFrame = (cb) => { const id = ++seq; frames.push([id, cb]); return id; };
  window.cancelAnimationFrame = (id) => { frames = frames.filter(([i]) => i !== id); };
  const add = (cb, ms, args, every) => { const id = ++seq; const wait = Math.max(0, Number(ms) || 0); timers.set(id, { at: now + wait, cb, args, every: every ? Math.max(1, wait) : 0 }); return id; };
  window.setTimeout = (cb, ms, ...args) => add(cb, ms, args, false);
  window.setInterval = (cb, ms, ...args) => add(cb, ms, args, true);
  window.clearTimeout = window.clearInterval = (id) => { timers.delete(id); };
  window.IntersectionObserver = class { constructor(cb) { this.cb = cb; } observe(target) { queueMicrotask(() => this.cb([{ isIntersecting: true, intersectionRatio: 1, target }], this)); } unobserve() {} disconnect() {} takeRecords() { return []; } };
  window.__clock = {
    advanceTo(ms) {
      for (;;) {
        let due = null;
        for (const [id, t] of timers) if (t.at <= ms && (!due || t.at < due[1].at)) due = [id, t];
        if (!due) break;
        const [id, t] = due;
        now = Math.max(now, t.at);
        if (t.every) t.at += t.every; else timers.delete(id);
        if (typeof t.cb === "function") t.cb(...t.args);
      }
      now = ms;
      const run = frames; frames = [];
      for (const [, cb] of run) cb(now);
      for (const a of document.getAnimations()) { a.pause(); a.currentTime = now; }
      return now;
    },
  };
})();`;

const CLEAR_BG = `document.addEventListener("DOMContentLoaded", () => { const s = document.createElement("style"); s.textContent = "html,body{background:transparent!important}"; document.head.append(s); });`;

function chromePath() {
  const candidates = [
    process.env.CHROME_PATH,
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
  ].filter(Boolean);
  for (const root of [join(homedir(), "Library/Caches/ms-playwright"), join(homedir(), ".cache/ms-playwright")]) {
    if (!existsSync(root)) continue;
    for (const dir of readdirSync(root).filter((d) => d.startsWith("chromium-")).sort().reverse()) {
      for (const sub of ["chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing", "chrome-mac/Chromium.app/Contents/MacOS/Chromium", "chrome-linux64/chrome", "chrome-linux/chrome"]) {
        candidates.push(join(root, dir, sub));
      }
    }
  }
  return candidates.find((path) => existsSync(path));
}

async function launch() {
  const binary = chromePath();
  if (!binary) throw new Error("No Chrome found. Set CHROME_PATH to a Chrome or Chromium binary.");
  const profile = mkdtempSync(join(tmpdir(), "iso-render-"));
  const flags = ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--no-default-browser-check", "--hide-scrollbars", "--allow-file-access-from-files", "--disable-gpu", "--enable-unsafe-swiftshader", "--force-color-profile=srgb", "--font-render-hinting=none", "--disable-lcd-text", "--disable-partial-raster", "about:blank"];
  if (process.platform === "linux") flags.unshift("--no-sandbox");
  const chrome = spawn(binary, flags);
  const port = await chromePort(chrome, profile);
  const close = () => {
    chrome.kill("SIGKILL");
    try { rmSync(profile, { recursive: true, force: true }); } catch {}
  };
  return { port, close };
}

// One fresh page with the clock installed, loaded and ready at t = 0 (frame 0 not yet advanced).
async function openPage(port, url, { width, height, alpha }) {
  const target = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json();
  const socket = new WebSocket(target.webSocketDebuggerUrl);
  let id = 0;
  let loaded = () => {};
  const pending = new Map();
  const problems = [];
  socket.onmessage = (message) => {
    const data = JSON.parse(message.data);
    if (data.method === "Page.loadEventFired") loaded();
    if (data.id && pending.has(data.id)) {
      pending.get(data.id)(data);
      pending.delete(data.id);
    } else if (data.method === "Runtime.consoleAPICalled" && data.params.type === "error") {
      problems.push(`console.error: ${data.params.args.map((a) => a.value ?? a.description ?? "").join(" ")}`.slice(0, 400));
    } else if (data.method === "Runtime.exceptionThrown") {
      const d = data.params.exceptionDetails;
      problems.push(`exception: ${d.exception?.description ?? d.text}`.slice(0, 400));
    }
  };
  await new Promise((done, fail) => { socket.onopen = done; socket.onerror = fail; });
  const send = (method, params = {}) =>
    new Promise((done, fail) => {
      const call = ++id;
      const timer = setTimeout(() => { pending.delete(call); fail(new Error(`Chrome did not answer ${method}`)); }, 60000);
      pending.set(call, (data) => { clearTimeout(timer); data.error ? fail(new Error(`${method}: ${data.error.message}`)) : done(data.result); });
      socket.send(JSON.stringify({ id: call, method, params }));
    });
  const evaluate = async (expression) => {
    const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result?.value;
  };
  await send("Runtime.enable");
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  if (alpha) await send("Emulation.setDefaultBackgroundColorOverride", { color: { r: 0, g: 0, b: 0, a: 0 } });
  await send("Page.addScriptToEvaluateOnNewDocument", { source: CLOCK + (alpha ? CLEAR_BG : "") });
  const load = new Promise((done) => (loaded = done));
  const nav = await send("Page.navigate", { url });
  if (nav.errorText) throw new Error(`Navigation failed: ${nav.errorText}`);
  let loadTimer;
  await Promise.race([load, new Promise((_, fail) => (loadTimer = setTimeout(() => fail(new Error("page load timed out")), 30000)))]).finally(() => clearTimeout(loadTimer));
  await evaluate(`Promise.resolve(window.__isoReady).then(() => document.fonts.ready).then(() => true)`);
  const shot = async () => Buffer.from((await send("Page.captureScreenshot", { format: "png", fromSurface: true })).data, "base64");
  const advance = (frame, fps) => evaluate(`__clock.advanceTo(${(frame * 1000) / fps})`);
  return { send, evaluate, shot, advance, problems, close: () => send("Target.closeTarget", { targetId: target.id }).catch(() => {}).finally(() => socket.close()) };
}

const sha = (buf) => createHash("sha256").update(buf).digest("hex");
const pngSize = (buf) => [buf.readUInt32BE(16), buf.readUInt32BE(20)];

function ffmpegArgs(out, fps, alpha) {
  const input = ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps), "-c:v", "png", "-i", "-"];
  const tags = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"];
  if (alpha) return [...input, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuva420p", "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "18", "-row-mt", "1", "-auto-alt-ref", "0", ...tags, "-r", String(fps), out];
  return [...input, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "16", ...tags, "-movflags", "+faststart", "-r", String(fps), out];
}

function probe(out) {
  const r = spawnSync("ffprobe", ["-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=codec_name,width,height,nb_read_packets:stream_tags=alpha_mode:format=duration", "-of", "json", out], { encoding: "utf8" });
  if (r.status !== 0) throw new Error(`ffprobe failed: ${r.stderr}`);
  const j = JSON.parse(r.stdout);
  const s = j.streams[0];
  return { codec: s.codec_name, width: s.width, height: s.height, frames: Number(s.nb_read_packets), alpha: s.tags?.alpha_mode === "1", container_duration: Number(j.format.duration) };
}

export async function render({ page, out, fps = 30, width = 1920, height = 1080, duration, checkFrame, stills, keepFrames }) {
  const url = /^https?:|^file:/.test(page) ? page : pathToFileURL(resolve(page)).href;
  const alpha = !stills && /\.webm$/i.test(out);
  const total = stills ? Math.max(...stills.map((t) => Math.round(t * fps))) + 1 : Math.round(duration * fps);
  if (!(total > 0)) throw new Error("duration must give at least one frame");
  const check = checkFrame === null ? null : Math.min(total - 1, checkFrame ?? Math.floor(total / 2));
  const started = Date.now();
  const chrome = await launch();
  const hashes = [];
  let deterministic = null;
  let solids = 0;
  let problems = [];
  try {
    const p = await openPage(chrome.port, url, { width, height, alpha });
    solids = await p.evaluate(`document.querySelectorAll(".iso-solid").length`);
    let ff = null;
    let ffDone = null;
    if (!stills) {
      mkdirSync(resolve(out, ".."), { recursive: true });
      ff = spawn("ffmpeg", ffmpegArgs(out, fps, alpha), { stdio: ["pipe", "inherit", "inherit"] });
      ffDone = new Promise((done) => ff.on("exit", done));
    }
    if (keepFrames) mkdirSync(keepFrames, { recursive: true });
    if (stills) mkdirSync(out, { recursive: true });
    const wanted = new Map((stills ?? []).map((t) => [Math.round(t * fps), t]));
    for (let frame = 0; frame < total; frame++) {
      await p.advance(frame, fps);
      if (stills && !wanted.has(frame)) continue;
      const png = await p.shot();
      if (frame === 0) {
        const [w, h] = pngSize(png);
        if (w !== width || h !== height) throw new Error(`screenshot is ${w}x${h}, expected ${width}x${height}`);
      }
      hashes.push(sha(png));
      if (stills) writeFileSync(join(out, `at-${wanted.get(frame)}s.png`), png);
      if (keepFrames) writeFileSync(join(keepFrames, `f${String(frame).padStart(5, "0")}.png`), png);
      if (ff && !ff.stdin.write(png)) await new Promise((done) => ff.stdin.once("drain", done));
    }
    problems = [...p.problems];
    await p.close();
    if (ff) {
      ff.stdin.end();
      const code = await ffDone;
      if (code !== 0) throw new Error(`ffmpeg exited ${code}`);
    }
    if (check !== null && !stills) {
      // A second, fresh page that seeks straight to the check frame in one clock jump. It matches only
      // when the frame is a pure function of t (no state carried across frames, no real clocks).
      const q = await openPage(chrome.port, url, { width, height, alpha });
      await q.advance(check, fps);
      deterministic = sha(await q.shot()) === hashes[check];
      problems.push(...q.problems);
      await q.close();
    }
  } finally {
    chrome.close();
  }
  const ms_per_frame = Math.round((Date.now() - started) / total);
  if (stills) return { ok: problems.length === 0, frames: total, stills: stills.length, out, solids, ms_per_frame, problems, hashes };
  const info = probe(out);
  const ok = problems.length === 0 && info.frames === total && info.width === width && info.height === height && info.alpha === alpha && deterministic !== false;
  return { ok, frames: info.frames, expected_frames: total, duration: +(total / fps).toFixed(4), fps, size: [width, height], codec: info.codec, alpha: info.alpha, deterministic, check_frame: check, out, solids, ms_per_frame, problems, hashes };
}

async function selfTest() {
  const dir = mkdtempSync(join(tmpdir(), "iso-selftest-"));
  const page = join(dir, "t.html");
  writeFileSync(
    page,
    `<!doctype html><html><body style="margin:0;background:#123">
<div id="b" style="position:absolute;width:8px;height:8px;background:#fff"></div>
<div id="c" style="position:absolute;left:40px;width:8px;height:8px;background:red;animation:m 1s linear infinite"></div>
<style>@keyframes m{to{transform:translateY(40px)}}</style>
<script>
let flip = false; const b = document.getElementById("b"); const OPACITY = (0.5 + Math.random() / 2).toFixed(3);
setInterval(() => { flip = !flip; }, 100);
function tick(now) {
  b.style.left = (now * (window.STATEFUL ? (window.x = (window.x ?? 0) + 0.001) : 0.05)).toFixed(2) + "px"; b.style.top = (flip ? 20 : 0) + "px"; b.style.opacity = OPACITY;
  requestAnimationFrame(tick); }
requestAnimationFrame(tick);
</script></body></html>`,
  );
  const results = [];
  for (const out of [join(dir, "t.mp4"), join(dir, "t.webm")]) {
    const r = await render({ page, out, fps: 12, width: 64, height: 48, duration: 1 });
    if (!r.ok) throw new Error(`self-test render failed: ${JSON.stringify({ ...r, hashes: undefined })}`);
    if (r.frames !== 12 || r.deterministic !== true) throw new Error(`self-test: frames ${r.frames}, deterministic ${r.deterministic}`);
    if (new Set(r.hashes).size < 6) throw new Error("self-test: the clock did not move the page");
    if (out.endsWith(".webm") && !r.alpha) throw new Error("self-test: webm has no alpha");
    results.push(`${out.slice(-4)} frames=${r.frames} deterministic=${r.deterministic} alpha=${r.alpha}`);
  }
  // A page that carries state across frames must be caught.
  writeFileSync(page, readFileSync(page, "utf8").replace("<script>", "<script>window.STATEFUL = true;"));
  const bad = await render({ page, out: join(dir, "bad.mp4"), fps: 12, width: 64, height: 48, duration: 1 });
  if (bad.deterministic !== false || bad.ok) throw new Error("self-test: a stateful page passed the seek check");
  results.push("stateful page deterministic=false");
  rmSync(dir, { recursive: true, force: true });
  console.log(`render_frames self-test: ok (${results.join("; ")})`);
}

async function main() {
  const argv = process.argv.slice(2);
  if (argv.includes("--self-test")) return selfTest();
  const opt = { checkFrame: undefined };
  const rest = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--out") opt.out = argv[++i];
    else if (a === "--fps") opt.fps = Number(argv[++i]);
    else if (a === "--size") [opt.width, opt.height] = argv[++i].split("x").map(Number);
    else if (a === "--duration") opt.duration = Number(argv[++i]);
    else if (a === "--check-frame") opt.checkFrame = Number(argv[++i]);
    else if (a === "--no-check") opt.checkFrame = null;
    else if (a === "--stills") opt.stills = argv[++i].split(",").map(Number);
    else if (a === "--keep-frames") opt.keepFrames = argv[++i];
    else rest.push(a);
  }
  opt.page = rest[0];
  if (!opt.page || !opt.out || (!opt.stills && !(opt.duration > 0))) {
    console.error("usage: render_frames.mjs <page.html> --out clip.mp4|clip.webm --fps 30 --size 1920x1080 --duration 6 [--check-frame N | --no-check]\n       render_frames.mjs <page.html> --stills 0.5,2 --out <dir> [--fps --size]\n       render_frames.mjs --self-test");
    process.exit(2);
  }
  const r = await render(opt);
  delete r.hashes;
  console.log(JSON.stringify(r));
  process.exit(r.ok ? 0 : 1);
}

main().catch((error) => {
  console.log(JSON.stringify({ ok: false, error: String(error.message ?? error) }));
  process.exit(1);
});
