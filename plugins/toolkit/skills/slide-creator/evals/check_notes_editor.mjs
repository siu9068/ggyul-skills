// Notes editing check for a slide-creator deck folder: 수정하기 and 저장 in the presenter window (P),
// in a real browser over file://. Works on a temp copy of a built deck folder. The native folder picker
// cannot be automated, so showDirectoryPicker is replaced by a handle that reads and writes the copy on disk.
// usage: cd <any dir with playwright installed> && node <skill>/evals/check_notes_editor.mjs <deck-dir> [screenshot-dir]
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(path.join(process.cwd(), 'x.js'))('playwright');
const BUILD = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'build_deck.py');
const src = path.resolve(process.argv[2]);
const shots = process.argv[3];
const deck = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'notes-')), path.basename(src));
fs.cpSync(src, deck, { recursive: true });
const name = path.basename(deck);
const builtFile = path.join(deck, name + '.html');
// a stand-in for the complete.sh copy; the deck is edited from it, so saving must reach both files
const completeFile = path.join(deck, name + '-완성본.html');
fs.copyFileSync(builtFile, completeFile);

const fails = [];
const ok = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) fails.push(msg); };
const NOTES = /<aside\b[^>]*class="notes"[^>]*>([\s\S]*?)<\/aside>/;
const unesc = s => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const files = fs.readdirSync(path.join(deck, 'slides')).filter(f => f.endsWith('.html')).sort();
const before = Object.fromEntries(files.map(f => [f, fs.readFileSync(path.join(deck, 'slides', f), 'utf8')]));
const notesOf = f => { const m = fs.readFileSync(path.join(deck, 'slides', f), 'utf8').match(NOTES); return m ? unesc(m[1]).trim() : null; };

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
await ctx.exposeFunction('__fs', (op, p, text) => {
  const full = path.join(deck, p);
  if (op === 'isdir') return fs.existsSync(full) && fs.statSync(full).isDirectory();
  if (op === 'isfile') return fs.existsSync(full) && fs.statSync(full).isFile();
  if (op === 'read') return fs.readFileSync(full, 'utf8');
  if (op === 'write') { fs.writeFileSync(full, text); return true; }
});
await ctx.addInitScript(() => {
  const nf = () => new DOMException('not found', 'NotFoundError');
  const file = p => ({
    getFile: async () => ({ text: async () => window.__fs('read', p) }),
    createWritable: async () => { let buf = ''; return { write: async t => { buf += t; }, close: async () => window.__fs('write', p, buf) }; },
  });
  const dir = base => ({
    getDirectoryHandle: async n => { if (!(await window.__fs('isdir', base + n))) throw nf(); return dir(base + n + '/'); },
    getFileHandle: async n => { if (!(await window.__fs('isfile', base + n))) throw nf(); return file(base + n); },
  });
  window.showDirectoryPicker = async () => dir('');
});

// 1. P (in the 완성본) opens the presenter window; 수정하기 turns the script into a textarea with the current notes
const main = await ctx.newPage();
await main.goto('file://' + completeFile + '#1');
await main.waitForTimeout(300);
const [page] = await Promise.all([ctx.waitForEvent('page'), main.keyboard.press('p')]);
await page.waitForSelector('.presenter');
await page.waitForTimeout(300);
ok(await page.isDisabled('.presenter__save'), '저장 is disabled before any edit');
await page.click('.presenter__edit');
const area = page.locator('textarea.presenter__area');
ok(await area.isVisible(), '수정하기 shows the script textarea');
ok(await area.inputValue() === (notesOf(files[0]) ?? ''), 'textarea starts with the current notes of slide 1');
ok(await page.textContent('.presenter__edit') === '수정 끝내기', 'the button now reads 수정 끝내기');
const mainSlide = () => main.evaluate(() => [...document.querySelectorAll('.deck > .slide')].indexOf(document.querySelector('.slide.is-active')));
const goTo = async i => { await main.evaluate(n => { location.hash = '#' + (n + 1); }, i); await page.waitForFunction(n => document.querySelector('.presenter__count').textContent.startsWith((n + 1) + ' /'), i); };

