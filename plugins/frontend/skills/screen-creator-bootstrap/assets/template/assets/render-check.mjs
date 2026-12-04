#!/usr/bin/env node
// render-check.mjs — the §6.0 render tool. Headless render, screenshot, forced interaction state, and
// in-page eval with NO dependencies: it drives the Chrome / Chromium / Edge already installed on this
// machine over the DevTools protocol through a pipe (`--remote-debugging-pipe`, Node ≥ 18, no browser
// library). R1/R2 point it at the running app, R3 at a file:// harness. One run = one URL, any number
// of widths, one interaction state.
//
//   node render-check.mjs <url | file.html> [options]
//     --width 1280,375       viewport widths, comma-separated            (default 1280,375)
//                            below 768 the render is a phone: mobile viewport, touch, (hover: none)
//     --height 800           viewport height                             (default 800)
//     --scale 1              deviceScaleFactor; 3 re-checks a 1–2px delta (default 1)
//     --scheme light|dark    prefers-color-scheme, pinned so the host OS theme never leaks in (default light)
//     --out render.png       screenshot path; several widths → render-1280.png, render-375.png
//     --full                 capture the whole page, not only the viewport (long lists, narrow width)
//     --eval <file | expr>   evaluate in the page and print the result as JSON, per width
//                            (e.g. --eval /tmp/measure-<screen>.js — a copy of measure-alignment.js
//                            with its `targets` edited for this screen; never the shipped file)
//     --wait-for <sel>       wait until the selector exists before capturing — the loaded state, not
//                            the skeleton (fails at --timeout if it never appears)
//     --hover <sel>          pointer onto the element                      (:hover)
//     --press <sel>          mousedown on the element and HOLD, no release (:active)
//     --focus <sel>          focus through the keyboard path               (:focus-visible)
//     --disable <sel>        set the disabled attribute before capturing
//     --cookie name=value    cookie for the page origin, repeatable — an R1 behind a session gate
//     --insecure             accept a self-signed certificate (a local https dev server). Off by
//                            default so a --cookie is never sent to a host the browser cannot verify
//     --wait 500             ms to settle after load / --wait-for (fonts, transitions)
//     --timeout 30000        cap on every browser command and on navigation, ms
//     --chrome <path>        browser binary (else $CHROME_PATH, then the usual install locations)
//     --selftest             render built-in pages and assert screenshot, eval, states and errors work
//
// stdout: one JSON line per width — { url, width, height, scale, scheme, mobile, screenshot, eval,
// state, errors }. With several widths the screenshot is suffixed: render-1280.png, render-375.png.
// `errors` collects page exceptions, console.error output, failed resource loads and HTTP 4xx/5xx; a
// non-empty list is a finding. It cannot see a wrong asset path behind a dev server's SPA fallback,
// which answers 200 index.html. `state.focusVisible` says whether the focused element matches
// :focus-visible. Exit 1 with a `render-check:` line on stderr for anything that stops the render — an
// unreachable URL, a selector that matches nothing, a browser that is not there — and a failure carries
// whatever the page had already reported, which is usually the reason it failed.
//
// ponytail: raw DevTools protocol, one interaction state per run, --cookie as the only auth path.
// Upgrade to the project's own E2E tooling when a screen needs a scripted login or a multi-step
// interaction to reach its state.

