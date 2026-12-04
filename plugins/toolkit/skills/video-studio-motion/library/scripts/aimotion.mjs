#!/usr/bin/env node
// aimotion.mjs — find techniques in the aimotion demos inside this skill and print their notes and source.
// Reads only the files of this skill (index.json, demos/); no network.
//   search <words…> [--limit N] [--exclude id,id] [--all]
//                                   demos ranked by how many words (Korean or English) match title, tech, keywords,
//                                   key points, libraries, group, scene; --exclude drops demos by id or number;
//                                   demos that cannot run in a headless seekable render are hidden unless --all
//   list                            every demo, by group
//   show <id> [--notes | --code]    the demo's NOTES.md and source as text (or one of the two)
//   path <id>                       the demo's folder and files (open them, poster.jpg and sheet.jpg directly)
//   common                          the shared code every demo loads (demos/_lib)
//   --self-test                     check search against this index
// <id> is the folder name (03-coral-growth) or just its number (3).
import assert from 'node:assert';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SKILL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DEMOS = path.join(SKILL, 'demos');
const [cmd, ...rest] = process.argv.slice(2);
const flags = new Set(rest.filter((a) => a.startsWith('--')));
const args = rest.filter((a, i) => !a.startsWith('--') && !['--limit', '--exclude'].includes(rest[i - 1]));
const opt = (name) => (rest.includes(name) ? rest[rest.indexOf(name) + 1] : undefined);

const die = (msg) => { console.error(msg); process.exit(1); };
const index = () => JSON.parse(fs.readFileSync(path.join(SKILL, 'index.json'), 'utf8'));
const read = (f) => fs.readFileSync(f, 'utf8');
const isDemo = (d, id) => d.id === id || (/^\d+$/.test(id) && d.number === Number(id));
const needDemo = () => {
  const id = args[0];
  if (!id) die('demo id가 필요하다 (예: 03-coral-growth 또는 3)');
  const d = index().demos.find((x) => isDemo(x, id));
  if (!d) die(`없다: ${id} — id는 \`node ${path.basename(process.argv[1])} search …\`나 \`list\`로 찾는다`);
  return d;
};
const line = (d) => `${d.id}  ${d.title} — ${d.tech}${d.unusable ? `  [영상 불가: ${d.unusable}]` : ''}`;
const dump = (name, body) => `======== ${name} (${body.split('\n').length - (body.endsWith('\n') ? 1 : 0)}줄) ========\n${body.replace(/\n?$/, '\n')}`;

// An ASCII word matches the start of a token, so "ink" does not hit "link". Other words (Korean) match anywhere.
const hit = (text, w) => (/^[a-z0-9]+$/.test(w) ? text.split(/[^a-z0-9]+/).some((tok) => tok.startsWith(w)) : text.includes(w));
const hash = (s) => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.codePointAt(0), 16777619); return h >>> 0; };
// Rank: demos matching more of the words first, then the weighted field score, then a hash of query + id
// (a tie broken by number would hand every video the same low-numbered demos).
const find = (words, { exclude = [], all = false } = {}) => {
  const fields = (d) => [[d.title, 3], [d.tech, 3], [d.keywords.join(' '), 3], [d.points.join(' '), 2], [d.libraries.join(' '), 2], [d.id, 2], [d.group, 1], [d.scene, 1]]
    .map(([text, k]) => [String(text).toLowerCase(), k]);
  const rows = index().demos.filter((d) => !exclude.some((id) => isDemo(d, id))).map((d) => {
    const per = words.map((w) => fields(d).reduce((a, [text, k]) => a + (hit(text, w) ? k : 0), 0));
    return { d, matched: per.filter(Boolean).length, score: per.reduce((a, b) => a + b, 0), tie: hash(`${words.join(' ')}|${d.id}`) };
  }).filter((x) => x.matched).sort((a, b) => b.matched - a.matched || b.score - a.score || a.tie - b.tie);
  return { shown: rows.filter((x) => all || !x.d.unusable).map((x) => x.d), hidden: all ? 0 : rows.filter((x) => x.d.unusable).length };
};

