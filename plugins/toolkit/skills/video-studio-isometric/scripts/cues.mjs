#!/usr/bin/env node
// Scene-local cue times (seconds) from the narration, for an isometric tour schedule.
//
//   node cues.mjs --video videos/<slug> --scene s03 --lang ko --spec cues.spec.json [--vo b03=0.4,b04=3.2] [--out cues.json]
//   node cues.mjs --self-test
//
// cues.spec.json: {"pins-set": ["b03", "핀이 모두 맞으면", -0.1], "turn": ["b04", "돌아갑니다"]}
// Word times come from narration/<lang>/words.json (video-studio-motion's bake) when its sig matches
// timing.json; otherwise the beat's duration is spread over its characters ("estimate", a few hundred ms off).
// vo: where each beat starts inside the scene. Default: the first beat at 0.4 s, each next one when the
// previous ends. HyperFrames must place vo-<beat> at the same offsets, or pass them here with --vo.
import { existsSync, mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const key = (w) => w.toLowerCase().replace(/[\s.,!?·…"'“”‘’()\[\]-]/g, "");
const units = (w) => [...key(w)].length;

function estimateWords(text, duration) {
  const words = text.split(/\s+/).filter((w) => units(w) > 0);
  const total = words.reduce((n, w) => n + units(w), 0) || 1;
  let at = 0;
  return words.map((w) => {
    const len = (duration * units(w)) / total;
    const row = [w, +at.toFixed(3), +(at + len).toFixed(3)];
    at += len;
    return row;
  });
}

// Same matching as video-studio-motion's when(): find the phrase in the joined unit string.
function phraseTime(words, phrase) {
  let s = "";
  const own = [];
  words.forEach(([w], n) => {
    let u = 0;
    for (const ch of key(w)) {
      s += ch;
      for (let q = 0; q < ch.length; q++) own.push([n, u]);
      u++;
    }
  });
  const i = s.indexOf(key(phrase));
  if (i < 0) return null;
  const [n, u] = own[i];
  const [w, a, b] = words[n];
  return a + ((b - a) * u) / units(w);
}

export function cuesFor({ scene, timing, words, spec, vo: voIn = {}, lead = 0.4 }) {
  const beats = new Map(timing.beats.map((b) => [b.id, b]));
  const vo = {};
  let at = lead;
  for (const id of scene.beats ?? []) {
    const beat = beats.get(id);
    if (!beat) throw new Error(`beat ${id} of scene ${scene.id} is not in timing.json`);
    vo[id] = voIn[id] ?? at;
    at = vo[id] + beat.duration;
  }
  const source = {};
  const wordsOf = (id) => {
    const baked = words?.beats?.[id];
    if (baked && baked.sig === beats.get(id).sig) {
      source[id] = words.source ?? "transcribe";
      return baked.words;
    }
    source[id] = "estimate";
    return estimateWords(beats.get(id).text, beats.get(id).duration);
  };
  const cues = {};
  for (const [name, [beat, phrase, offset = 0]] of Object.entries(spec)) {
    if (!(beat in vo)) throw new Error(`cue ${name}: beat ${beat} is not spoken in scene ${scene.id}`);
    const t = phraseTime(wordsOf(beat), phrase);
    if (t === null) throw new Error(`cue ${name}: "${phrase}" is not in beat ${beat}`);
    const time = +(vo[beat] + t + offset).toFixed(3);
    if (time < 0 || time > scene.duration) throw new Error(`cue ${name} at ${time} s falls outside the scene (0..${scene.duration})`);
    cues[name] = time;
  }
  return { scene: scene.id, duration: scene.duration, vo, source, cues };
}

function selfTest() {
  const assert = (ok, msg) => { if (!ok) throw new Error(`self-test: ${msg}`); };
  const scene = { id: "s03", duration: 6, beats: ["b03", "b04"] };
  const timing = { beats: [{ id: "b03", text: "핀이 모두 맞으면 문이 열립니다.", duration: 2.0, sig: "x" }, { id: "b04", text: "Then the plug turns.", duration: 1.5, sig: "y" }] };
  const words = { source: "transcribe", beats: { b03: { sig: "x", words: [["핀이", 0.1, 0.4], ["모두", 0.45, 0.7], ["맞으면", 0.75, 1.2], ["문이", 1.3, 1.5], ["열립니다", 1.55, 1.9]] } } };
  const spec = { pins: ["b03", "맞으면", -0.1], open: ["b03", "열립"], turn: ["b04", "plug turns"] };
  const r = cuesFor({ scene, timing, words, spec });
  assert(r.vo.b03 === 0.4 && r.vo.b04 === 2.4, `vo ${JSON.stringify(r.vo)}`);
  assert(r.cues.pins === 1.05, `pins ${r.cues.pins}`);
  assert(r.cues.open === 1.95, `open ${r.cues.open}`);
  assert(r.source.b03 === "transcribe" && r.source.b04 === "estimate", "sources");
  // "Then the plug turns." = 4+3+4+5 = 16 units over 1.5 s; "plug" starts after 7 units.
  assert(Math.abs(r.cues.turn - (2.4 + (1.5 * 7) / 16)) < 1e-3, `turn ${r.cues.turn}`);
  const stale = cuesFor({ scene, timing, words: { beats: { b03: { ...words.beats.b03, sig: "old" } } }, spec: { pins: ["b03", "맞으면"] } });
  assert(stale.source.b03 === "estimate", "stale sig falls back to estimate");
  let threw = false;
  try { cuesFor({ scene, timing, words, spec: { x: ["b03", "없는 말"] } }); } catch { threw = true; }
  assert(threw, "missing phrase throws");
  const dir = mkdtempSync(join(tmpdir(), "iso-cues-"));
  mkdirSync(join(dir, "narration/ko"), { recursive: true });
  writeFileSync(join(dir, "storyboard.json"), JSON.stringify({ scenes: [scene] }));
  writeFileSync(join(dir, "narration/ko/timing.json"), JSON.stringify(timing));
  writeFileSync(join(dir, "spec.json"), JSON.stringify(spec));
  const out = run(["--video", dir, "--scene", "s03", "--lang", "ko", "--spec", join(dir, "spec.json"), "--vo", "b04=3"]);
  assert(out.vo.b04 === 3 && out.source.b03 === "estimate", `cli ${JSON.stringify(out)}`);
  rmSync(dir, { recursive: true, force: true });
  console.log("cues self-test: ok");
}

function run(argv) {
  const o = {};
  for (let i = 0; i < argv.length; i++) o[argv[i].replace(/^--/, "")] = argv[++i];
  if (!o.video || !o.scene || !o.lang || !o.spec) throw new Error("usage: cues.mjs --video videos/<slug> --scene <id> --lang <code> --spec <cues.spec.json> [--vo b03=0.4,...] [--out cues.json]");
  const scene = JSON.parse(readFileSync(join(o.video, "storyboard.json"), "utf8")).scenes.find((s) => s.id === o.scene);
  if (!scene) throw new Error(`scene ${o.scene} not in storyboard.json`);
  const timing = JSON.parse(readFileSync(join(o.video, "narration", o.lang, "timing.json"), "utf8"));
  const wordsPath = join(o.video, "narration", o.lang, "words.json");
  const words = existsSync(wordsPath) ? JSON.parse(readFileSync(wordsPath, "utf8")) : null;
  const vo = Object.fromEntries((o.vo ?? "").split(",").filter(Boolean).map((p) => { const [b, t] = p.split("="); return [b, Number(t)]; }));
  const result = { lang: o.lang, ...cuesFor({ scene, timing, words, spec: JSON.parse(readFileSync(o.spec, "utf8")), vo }) };
  if (o.out) writeFileSync(o.out, JSON.stringify(result, null, 2) + "\n");
  return result;
}

if (import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    if (process.argv.includes("--self-test")) selfTest();
    else console.log(JSON.stringify(run(process.argv.slice(2))));
  } catch (error) {
    console.error(`cues: ${error.message}`);
    process.exit(1);
  }
}
