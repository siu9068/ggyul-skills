// Presenter-mode check for a built slide-creator deck, in a real browser over file://.
// usage: cd <any dir with playwright installed> && node <skill>/evals/check_presenter.mjs <deck.html> [screenshot-dir]
import { createRequire } from 'node:module';
import path from 'node:path';

const { chromium } = createRequire(path.join(process.cwd(), 'x.js'))('playwright');

const file = path.resolve(process.argv[2]);
const shots = process.argv[3];
const url = 'file://' + file;
const fails = [];
const ok = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) fails.push(msg); };

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 } });
const main = await ctx.newPage();
await main.goto(url + '#1');
await main.waitForTimeout(300);

const info = await main.evaluate(() => {
  const s = [...document.querySelectorAll('.deck > .slide')];
  return {
    n: s.length,
    builds: s.map(x => new Set([...x.querySelectorAll('[data-build]')].map(e => e.dataset.build)).size),
    notes: s.map(x => (x.querySelector('.notes')?.textContent || '').trim()),
    arrows: s.map(x => !!x.querySelector('[marker-end]')),
  };
});

const mainState = () => main.evaluate(() => {
  const all = [...document.querySelectorAll('.deck > .slide')];
  const a = document.querySelector('.slide.is-active');
  return { slide: all.indexOf(a), built: new Set([...a.querySelectorAll('[data-build].is-built')].map(e => e.dataset.build)).size };
});
const popState = p => p.evaluate(() => {
  const q = s => document.querySelector(s);
  const cur = q('.presenter__pane--cur .slide');
  const next = q('.presenter__pane--next .slide');
  const groups = el => el ? new Set([...el.querySelectorAll('[data-build].is-built')].map(e => e.dataset.build)).size : -1;
  return {
    count: q('.presenter__count').textContent,
    step: q('.presenter__step').textContent,
    timer: q('.presenter__timer').textContent,
    notes: q('.presenter__notes').textContent,
    notesPx: parseFloat(getComputedStyle(q('.presenter__notes')).fontSize),
    curBuilt: groups(cur), nextBuilt: groups(next),
    hasCur: !!cur, hasNext: !!next, end: !!q('.presenter__end'),
    curBox: cur ? cur.getBoundingClientRect().width : 0,
    originalDeck: document.querySelectorAll('body > .deck').length,
  };
});
// both windows agree on slide and build step
async function synced(pop, label) {
  let m, p;
  for (let t = 0; t < 20; t++) {
    m = await mainState(); p = await popState(pop);
    const stepN = p.step ? +p.step.match(/클릭 (\d+)/)[1] : 0;
    if (p.count === `${m.slide + 1} / ${info.n}` && stepN === m.built && p.curBuilt === m.built) return ok(true, label + ` (slide ${m.slide + 1}, step ${m.built})`);
    await main.waitForTimeout(100);
  }
  ok(false, label + ` main=${JSON.stringify(m)} presenter=${p.count} ${p.step} curBuilt=${p.curBuilt}`);
}

// 1. P opens the presenter window
let pop;
try {
  [pop] = await Promise.all([ctx.waitForEvent('page', { timeout: 5000 }), main.keyboard.press('p')]);
  await pop.waitForSelector('.presenter', { timeout: 5000 });
} catch (err) {
  ok(false, 'P opens a presenter window');
  await browser.close();
  console.log('\n1 FAIL');
  process.exit(1);
}
await pop.waitForTimeout(300);
ok(pop.url().includes('?presenter'), 'P opens the same file with ?presenter: ' + pop.url());
let s = await popState(pop);
ok(s.hasCur && s.hasNext && s.curBox > 200, 'current and next slide previews render');
ok(/^\d\d:\d\d$/.test(s.timer), 'elapsed timer shows mm:ss: ' + s.timer);
ok(s.notes === (info.notes[0] || '이 장에는 노트가 없습니다.'), 'notes of slide 1 shown');
ok(s.notesPx >= 28, 'notes are large: ' + s.notesPx + 'px');
ok(s.originalDeck === 0, 'presenter window removed the live deck (marker ids stay unique)');
await synced(pop, 'synced after open');
if (shots) await pop.screenshot({ path: path.join(shots, 'presenter-1.png') });

// 2. either window drives the other
await main.keyboard.press('ArrowRight');
await synced(pop, 'main -> presenter');
await pop.keyboard.press('ArrowRight');
await synced(pop, 'presenter -> main');