const commands = {
  search() {
    const words = args.flatMap((w) => w.toLowerCase().split(/\s+/)).filter(Boolean);
    if (!words.length) die('찾을 말이 필요하다 (예: search 잉크 번짐)');
    const limit = Number(opt('--limit')) || 8;
    const { shown, hidden } = find(words, { exclude: (opt('--exclude') || '').split(',').filter(Boolean), all: flags.has('--all') });
    const note = hidden ? `헤드리스 영상에 못 쓰는 데모 ${hidden}편은 숨겼다 (--all로 본다).` : '';
    if (!shown.length) die(`"${args.join(' ')}"에 맞는 데모가 없다. 다른 말로 찾거나 list로 전체를 본다.${note && ` ${note}`}`);
    for (const d of shown.slice(0, limit)) {
      console.log(`\n${line(d)}\n  분류: ${d.group}`);
      if (d.scene) console.log(`  데모 장면(예시, 옮기지 않음): ${d.scene}`);
      if (d.points.length) console.log(`  배울 점: ${d.points.join(' · ')}`);
      console.log(`  라이브러리: ${d.libraries.join(', ') || '없음 (브라우저 기능만)'}`);
      for (const c of d.cautions) console.log(`  영상: ${c}`);
      console.log(`  폴더: ${path.join(DEMOS, d.id)}`);
      if (d.poster) console.log(`  그림: ${path.join(DEMOS, d.id, 'out', 'poster.jpg')}`);
    }
    if (note) console.log(`\n${note}`);
    console.log(`\n"데모 장면"은 기법을 보여 준 예다. 영상에는 기술만 옮기고, 장면은 영상의 대본으로 새로 짓는다.`);
    console.log(`다음: node ${path.basename(process.argv[1])} show <id> --notes`);
  },
  list() {
    const { demos, groups, principle } = index();
    console.log(`# 가장 중요한 규칙: ${principle}`);
    for (const g of groups) {
      console.log(`\n## ${g.name} — ${g.description}`);
      for (const d of demos.filter((x) => x.group === g.name)) console.log(line(d));
    }
  },
  show() {
    const d = needDemo();
    const dir = path.join(DEMOS, d.id);
    const out = [`# ${line(d)}`, `# 가장 중요한 규칙: ${index().principle}`,
      '# 노트의 "화면"은 이 데모가 그린 것이다. 기법을 보여 준 예일 뿐, 영상에 옮기지 않는다.',
      `# 폴더: ${dir} (공통 코드 ../_lib/: ${path.join(DEMOS, '_lib')})`, ''];
    const both = !flags.has('--notes') && !flags.has('--code');
    if (both || flags.has('--notes')) out.push(dump('NOTES.md', read(path.join(dir, 'NOTES.md'))));
    if (both || flags.has('--code')) for (const f of d.files) out.push(dump(f, read(path.join(dir, f))));
    process.stdout.write(out.join('\n'));
  },
  path() {
    const d = needDemo();
    const dir = path.join(DEMOS, d.id);
    console.log(dir);
    for (const f of ['NOTES.md', ...d.files, ...(d.poster ? ['out/poster.jpg'] : []), ...(d.sheet ? ['out/sheet.jpg'] : [])]) console.log(`  ${f}`);
    console.log(`# 가장 중요한 규칙: ${index().principle}`);
  },
  common() {
    const lib = path.join(DEMOS, '_lib');
    const files = fs.readdirSync(lib).filter((f) => /\.(m?js|css)$/.test(f)).sort((a, b) => /\.css$/.test(a) - /\.css$/.test(b) || a.localeCompare(b));
    process.stdout.write([`# aimotion 공통 코드 (${lib})`, '# 모든 데모가 ../_lib/에서 부르는 파일이다.', '', ...files.map((f) => dump(`_lib/${f}`, read(path.join(lib, f))))].join('\n'));
  },
  '--self-test'() {
    const ids = (q, o) => find(q.split(' '), o).shown.map((d) => d.id);
    assert(ids('ink').slice(0, 5).includes('01-svg-ink'), 'ink: 01-svg-ink in the top 5');
    assert(ids('잉크 번짐').includes('01-svg-ink'), '잉크 번짐: 01-svg-ink');
    for (const q of ['background', 'chart']) assert(ids(q).length >= 3, `${q}: at least 3 hits`);
    assert(ids('impact').includes('89-impact-kit') && !ids('impact', { exclude: ['89'] }).includes('89-impact-kit'), '--exclude 89');
    assert(ids('webgpu', { all: true }).includes('28-webgpu-particles') && !ids('webgpu').includes('28-webgpu-particles'), 'unusable hidden without --all');
    const bg = ids('background').map((id) => parseInt(id, 10));
    assert(bg.some((n, i) => i && n < bg[i - 1]), 'ties are not broken by demo number');
    assert(index().demos.every((d) => d.keywords.length >= 8), 'every demo has keywords');
    console.log('self-test ok: 8 checks');
  },
};

if (!commands[cmd]) {
  console.log(read(fileURLToPath(import.meta.url)).split('\n').slice(1, 13).map((l) => l.replace(/^\/\/ ?/, '')).join('\n'));
  process.exit(cmd ? 1 : 0);
}
commands[cmd]();
