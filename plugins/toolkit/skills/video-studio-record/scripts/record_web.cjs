#!/usr/bin/env node
// Record a scripted web flow as a high-quality CFR mp4 plus a step timeline.
//
//   NODE_PATH="$(npm root -g)" node record_web.cjs <flow.json> <out-base> [--rehearse] [--headed]
//
// Writes <out-base>.mp4 and <out-base>.json. The cursor is not drawn: the timeline carries every
// step's time and target box so the compositor can animate its own oversized cursor.
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
const { chromium } = require("playwright");

const [flowPath, outBase] = process.argv.slice(2).filter((a) => !a.startsWith("--"));
const rehearse = process.argv.includes("--rehearse");
const headed = process.argv.includes("--headed");
if (!flowPath || !outBase) {
  console.error("usage: record_web.cjs <flow.json> <out-base> [--rehearse] [--headed]");
  process.exit(2);
}
const flow = JSON.parse(fs.readFileSync(flowPath, "utf8"));
const vp = flow.viewport || { width: 1920, height: 1080 };
const fps = flow.fps || 60;
const dsf = flow.deviceScaleFactor || 1; // 2 records at 2x the viewport so compositor zooms stay sharp
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function run() {
  const browser = await chromium.launch({ headless: !headed });
  const context = await browser.newContext({
    viewport: vp,
    deviceScaleFactor: dsf,
    colorScheme: flow.colorScheme || "light",
    locale: flow.locale || "ko-KR",
    storageState: flow.storageState || undefined,
  });
  const page = await context.newPage();
  await page.goto(flow.url, { waitUntil: "networkidle" });

  const frames = [];
  const frameDir = fs.mkdtempSync(path.join(os.tmpdir(), "vs-frames-"));
  let cdp;
  let shooting = false;
  let shooter = null;
  if (!rehearse && dsf > 1) {
    // The screencast ignores deviceScaleFactor and sends CSS-pixel frames, so a 2x take loops
    // captureScreenshot with a scaled clip instead. It delivers fewer frames (about 13 fps at
    // 2880x1800 on an M1 Pro): short hover transitions look stepped. Each frame is stamped at the
    // middle of its capture.
    cdp = await context.newCDPSession(page);
    shooting = true;
    shooter = (async () => {
      while (shooting) {
        const a = Date.now() / 1000;
        const r = await cdp.send("Page.captureScreenshot", {
          format: "jpeg",
          quality: 95,
          clip: { x: 0, y: 0, width: vp.width, height: vp.height, scale: dsf },
        });
        const file = path.join(frameDir, `${String(frames.length).padStart(6, "0")}.jpg`);
        fs.writeFileSync(file, Buffer.from(r.data, "base64"));
        frames.push({ file, ts: (a + Date.now() / 1000) / 2 });
      }
    })();
    while (!frames.length) await sleep(20);
  } else if (!rehearse) {
    cdp = await context.newCDPSession(page);
    cdp.on("Page.screencastFrame", async (f) => {
      const file = path.join(frameDir, `${String(frames.length).padStart(6, "0")}.jpg`);
      fs.writeFileSync(file, Buffer.from(f.data, "base64"));
      frames.push({ file, ts: f.metadata.timestamp });
      await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }).catch(() => {});
    });
    await cdp.send("Page.startScreencast", {
      format: "jpeg",
      quality: 95,
      maxWidth: vp.width,
      maxHeight: vp.height,
    });
    while (!frames.length) await sleep(20);
  }
  const t0 = rehearse ? Date.now() / 1000 : frames[0].ts;
  const now = () => +(Date.now() / 1000 - t0).toFixed(3);
  await sleep(flow.leadIn ?? 800);

  const timeline = [];
  const failures = [];
  for (const [i, step] of flow.steps.entries()) {
    const entry = { i, label: step.label || step.action, action: step.action, t: now() };
    try {
      const loc = step.selector ? page.locator(step.selector).first() : null;
      if (loc) {
        await loc.scrollIntoViewIfNeeded({ timeout: 5000 });
        const b = await loc.boundingBox();
        if (b) {
          entry.box = { x: b.x / vp.width, y: b.y / vp.height, w: b.width / vp.width, h: b.height / vp.height };
          await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 20 });
          entry.t = now(); // the moment the pointer arrives, which is when a cursor click should land
        }
      }
      switch (step.action) {
        case "goto": await page.goto(new URL(step.url, flow.url).href, { waitUntil: "networkidle" }); break;
        case "click": await loc.click(); break;
        case "hover": break;
        case "fill": await loc.click(); await loc.pressSequentially(step.value, { delay: step.typeDelay ?? 70 }); break;
        case "press": await page.keyboard.press(step.key); break;
        case "scroll": await page.mouse.wheel(0, step.y || 600); break;
        case "wait": await sleep(step.ms || 1000); break;
        case "waitFor": await page.locator(step.selector).first().waitFor({ timeout: step.ms || 10000 }); break;
        default: throw new Error(`unknown action ${step.action}`);
      }
    } catch (e) {
      failures.push({ i, label: entry.label, error: e.message.split("\n")[0] });
      if (!rehearse) throw e;
    }
    timeline.push(entry);
    await sleep(step.hold ?? 900);
  }
  await sleep(flow.tail ?? 1200);
  const end = now();

  if (shooter) {
    shooting = false;
    await shooter;
  } else if (cdp) await cdp.send("Page.stopScreencast");
  await browser.close();

  if (rehearse) {
    console.log(JSON.stringify({ ok: failures.length === 0, failures, duration: end }, null, 2));
    process.exit(failures.length ? 1 : 0);
  }

  // Frames arrive only when the page changes. Lay them onto a constant-rate grid by hard-linking
  // the latest frame at or before each tick, so the mp4 clock matches the timeline exactly.
  const seqDir = path.join(frameDir, "cfr");
  fs.mkdirSync(seqDir);
  const ticks = Math.round(end * fps);
  for (let k = 0, j = 0; k < ticks; k++) {
    while (j + 1 < frames.length && frames[j + 1].ts - t0 <= k / fps) j++;
    fs.linkSync(frames[j].file, path.join(seqDir, `${String(k).padStart(6, "0")}.jpg`));
  }
  fs.mkdirSync(path.dirname(path.resolve(outBase)), { recursive: true });
  execFileSync("ffmpeg", [
    "-loglevel", "error", "-y", "-framerate", String(fps), "-i", path.join(seqDir, "%06d.jpg"),
    "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-crf", "16",
    "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", `${outBase}.mp4`,
  ]);
  fs.rmSync(frameDir, { recursive: true, force: true });
  const out = { video: path.basename(`${outBase}.mp4`), fps, size: vp, deviceScaleFactor: dsf, duration: end, steps: timeline };
  fs.writeFileSync(`${outBase}.json`, JSON.stringify(out, null, 2));
  console.log(JSON.stringify({ ok: true, video: `${outBase}.mp4`, frames: frames.length, duration: end }));
}

run().catch((e) => {
  console.error(`✗ ${e.message}`);
  process.exit(1);
});