// 2b. up/down scroll a long script in the presenter window and leave the slide alone
await pop.evaluate(() => { document.querySelector('.presenter__notes').textContent += '\n줄'.repeat(80); });
const before = await mainState();
const notesTop = () => pop.evaluate(() => document.querySelector('.presenter__notes').scrollTop);
await pop.keyboard.press('ArrowDown');
await pop.waitForTimeout(600);
const down = await notesTop();
await pop.keyboard.press('ArrowUp');
await pop.waitForTimeout(600);
const up = await notesTop();
ok(down > 0 && up < down, `down/up scroll the notes (${down}px, then ${up}px)`);
ok((await mainState()).slide === before.slide, 'down/up do not change the slide');

// 3. click builds travel too
const k = info.builds.findIndex(b => b >= 2);
if (k >= 0) {
  await main.keyboard.press('Home');
  await main.evaluate(i => { location.hash = '#' + (i + 1); }, k);
  await synced(pop, 'hash jump to build slide ' + (k + 1));
  await pop.keyboard.press('ArrowRight');
  await pop.keyboard.press('ArrowRight');
  await synced(pop, 'two build steps from presenter');
  ok((await mainState()).built === 2, 'main shows 2 build steps');
  await main.keyboard.press('ArrowLeft');
  await synced(pop, 'build step back from main');
  s = await popState(pop);
  if (k + 1 < info.n) ok(s.nextBuilt === info.builds[k + 1], `next preview is fully built (${s.nextBuilt}/${info.builds[k + 1]})`);
  if (shots) await pop.screenshot({ path: path.join(shots, 'presenter-build.png') });

  // 4. reloads keep the two windows paired
  await pop.reload();
  await pop.waitForSelector('.presenter');
  await synced(pop, 'presenter reload asks the deck for slide and step');
  await main.reload();
  await main.waitForTimeout(300);
  await pop.keyboard.press('ArrowRight');
  await synced(pop, 'deck reload: presenter move re-pairs');
  await main.keyboard.press('ArrowRight');
  await synced(pop, 'deck reload: deck move reaches presenter');
}

// 3b. a click scrolls the script to that step's (클릭) line, not back to the top
const c = info.notes.findIndex((t, i) => info.builds[i] >= 2 && (t.match(/^[ \t]*\(클릭\)[ \t]*$/gm) || []).length >= info.builds[i]);
if (c >= 0) {
  await main.evaluate(i => { location.hash = '#' + (i + 1); }, c);
  await synced(pop, 'jump to slide with (클릭) lines ' + (c + 1));
  for (let t = 0; t < info.builds[c]; t++) await pop.keyboard.press('ArrowRight');
  await synced(pop, 'last build step from presenter');
  await pop.waitForTimeout(800);
  const v = await pop.evaluate(n => {
    const box = document.querySelector('.presenter__notes');
    const cue = box.querySelectorAll('.presenter__cue')[n - 1];
    return { y: cue ? cue.getBoundingClientRect().top - box.getBoundingClientRect().top : null, h: box.clientHeight };
  }, info.builds[c]);
  ok(v.y !== null && v.y >= 0 && v.y < v.h, `notes follow the clicks: last (클릭) line in view (${v.y}px of ${v.h}px)`);
}

// 5. arrowheads in previews
const d = info.arrows.findIndex(Boolean);
if (d >= 0) {
  await main.evaluate(i => { location.hash = '#' + (i + 1); }, d);
  await synced(pop, 'jump to diagram slide ' + (d + 1));
  const arrows = await pop.evaluate(() => {
    const paths = [...document.querySelectorAll('.presenter__pane--cur [marker-end]')];
    return paths.length && paths.every(p => {
      const id = p.getAttribute('marker-end').match(/#([^)]+)/)[1];
      const m = document.getElementById(id);
      return m && m.closest('.presenter') && getComputedStyle(m.closest('.slide')).visibility === 'visible';
    });
  });
  ok(arrows, 'diagram arrowheads resolve to a visible marker');
  if (shots) await pop.screenshot({ path: path.join(shots, 'presenter-diagram.png') });
}

// 6. last slide, and P again reuses the window
await main.keyboard.press('End');
await synced(pop, 'End');
ok((await popState(pop)).end, 'next pane says last slide');
const pages = ctx.pages().length;
await main.keyboard.press('p');
await main.waitForTimeout(300);
ok(ctx.pages().length === pages, 'P again reuses the open presenter window');

// 7. the audience window is unchanged
ok(await main.evaluate(() => !document.querySelector('.presenter')), 'deck window has no presenter UI');
const chk = await ctx.newPage();
await chk.goto(url + '?check');
await chk.waitForFunction(() => Array.isArray(window.__deckCheck), null, { timeout: 5000 }).then(() => ok(true, '?check still runs'), () => ok(false, '?check still runs'));

await browser.close();
console.log(fails.length ? `\n${fails.length} FAIL` : '\nALL PASS');
process.exit(fails.length ? 1 : 0);