import { spawn, execFileSync } from 'node:child_process';
import { accessSync, constants, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { basename, dirname, extname, join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

// ---------------------------------------------------------------- args
const VALUE_FLAGS = new Set(['width', 'height', 'scale', 'scheme', 'out', 'eval', 'wait-for', 'hover', 'press', 'focus', 'disable', 'cookie', 'wait', 'timeout', 'chrome']);
function parseArgs(argv) {
  const o = { cookie: [], width: '1280,375', height: '800', scale: '1', scheme: 'light', wait: '500', timeout: '30000' };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--full' || a === '--selftest' || a === '--insecure') { o[a.slice(2)] = true; continue; }
    if (a.startsWith('--')) {
      const k = a.slice(2);
      if (!VALUE_FLAGS.has(k)) throw new Error(`unknown flag ${a}`);
      const v = argv[++i];
      if (v === undefined) throw new Error(`${a} needs a value`);
      if (k === 'cookie') o.cookie.push(v); else o[k] = v;
      continue;
    }
    if (o.url) throw new Error(`unexpected argument ${a}`);
    o.url = a;
  }
  return o;
}
const num = (k, v, min) => { const n = Number(v); if (!Number.isFinite(n) || n < min) throw new Error(`--${k} needs a number ≥ ${min}, got ${v}`); return n; };

function toUrl(s) {
  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(s) || s.startsWith('about:') || s.startsWith('data:')) return s;
  const [, path, tail] = /^([^#?]*)(.*)$/s.exec(s); // a bare ./harness.html#/route keeps its fragment
  return pathToFileURL(resolve(path)).href + tail;
}

// ---------------------------------------------------------------- browser
function findChrome(explicit) {
  const tryPath = (p) => (p && existsSync(p) ? p : null);
  const ls = (d) => { try { return readdirSync(d); } catch { return []; } };
  const fromPath = (name) => { try { return execFileSync(process.platform === 'win32' ? 'where' : 'which', [name], { stdio: ['ignore', 'pipe', 'ignore'] }).toString().split(/\r?\n/)[0].trim() || null; } catch { return null; } };
  const playwrightCache = () => {
    // (ls is shared with the explicit-path check above)
    const root = process.platform === 'darwin' ? join(homedir(), 'Library/Caches/ms-playwright')
      : process.platform === 'win32' ? join(process.env.LOCALAPPDATA ?? '', 'ms-playwright')
      : join(process.env.XDG_CACHE_HOME ?? join(homedir(), '.cache'), 'ms-playwright');
    if (!existsSync(root)) return null;
    for (const build of ls(root).filter((n) => n.startsWith('chromium')).sort().reverse()) {
      for (const plat of ls(join(root, build)).filter((n) => n.startsWith('chrome-'))) {
        const dir = join(root, build, plat);
        if (process.platform === 'darwin') {
          for (const app of ls(dir).filter((n) => n.endsWith('.app'))) {
            const bin = ls(join(dir, app, 'Contents/MacOS'))[0];
            if (bin) return join(dir, app, 'Contents/MacOS', bin);
          }
        } else {
          const p = tryPath(join(dir, process.platform === 'win32' ? 'chrome.exe' : 'chrome')); if (p) return p;
        }
      }
    }
    return null;
  };
  const explicitBin = (label, p) => {
    if (!p) return null;
    if (!existsSync(p)) throw new Error(`${label} ${p} does not exist`);
    if (statSync(p).isDirectory()) {
      const inside = p.endsWith('.app') ? ls(join(p, 'Contents/MacOS'))[0] : null; // the macOS bundle, not the binary
      if (inside) return join(p, 'Contents/MacOS', inside);
      throw new Error(`${label} ${p} is a directory — point at the browser binary inside it`);
    }
    try { accessSync(p, constants.X_OK); } catch { throw new Error(`${label} ${p} is not executable`); }
    return p;
  };
  const pinned = explicitBin('--chrome', explicit) ?? explicitBin('$CHROME_PATH', process.env.CHROME_PATH);
  const candidates = process.platform === 'darwin' ? [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
  ] : process.platform === 'win32' ? [
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
    join(process.env.LOCALAPPDATA ?? '', 'Google\\Chrome\\Application\\chrome.exe'),
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  ] : ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'brave-browser'].map(fromPath);
  const found = pinned || candidates.map(tryPath).find(Boolean) || playwrightCache();
  if (!found) throw new Error('no browser found — install Chrome/Chromium/Edge, or pass --chrome <path> / $CHROME_PATH. Without one the render ladder stops at R4; say so in the report.');
  return found;
}

let active = null; // the running browser, so a SIGINT/SIGTERM can still remove its profile
async function launch(bin, insecure) {
  const profile = mkdtempSync(join(tmpdir(), 'render-check-'));
  const proc = spawn(bin, [
    '--headless=new', '--remote-debugging-pipe', `--user-data-dir=${profile}`,
    ...(insecure ? ['--ignore-certificate-errors'] : []),
    '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--disable-gpu',
    '--disable-extensions', '--disable-background-networking', 'about:blank',
  ], { stdio: ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] });
  // Cleanup never throws and never runs before the browser is gone — Chrome rewrites its profile on
  // shutdown, so deleting early leaks a directory per run (or fails the run with ENOTEMPTY).
  const close = () => new Promise((done) => {
    const rm = () => { try { rmSync(profile, { recursive: true, force: true, maxRetries: 3 }); } catch {} done(); };
    if (proc.exitCode !== null || proc.signalCode) return rm();
    proc.once('exit', rm);
    try { proc.kill(); } catch { return rm(); }
    setTimeout(() => { try { proc.kill('SIGKILL'); } catch {} }, 2000).unref();
  });
  try {
    await new Promise((res, rej) => {
      proc.once('spawn', res);
      proc.once('error', (e) => rej(new Error(`cannot start browser ${bin}: ${e.message}`)));
    });
  } catch (e) { await close(); throw e; }
  active = { proc, close };
  return active;
}