// 2. edit two slides (one without notes when the deck has one); typing keys must reach the textarea, not move slides
const a = Math.max(files.findIndex(f => notesOf(f)), 0);
const empty = files.findIndex(f => !notesOf(f));
const b = empty >= 0 ? empty : (a === 0 ? 1 : 0);
const typed = '첫 줄 <강조> & 기호\n둘째 줄';
await goTo(a);
ok(await area.inputValue() === (notesOf(files[a]) ?? ''), 'a slide change while editing loads that slide\'s notes');
await area.fill(typed);
ok(!(await page.isDisabled('.presenter__save')), '저장 turns on after an edit');
await goTo(b);
await area.click();
await page.keyboard.press('ControlOrMeta+a');
await page.keyboard.type('ab cd');
await page.keyboard.press('Backspace');
await page.keyboard.press('Enter');
await page.keyboard.type('다음 줄');
ok(await area.inputValue() === 'ab c\n다음 줄', 'space, Backspace and Enter type into the textarea');
ok(await mainSlide() === b, 'typing does not move the slides');
await goTo(a);
ok(await area.inputValue() === typed, 'unsaved edits survive moving between slides');
await page.keyboard.press('ControlOrMeta+s');
await page.waitForFunction(() => /저장했습니다|저장하지|찾지/.test(document.querySelector('.presenter__hint').textContent), null, { timeout: 5000 });
const status = await page.textContent('.presenter__hint');
ok(status.startsWith('저장했습니다'), 'Cmd+S saves: ' + status);
ok(!(await area.isVisible()) && (await page.textContent('div.presenter__notes')).startsWith('첫 줄 <강조>'), 'after saving the script view shows the new notes');
ok(await page.isDisabled('.presenter__save'), '저장 is disabled again after saving');
if (shots) await page.screenshot({ path: path.join(shots, 'notes-editor.png') });

// 3. sources: only the two edited files changed, notes escaped and round-trip
const edited = new Set([files[a], files[b]]);
ok(notesOf(files[a]) === typed, 'edited notes written to slides/' + files[a]);
ok(notesOf(files[b]) === 'ab c\n다음 줄', (empty >= 0 ? 'new notes inserted into' : 'notes replaced in') + ' slides/' + files[b]);
ok(files.every(f => edited.has(f) || fs.readFileSync(path.join(deck, 'slides', f), 'utf8') === before[f]), 'untouched slide files are byte-identical');

// 4. the built deck and its 완성본 show the new notes without a rebuild, and a rebuild keeps them
const deckNotes = async (file = builtFile) => {
  const p = await ctx.newPage();
  await p.goto('file://' + file + '#1');
  const n = await p.$$eval('.deck > .slide', ss => ss.map(s => (s.querySelector('.notes')?.textContent || '').trim()));
  await p.close();
  return n;
};
const expected = files.map(f => notesOf(f) ?? '');
let live = await deckNotes();
ok(JSON.stringify(live) === JSON.stringify(expected), 'built deck has the new notes without a rebuild');
ok(JSON.stringify(await deckNotes(completeFile)) === JSON.stringify(expected), 'the open 완성본 has the new notes too');
execFileSync('python3', [BUILD, deck], { stdio: 'pipe' });
live = await deckNotes();
ok(JSON.stringify(live) === JSON.stringify(expected), 'rebuild from sources keeps the same notes');

// 5. saving again with nothing changed does not write
await page.reload();
await page.waitForSelector('.presenter');
await page.keyboard.press('ControlOrMeta+s');
ok((await page.textContent('.presenter__hint')) === '바뀐 대본이 없습니다', 'save with no edits writes nothing');

await browser.close();
fs.rmSync(path.dirname(deck), { recursive: true, force: true });
console.log(fails.length ? `\n${fails.length} FAIL` : '\nALL PASS');
process.exit(fails.length ? 1 : 0);
