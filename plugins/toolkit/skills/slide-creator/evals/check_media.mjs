// Media and motion check for a built slide-creator deck, in a real browser over file://.
// usage: cd <any dir with playwright installed> && node <skill>/evals/check_media.mjs <deck.html> [--logo] [--icons=Gmail,Notion]
//   --logo           every content slide must show the company logo in its footer
//   --icons=a,b      logos whose alt text names these must be present, and every logo row must lie on one line
// Always checked: videos are files inside the deck folder, clicking a video does not advance the slide,
// and at least 70% of content slides carry an entrance motion or click build.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const { chromium } = createRequire(path.join(process.cwd(), 'x.js'))('playwright');

const file = path.resolve(process.argv[2]);
const flags = process.argv.slice(3);
const wantLogo = flags.includes('--logo');
const wantIcons = (flags.find(f => f.startsWith('--icons=')) || '').slice(8).split(',').filter(Boolean);
const fails = [];
const ok = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) fails.push(msg); };

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1600, height: 900 } })).newPage();
await page.goto('file://' + file + '#1');
await page.waitForTimeout(400);

const info = await page.evaluate(() => {
  const plain = ['slide--cover', 'slide--section', 'slide--statement', 'slide--closing'];
  const slides = [...document.querySelectorAll('.deck > .slide')];
  return slides.map((s, i) => ({
    i,
    content: !plain.some(c => s.classList.contains(c)),
    moving: !!s.querySelector('[data-motion], [data-build]') || !!s.querySelector('.dg-pulse'),
    logo: !!s.querySelector('.slide__foot img'),
    foot: !!s.querySelector('.slide__foot'),
    videos: [...s.querySelectorAll('video')].map(v => v.getAttribute('src') || (v.querySelector('source') || {}).src || ''),
    icons: [...s.querySelectorAll('.icons')].map(row => {
      const tops = [...row.querySelectorAll('img')].map(im => Math.round(im.getBoundingClientRect().top));
      return { n: tops.length, oneLine: tops.length < 2 || Math.max(...tops) - Math.min(...tops) < 4 };
    }),
    alts: [...s.querySelectorAll('img')].map(im => im.alt),
  }));
});

const content = info.filter(s => s.content);
const moving = content.filter(s => s.moving).length;
ok(content.length && moving / content.length >= 0.7, `entrance motion on ${moving}/${content.length} content slides (need 70%)`);

if (wantLogo) {
  const footed = content.filter(s => s.foot);
  const missing = footed.filter(s => !s.logo).map(s => s.i + 1);
  ok(footed.length && !missing.length, 'company logo in every content footer' + (missing.length ? `; missing on ${missing.join(', ')}` : ''));
}

const videos = info.flatMap(s => s.videos.map(src => ({ slide: s.i, src })));
for (const v of videos) {
  const inside = v.src && !v.src.startsWith('../') && !path.isAbsolute(v.src) && !/^https?:/.test(v.src);
  ok(inside && fs.existsSync(path.join(path.dirname(file), decodeURIComponent(v.src))), `video ${v.src} is a file inside the deck folder`);
}
if (videos.length) {
  const k = videos[0].slide;
  await page.evaluate(i => { location.hash = '#' + (i + 1); }, k);
  await page.waitForTimeout(600);
  const before = await page.evaluate(() => [...document.querySelectorAll('.deck > .slide')].indexOf(document.querySelector('.slide.is-active')));
  await page.locator('.slide.is-active video').first().click({ position: { x: 40, y: 40 } });
  await page.waitForTimeout(400);
  const after = await page.evaluate(() => [...document.querySelectorAll('.deck > .slide')].indexOf(document.querySelector('.slide.is-active')));
  ok(before === k && after === k, `clicking the video on slide ${k + 1} keeps the slide (${before + 1} -> ${after + 1})`);
}

if (wantIcons.length) {
  const alts = info.flatMap(s => s.alts).join(' | ').toLowerCase();
  for (const name of wantIcons) ok(alts.includes(name.toLowerCase()), `logo for ${name} is in the deck`);
  const rows = info.flatMap(s => s.icons.map(r => ({ ...r, slide: s.i + 1 }))).filter(r => r.n >= 2);
  ok(rows.length > 0, `at least one row of logos (.icons with 2+ images): ${rows.length}`);
  const broken = rows.filter(r => !r.oneLine).map(r => r.slide);
  ok(!broken.length, 'logo rows lie on one line' + (broken.length ? `; stacked on slide ${broken.join(', ')}` : ''));
}

await browser.close();
console.log(fails.length ? `\n${fails.length} FAIL` : '\nALL PASS');
process.exit(fails.length ? 1 : 0);