// DevTools protocol over the pipe: fd 3 carries our commands, fd 4 the replies and events, each a JSON
// text ended by NUL. No size cap, no port, and the browser exits by itself when our end closes — so a
// killed node never leaves a headless Chrome behind.
class CDP {
  constructor(proc, timeout) {
    this.out = proc.stdio[3]; this.timeout = timeout;
    this.seq = 0; this.pending = new Map(); this.listeners = new Set();
    let buf = '';
    proc.stdio[4].setEncoding('utf8');
    proc.stdio[4].on('data', (chunk) => {
      buf += chunk;
      let i;
      while ((i = buf.indexOf('\0')) >= 0) { const m = JSON.parse(buf.slice(0, i)); buf = buf.slice(i + 1); this.dispatch(m); }
    });
    const dead = (why) => () => this.fail(new Error(why));
    proc.stdio[4].on('end', dead('the browser closed the DevTools pipe'));
    proc.stdio[4].on('error', dead('the DevTools pipe failed'));
    this.out.on('error', () => {});
    proc.once('exit', (code, sig) => this.fail(new Error(`the browser exited (${sig ?? code}) mid-render`)));
  }
  fail(err) { this.dead ??= err; for (const p of this.pending.values()) { clearTimeout(p.t); p.reject(err); } this.pending.clear(); }
  dispatch(m) {
    if (m.id) {
      const p = this.pending.get(m.id); if (!p) return;
      this.pending.delete(m.id); clearTimeout(p.t);
      m.error ? p.reject(new Error(`${p.method}: ${m.error.message}`)) : p.resolve(m.result);
    } else for (const l of this.listeners) l(m);
  }
  send(method, params = {}, sessionId) {
    if (this.dead) return Promise.reject(this.dead); // no point waiting out --timeout on a dead pipe
    const id = ++this.seq;
    return new Promise((resolve, reject) => {
      const t = setTimeout(() => { this.pending.delete(id); reject(new Error(`${method}: no reply within ${this.timeout}ms`)); }, this.timeout);
      this.pending.set(id, { resolve, reject, method, t });
      this.out.write(JSON.stringify({ id, method, params, sessionId }) + '\0');
    });
  }
  waitFor(method, sessionId, ms) {
    return new Promise((res, rej) => {
      const t = setTimeout(() => { this.listeners.delete(l); rej(new Error(`timed out after ${ms}ms waiting for ${method}`)); }, ms);
      const l = (m) => { if (m.method === method && m.sessionId === sessionId) { clearTimeout(t); this.listeners.delete(l); res(m.params); } };
      this.listeners.add(l);
    });
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// console.error('%s failed: %o', name, err) arrives as a template plus args — substitute like the console does
const consoleText = (args) => {
  const str = (a) => a.description ?? (a.value === undefined ? a.type : String(a.value));
  if (args.length && args[0].type === 'string' && /%[sdifoOc]/.test(args[0].value)) {
    const rest = args.slice(1);
    const head = args[0].value.replace(/%[sdifoOc]/g, (m) => (m === '%c' ? '' : rest.length ? str(rest.shift()) : m));
    return [head, ...rest.map(str)].join(' ');
  }
  return args.map(str).join(' ');
};

// ---------------------------------------------------------------- one render
async function render(o) {
  const url = toUrl(o.url);
  const widths = String(o.width).split(',').map((w) => num('width', w, 1));
  const height = num('height', o.height, 1), scale = num('scale', o.scale, 0.1), wait = num('wait', o.wait, 0), timeout = num('timeout', o.timeout, 1);
  if (!['light', 'dark'].includes(o.scheme)) throw new Error(`--scheme wants light or dark, got ${o.scheme}`);
  if (o.eval && !existsSync(o.eval) && (/^[~.]{0,2}[\\/]/.test(o.eval) || /\.[cm]?js$/.test(o.eval))) throw new Error(`--eval ${o.eval}: no such file`);
  const evalSrc = o.eval ? (existsSync(o.eval) ? readFileSync(o.eval, 'utf8') : o.eval) : null;
  for (const c of o.cookie) if (c.indexOf('=') < 1) throw new Error(`--cookie wants name=value, got ${c}`);
  if (o.focus && (o.hover || o.press)) throw new Error('--focus cannot be combined with --hover/--press: a mousedown moves focus. One interaction state per run');

  const browser = await launch(findChrome(o.chrome), o.insecure);
  const results = [];
  try {
    const cdp = new CDP(browser.proc, timeout);
    const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
    const s = (method, params) => cdp.send(method, params, sessionId);
    const evaluate = async (expression) => {
      const { result, exceptionDetails } = await s('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
      if (exceptionDetails) throw new Error(`eval failed: ${exceptionDetails.exception?.description ?? exceptionDetails.text}`);
      return result.value;
    };
    const center = async (sel) => {
      const c = await evaluate(`(() => { const el = document.querySelector(${JSON.stringify(sel)}); if (!el) return null;
        el.scrollIntoView({ block: 'center', inline: 'center' }); const r = el.getBoundingClientRect();
        return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; })()`);
      if (!c) throw new Error(`no element matches ${sel}`);
      return c;
    };
    const navigate = async (to) => {
      const loaded = cdp.waitFor('Page.loadEventFired', sessionId, timeout);
      loaded.catch(() => {});
      const hung = () => new Error(`${to} did not finish loading within ${timeout}ms — is the server hung, or is the page still fetching? (--wait-for names the element that proves it loaded)`);
      const nav = await Promise.race([s('Page.navigate', { url: to }), loaded]).catch((e) => {
        throw /waiting for Page.loadEventFired|no reply within/.test(e.message) ? hung() : e;
      });
      if (nav?.errorText) throw new Error(/ERR_CERT|ERR_SSL/.test(nav.errorText)
        ? `${nav.errorText} loading ${to} — a self-signed certificate: re-run with --insecure (it sends any --cookie to a host the browser cannot verify, so use it only on a local dev server)`
        : `${nav.errorText} loading ${to} — is the dev server running, or does the route need --cookie?`);
      try { await loaded; } catch { throw hung(); }
    };

    let errors = [];
    cdp.listeners.add((m) => {
      if (m.sessionId !== sessionId) return;
      if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
      if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(consoleText(m.params.args));
      if (m.method === 'Log.entryAdded' && m.params.entry.level === 'error') errors.push(`[${m.params.entry.source}] ${m.params.entry.text}${m.params.entry.url ? ' ' + m.params.entry.url : ''}`);
      if (m.method === 'Inspector.targetCrashed') errors.push('the page crashed (renderer)');
    });
    await s('Page.enable'); await s('Runtime.enable'); await s('Log.enable'); await s('Inspector.enable');
    await s('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: o.scheme }] });
    for (const c of o.cookie) {
      const i = c.indexOf('=');
      await s('Network.setCookie', { name: c.slice(0, i), value: c.slice(i + 1), url });
    }

    for (const [i, width] of widths.entries()) {
      errors = [];
      try {
      const mobile = width < 768;
      await s('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: scale, mobile });
      await s('Emulation.setTouchEmulationEnabled', { enabled: mobile });
      if (i > 0) await navigate('about:blank'); // a fresh document: a #/route URL is otherwise same-document and never loads
      await navigate(url);
      if (o['wait-for']) {
        const deadline = Date.now() + timeout;
        while (!(await evaluate(`!!document.querySelector(${JSON.stringify(o['wait-for'])})`))) {
          if (Date.now() > deadline) throw new Error(`--wait-for ${o['wait-for']} did not appear within ${timeout}ms`);
          await sleep(100);
        }
      }
      await sleep(wait);

      const state = {};
      if (o.disable) { state.disabled = await evaluate(`(() => { const el = document.querySelector(${JSON.stringify(o.disable)}); if (!el) return null; el.setAttribute('disabled', ''); el.setAttribute('aria-disabled', 'true'); return true; })()`); if (!state.disabled) throw new Error(`no element matches ${o.disable}`); }
      if (o.focus) {
        // Keyboard path: a helper element just before the target takes focus, then Tab moves it on —
        // that is what makes :focus-visible match. A target Tab cannot reach gets script focus(), and
        // one that still is not focused is an error, never a screenshot of whatever got focus instead.
        // The helper is removed before the target is looked up again: while it sits beside the target,
        // a positional selector (`li:nth-child(2) > a`) names a different element, or none.
        const sel = JSON.stringify(o.focus);
        const present = await evaluate(`(() => { const el = document.querySelector(${sel}); if (!el) return false;
          const h = document.createElement('span'); h.id = '__rc_focus_helper'; h.tabIndex = 0; h.style.cssText = 'position:fixed;left:0;top:0;width:0;height:0;overflow:hidden;outline:0';
          el.parentNode.insertBefore(h, el); h.focus(); return true; })()`);
        if (!present) throw new Error(`no element matches ${o.focus}`);
        await s('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
        await s('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
        const focus = await evaluate(`(() => { document.getElementById('__rc_focus_helper')?.remove(); const el = document.querySelector(${sel});
          if (document.activeElement !== el) { document.activeElement?.blur?.(); el.focus(); }
          return { focused: document.activeElement === el, visible: el.matches(':focus-visible') }; })()`);
        if (!focus.focused) throw new Error(`${o.focus} is not focusable — give it a tabindex, or focus the control inside it`);
        state.focusVisible = focus.visible;
      }
      if (o.hover) { const { x, y } = await center(o.hover); await s('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y }); state.hover = o.hover; }
      if (o.press) {
        const { x, y } = await center(o.press);
        await s('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y });
        await s('Input.dispatchMouseEvent', { type: 'mousePressed', x, y, button: 'left', clickCount: 1 });
        state.pressed = o.press;
      }
      if (o.hover || o.press || o.focus || o.disable) await sleep(Math.min(wait, 300));

      let evalResult = null;
      if (evalSrc) {
        evalResult = await evaluate(evalSrc).catch((e) => {
          throw /no reply within/.test(e.message) ? new Error(`--eval did not settle within ${timeout}ms — a promise that never resolves?`) : e;
        });
        if (typeof evalResult === 'string' && /^\s*[[{]/.test(evalResult)) { try { evalResult = JSON.parse(evalResult); } catch {} }
      }

      let screenshot = null;
      if (o.out) {
        const clip = o.full ? { x: 0, y: 0, width, height: await evaluate('document.documentElement.scrollHeight'), scale: 1 } : undefined;
        const { data } = await s('Page.captureScreenshot', { format: 'png', captureBeyondViewport: !!o.full, clip });
        screenshot = widths.length > 1 ? join(dirname(o.out), `${basename(o.out, extname(o.out))}-${width}${extname(o.out) || '.png'}`) : o.out;
        writeFileSync(screenshot, Buffer.from(data, 'base64'));
        screenshot = resolve(screenshot);
      }
      if (o.press) await s('Input.dispatchMouseEvent', { type: 'mouseReleased', x: 0, y: 0, button: 'left', clickCount: 1 });
      results.push({ url, width, height, scale, scheme: o.scheme, mobile, screenshot, eval: evalResult, state, errors: [...errors] });
      } catch (e) {
        // What the page reported is usually the reason the render failed — a selector that never
        // appears is normally a 500 on a module or an exception, so never swallow it with the throw.
        if (errors.length) e.message += `\n  the page reported before this, at ${width}px:\n  ${errors.join('\n  ')}`;
        throw e;
      }
    }
  } finally {
    await browser.close();
  }
  return results;
}

// ---------------------------------------------------------------- self-check
async function selftest() {
  const dir = mkdtempSync(join(tmpdir(), 'render-check-selftest-'));
  const page = join(dir, 'page.html');
  writeFileSync(page, `<!doctype html><meta name=viewport content="width=device-width"><link rel=stylesheet href="missing.css"><style>
    header{display:flex;align-items:center;gap:8px;padding:12px} button{padding:8px 12px;border:1px solid #888;border-radius:6px;background:#eee}
    button:hover{background:#ccc} button:active{background:#999} input:focus-visible{outline:3px solid blue}
    @media (max-width:600px){ header{flex-direction:column} }</style>
    <header><img alt="" width=24 height=24><span>Title</span><button id=a>One</button><button id=b>Two</button><input id=i><div id=plain>plain</div></header>
    <div id=late></div><script>console.error('expected %s', 'error'); setTimeout(() => { document.getElementById('late').textContent = 'ready'; document.getElementById('late').className = 'ready'; }, 400)</script>`);
  const probe = `JSON.stringify({ hover: document.querySelector('#a').matches(':hover'), active: document.querySelector('#a').matches(':active'),
    focus: document.querySelector('#i').matches(':focus-visible'), disabled: document.querySelector('#b').disabled,
    column: getComputedStyle(document.querySelector('header')).flexDirection, coarse: matchMedia('(pointer: coarse)').matches,
    dark: matchMedia('(prefers-color-scheme: dark)').matches, late: document.getElementById('late').textContent })`;
  // a bare path with a fragment, so toUrl's fragment handling is covered too
  const base = { url: page + '#/route', width: '800,375', height: '400', scale: '1', scheme: 'light', wait: '100', timeout: '10000', cookie: [], eval: probe };
  const assert = (cond, msg) => { if (!cond) throw new Error(`selftest: ${msg}`); };
  const expectError = async (opts, re, msg) => { try { await render(opts); } catch (e) { if (re.test(e.message)) return; throw new Error(`selftest: ${msg} — got "${e.message}"`); } throw new Error(`selftest: ${msg} — no error`); };
  try {
    // one render = one interaction state: a mousedown moves focus, so pointer and keyboard runs are separate
    const r = await render({ ...base, out: join(dir, 'shot.png'), hover: '#a', press: '#a', disable: '#b', 'wait-for': '#late.ready' });
    assert(r.length === 2, 'two widths render from one #/route URL');
    for (const x of r) {
      assert(x.eval.disabled, `disabled forced at ${x.width}`);
      assert(x.eval.late === 'ready', `--wait-for captured the loaded state at ${x.width}`);
      assert(x.eval.dark === false, `color scheme pinned to light at ${x.width}`);
      assert(readFileSync(x.screenshot).subarray(1, 4).toString() === 'PNG', `screenshot is a PNG at ${x.width}`);
      assert(x.errors.some((e) => e === 'expected error'), `console.error captured with %s substituted at ${x.width}`);
      assert(x.errors.some((e) => e.includes('missing.css')), `failed resource load captured at ${x.width}`);
    }
    assert(r[0].eval.hover && r[0].eval.active, 'hover/press state forced at the wide width');
    assert(r[0].eval.column === 'row' && r[1].eval.column === 'column', 'the narrow width relayouts (media query applied)');
    assert(!r[0].mobile && r[1].mobile && r[1].eval.coarse, 'the narrow width is a phone (touch, coarse pointer)');
    const f = await render({ ...base, width: '800', focus: '#i' });
    assert(f[0].eval.focus && f[0].state.focusVisible, ':focus-visible forced through the keyboard path');
    const nth = await render({ ...base, width: '800', focus: 'header > input:nth-child(5)' });
    assert(nth[0].state.focusVisible, '--focus finds a positional (:nth-child) target once its helper is gone');
    const d = await render({ ...base, width: '800', scheme: 'dark' });
    assert(d[0].eval.dark === true, '--scheme dark flips prefers-color-scheme');
    await expectError({ ...base, width: '800', focus: '#plain' }, /not focusable/, 'focusing a non-tabbable element is an error, not a screenshot of the next control');
    await expectError({ ...base, width: '800', hover: '#nope' }, /no element matches #nope/, 'a selector that matches nothing is an error');
    await expectError({ ...base, url: 'http://127.0.0.1:9/', width: '800' }, /is the dev server running/, 'an unreachable URL names the likely cause');
    await expectError({ ...base, width: '800', chrome: join(dir, 'no-such-chrome') }, /does not exist/, 'a missing --chrome is an error, not a silent fallback');
    await expectError({ ...base, width: '800', chrome: dir }, /is a directory/, 'a --chrome directory says so instead of failing as EACCES');
    await expectError({ ...base, width: '800', eval: join(dir, 'no-such-probe.js') }, /no such file/, 'a mistyped --eval path is a file error, not a JS syntax error');
    const expr = await render({ ...base, width: '800', eval: 'JSON.stringify({half: innerWidth / 2})' });
    assert(expr[0].eval.half === 400, 'an inline --eval expression containing a slash is evaluated, not mistaken for a path');
    await expectError({ ...base, width: '800', 'wait-for': '#never', timeout: '1500' }, /missing\.css/, 'a --wait-for timeout carries the page errors that explain it');
    console.log('selftest ok — 800px + 375px from one #/route URL, screenshot + eval + hover/press/disabled + focus-visible + --wait-for + errors (console, resource) + scheme + error paths');
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

// ---------------------------------------------------------------- main
for (const sig of ['SIGINT', 'SIGTERM']) process.once(sig, async () => { await active?.close(); process.exit(sig === 'SIGINT' ? 130 : 143); });
try {
  const o = parseArgs(process.argv.slice(2));
  if (o.selftest) await selftest();
  else {
    if (!o.url) throw new Error('usage: node render-check.mjs <url | file.html> [--width 1280,375] [--out render.png] [--full] [--eval file.js] [--wait-for sel] [--hover|--press|--focus|--disable sel] [--cookie name=value] [--scheme dark] [--insecure] — or --selftest');
    for (const r of await render(o)) console.log(JSON.stringify(r));
  }
} catch (e) {
  console.error(`render-check: ${e.message}`);
  process.exit(1);
}
