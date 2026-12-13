/* slide-creator runtime: fit, navigation, builds, motion hooks, notes, presenter window, layout check.
   Keys: right/space/pagedown next, left/pagedown prev, home/end, n notes, p presenter window, f fullscreen.
   In the presenter window up/down scroll the notes, and each click scrolls them to that step's (클릭) line.
   Open with ?check to outline overflowing elements and log them (window.__deckCheck).
   P opens this same file as ?presenter in a second window. The two windows send each other
   {slide, step} with postMessage, which works between file:// pages, so no server is needed.
   The presenter window also edits the notes: 수정하기 turns the script into a textarea, and 저장 writes
   the notes back into slides/*.html and this file through the File System Access API (Chrome, Edge). */
(function () {
  var deck = document.querySelector('.deck');
  if (!deck) return;
  var slides = Array.prototype.slice.call(deck.querySelectorAll(':scope > .slide'));
  var presenter = /[?&]presenter\b/.test(location.search);
  var checking = !presenter && /[?&]check\b/.test(location.search);
  var reduce = presenter || checking || window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var notesPanel = presenter ? null : document.querySelector('.notes-panel');
  var cur = 0;
  var step = 0;
  var scale = 1;
  var peer = null;    // presenter window this deck opened
  var quiet = true;   // true while applying the other window's position, so it is not sent back
  var pv = null;      // presenter view elements

  deck.querySelectorAll('[data-order]').forEach(function (el) {
    el.style.setProperty('--i', el.getAttribute('data-order'));
  });
  // data-motion="stagger": the children rise one after another in document order
  deck.querySelectorAll('[data-motion~="stagger"]').forEach(function (box) {
    Array.prototype.forEach.call(box.children, function (el, k) { el.style.setProperty('--i', k); });
  });

  function stepsOf(slide) {
    var seen = {};
    slide.querySelectorAll('[data-build]').forEach(function (el) { seen[+el.getAttribute('data-build')] = 1; });
    return Object.keys(seen).map(Number).sort(function (a, b) { return a - b; });
  }

  function fit() {
    scale = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    var x = (window.innerWidth - 1920 * scale) / 2;
    var y = (window.innerHeight - 1080 * scale) / 2;
    deck.style.transform = 'translate(' + x + 'px,' + y + 'px) scale(' + scale + ')';
  }

  function hiddenByBuild(el) {
    var b = el.closest('[data-build]');
    return b && !b.classList.contains('is-built');
  }

  function countUp(el) {
    if (!el.hasAttribute('data-final')) el.setAttribute('data-final', el.textContent);
    var fin = el.getAttribute('data-final');
    var m = fin.match(/-?\d[\d,]*(\.\d+)?/);
    if (el._raf) cancelAnimationFrame(el._raf);
    if (!m || reduce) { el.textContent = fin; return; }
    var target = parseFloat(m[0].replace(/,/g, ''));
    var dec = m[1] ? m[1].length - 1 : 0;
    var comma = m[0].indexOf(',') >= 0;
    var t0 = performance.now();
    function fmt(v) {
      var s = comma ? v.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }) : v.toFixed(dec);
      return fin.replace(m[0], s);
    }
    function tick(now) {
      var p = Math.min(1, (now - t0) / 900);
      el.textContent = p < 1 ? fmt(target * (1 - Math.pow(1 - p, 3))) : fin;
      if (p < 1) el._raf = requestAnimationFrame(tick);
    }
    el._raf = requestAnimationFrame(tick);
  }

  function runCounts(root) {
    root.querySelectorAll('[data-motion~="count"]').forEach(function (el) {
      if (!hiddenByBuild(el)) countUp(el);
    });
  }

  // show the first n build steps of a slide; onShow gets each element that just appeared
  function applyStep(slide, n, onShow) {
    var steps = stepsOf(slide);
    n = Math.min(n, steps.length);
    slide.querySelectorAll('[data-build]').forEach(function (el) {
      var k = steps.indexOf(+el.getAttribute('data-build'));
      var shown = k < n;
      var wasShown = el.classList.contains('is-built');
      el.classList.toggle('is-built', shown);
      el.classList.toggle('is-latest', shown && k === n - 1);
      if (shown && !wasShown && onShow) onShow(el);
    });
  }

  function render() {
    slides.forEach(function (s, i) { s.classList.toggle('is-active', i === cur); });
    applyStep(slides[cur], step, runCounts);
    if (notesPanel && !notesPanel.hidden) showNotes();
    // sandboxed viewers (a published artifact) may refuse history writes; navigation must keep working
    try { if (history.replaceState) history.replaceState(null, '', location.pathname + location.search + '#' + (cur + 1)); } catch (err) {}
    if (pv) paint();
    if (!quiet) send({ type: 'deck:goto', slide: cur, step: step });
  }

  function go(i, atEnd) {
    if (i < 0 || i >= slides.length) return;
    var changed = i !== cur;
    if (changed) {
      slides[cur].classList.remove('is-active');
      // a demo video left playing would keep running behind the next slide
      slides[cur].querySelectorAll('video, audio').forEach(function (m) { m.pause(); });
    }
    cur = i;
    step = atEnd ? stepsOf(slides[i]).length : 0;
    if (changed) slides[i].querySelectorAll('.diagram-svg.is-focus').forEach(clearFocus);
    render();
    if (changed || !atEnd) runCounts(slides[i]);
  }

  function next() {
    if (step < stepsOf(slides[cur]).length) { step++; render(); } else { go(cur + 1); }
  }
  function prev() {
    if (step > 0) { step--; render(); } else { go(cur - 1, true); }
  }

  // two-window sync. file:// pages have an opaque origin, so messages go to "*"; only
  // {slide, step} travels, and the receiver checks event.source is its own peer window.
  function peerWindow() {
    var w = presenter ? window.opener : peer;
    return w && !w.closed ? w : null;
  }

  function send(msg, to) {
    var w = to || peerWindow();
    if (w) w.postMessage(msg, '*');
  }

  function isPeer(w) {
    if (!w) return false;
    if (presenter) return w === window.opener;
    if (w === peer) return true;
    // the deck was reloaded and lost its reference: take back the window it opened
    try { if (w.opener !== window) return false; } catch (err) { return false; }
    peer = w;
    return true;
  }

  // jump to the other window's position without echoing it back
  function show(i, s) {
    quiet = true;
    if (i !== cur) go(i);
    step = Math.min(s, stepsOf(slides[i]).length);
    render();
    quiet = false;
  }

  window.addEventListener('message', function (e) {
    var d = e.data;
    if (!d || typeof d !== 'object' || !isPeer(e.source)) return;
    if (d.type === 'deck:hello' && !presenter) send({ type: 'deck:goto', slide: cur, step: step }, e.source);
    else if (d.type === 'deck:goto' && Number.isInteger(d.slide) && d.slide >= 0 && d.slide < slides.length &&
             Number.isInteger(d.step) && d.step >= 0) show(d.slide, d.step);
  });

  function openPresenter() {
    if (peer && !peer.closed) { peer.focus(); send({ type: 'deck:goto', slide: cur, step: step }); return; }
    var url = location.href.split(/[?#]/)[0] + '?presenter#' + (cur + 1);
    peer = window.open(url, 'deck-presenter', 'popup,width=1280,height=800');
    if (!peer) console.warn('popup blocked: allow popups for this file, then press P again');
  }

  // presenter window: current slide as the audience sees it, next slide fully built, notes, timer
  function startPresenter() {
    // the originals leave the document: clones repeat their <marker id>s, and url(#id) would
    // otherwise resolve to the hidden original and drop the arrowheads
    deck.remove();
    document.title = '발표자 창: ' + document.title;
    var v = document.createElement('div');
    v.className = 'presenter';
    v.innerHTML =
      '<div class="presenter__bar"><span class="presenter__count"></span><span class="presenter__step"></span>' +
      '<button type="button" class="presenter__timer" title="누르면 0부터 다시 잽니다"></button>' +
      '<span class="presenter__hint">이 창에서 넘겨도 발표 창이 같이 넘어갑니다. 위아래 키로 대본을 움직입니다</span>' +
      '<button type="button" class="presenter__btn presenter__edit">수정하기</button>' +
      '<button type="button" class="presenter__btn presenter__save" disabled>저장</button></div>' +
      '<div class="presenter__pane presenter__pane--cur"><span class="presenter__label">현재 장</span><div class="presenter__frame"></div></div>' +
      '<div class="presenter__pane presenter__pane--next"><span class="presenter__label">다음 장</span><div class="presenter__frame"></div></div>' +
      '<div class="presenter__notes"></div>' +
      '<textarea class="presenter__notes presenter__area" spellcheck="false" placeholder="이 장에서 말할 내용" hidden></textarea>';
    document.body.appendChild(v);
    pv = {
      count: v.querySelector('.presenter__count'),
      step: v.querySelector('.presenter__step'),
      timer: v.querySelector('.presenter__timer'),
      hint: v.querySelector('.presenter__hint'),
      edit: v.querySelector('.presenter__edit'),
      save: v.querySelector('.presenter__save'),
      cur: v.querySelector('.presenter__pane--cur .presenter__frame'),
      next: v.querySelector('.presenter__pane--next .presenter__frame'),
      notes: v.querySelector('div.presenter__notes'),
      area: v.querySelector('.presenter__area')
    };
    pv.edit.addEventListener('click', function () { setEditing(!pv.editing); this.blur(); });
    pv.save.addEventListener('click', function () { saveNotes(); this.blur(); });
    // typing goes into the slide's notes right away, so a slide change while editing keeps it
    pv.area.addEventListener('input', function () {
      var n = slides[cur].querySelector('.notes');
      if (!n) { n = document.createElement('aside'); n.className = 'notes'; slides[cur].appendChild(n); }
      n.textContent = pv.area.value;
      dirty[cur] = true;
      pv.save.disabled = false;
      say('저장하지 않은 대본이 있습니다');
    });
    window.addEventListener('beforeunload', function (e) {
      if (Object.keys(dirty).length) { e.preventDefault(); e.returnValue = ''; }
    });
    var t0 = Date.now();
    var tick = function () {
      var s = Math.floor((Date.now() - t0) / 1000);
      pv.timer.textContent = String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
    };
    pv.timer.addEventListener('click', function () { t0 = Date.now(); tick(); this.blur(); });
    tick();
    setInterval(tick, 500);
  }

  function preview(frame, i, n) {
    var stage = document.createElement('div');
    stage.className = 'deck is-ready';
    var c = slides[i].cloneNode(true);
    c.classList.remove('is-active');  // .presenter .slide is visible without it, so entry motion does not replay
    applyStep(c, n);
    stage.appendChild(c);
    frame.replaceChildren(stage);
    stage.style.transform = 'scale(' + Math.min(frame.clientWidth / 1920, frame.clientHeight / 1080) + ')';
  }

  function paint() {
    var total = stepsOf(slides[cur]).length;
    pv.count.textContent = (cur + 1) + ' / ' + slides.length;
    pv.step.textContent = total ? '클릭 ' + step + ' / ' + total : '';
    preview(pv.cur, cur, step);
    if (cur + 1 < slides.length) preview(pv.next, cur + 1, Infinity);
    else pv.next.innerHTML = '<div class="presenter__end">마지막 장</div>';
    // the script is rebuilt only when the slide changes, so a click or a resize keeps the reader's place
    if (pv.notesOf !== cur) {
      pv.notesOf = cur;
      var n = slides[cur].querySelector('.notes');
      var text = n ? n.textContent.trim() : '';
      if (pv.editing) pv.area.value = text;
      // a "(클릭)" line marks where a build step's words start (references/script-voice.md)
      var parts = (text || '이 장에는 노트가 없습니다.').split(/^[ \t]*\(클릭\)[ \t]*$/m);
      pv.notes.replaceChildren(parts[0]);
      for (var j = 1; j < parts.length; j++) {
        var mark = document.createElement('span');
        mark.className = 'presenter__cue';
        mark.textContent = '(클릭)';
        pv.notes.append(mark, parts[j]);
      }
      pv.notes.classList.toggle('is-empty', !text);
      pv.notes.scrollTop = 0;
    }
    // each click scrolls the script to that step's (클릭) line; step 0 goes back to the top
    var at = cur + ':' + step;
    if (pv.at !== at) {
      pv.at = at;
      var cue = pv.notes.querySelectorAll('.presenter__cue')[step - 1];
      if (cue || !step) {
        var top = cue ? cue.getBoundingClientRect().top - pv.notes.getBoundingClientRect().top + pv.notes.scrollTop - 20 : 0;
        pv.notes.scrollTo({ top: top, behavior: 'smooth' });
      }
    }
  }

  // notes editing in the presenter window. 저장 rewrites the notes of the changed slides in
  // slides/<data-file>, the built deck and its 완성본, so no rebuild or complete.sh is needed.
  // A template comment can contain an example aside. Leave it and the original attributes intact.
  var NOTES = /<!--[\s\S]*?-->|(<aside\b[^>]*\sclass\s*=\s*(["'])(?:[^"']*\s)?notes(?:\s[^"']*)?\2[^>]*>)[\s\S]*?<\/aside>/g;
  var dirty = {};  // slide index -> notes changed in memory, not saved yet
  var dir = null;  // deck folder picked on the first save

  function setNotes(html, text) {
    var body = text.trim().replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    var found = false;
    html = html.replace(NOTES, function (m, open) {
      if (!open || found) return m;
      found = true;
      return open + body + '</aside>';
    });
    if (found || !body) return html;
    var k = html.lastIndexOf('</section>');
    return html.slice(0, k) + '  <aside class="notes">' + body + '</aside>\n' + html.slice(k);
  }

  function say(t) { pv.hint.textContent = t; }

  function setEditing(on) {
    pv.editing = on;
    pv.edit.textContent = on ? '수정 끝내기' : '수정하기';
    pv.notes.hidden = on;
    pv.area.hidden = !on;
    pv.notesOf = pv.at = null;  // repaint the script, or fill the textarea, from the current notes
    paint();
    if (on) pv.area.focus();
  }

  function notesText(i) {
    var n = slides[i].querySelector('.notes');
    return n ? n.textContent : '';
  }

  async function rewrite(handle, name, fn) {
    var fh = await handle.getFileHandle(name);
    var text = await (await fh.getFile()).text();
    var updated = fn(text);
    var w = await fh.createWritable();
    await w.write(updated);
    await w.close();
  }

  // the built file: patch the notes of each changed section, never the inlined runtime after </main>
  function patchBuilt(html, changes) {
    var end = html.indexOf('</main>');
    var parts = html.slice(0, end).split(/(?=<section\b[^>]*\bdata-file=")/);
    if (end < 0 || parts.length - 1 !== slides.length) throw new Error('slide count changed');
    changes.forEach(function (c) {
      var part = parts[c.index + 1];
      var file = part.match(/^<section\b[^>]*\bdata-file="([^"]*)"/);
      if (!file || file[1] !== c.file) throw new Error('slide file changed');
      parts[c.index + 1] = setNotes(part, c.text);
    });
    return parts.join('') + html.slice(end);
  }

  async function saveNotes() {
    if (pv.saving) return;
    // Use one snapshot for every file. Edits made while writes are pending stay unsaved.
    var changes = Object.keys(dirty).map(function (i) {
      return { index: +i, file: slides[i].getAttribute('data-file'), text: notesText(+i) };
    });
    if (!changes.length) return say('바뀐 대본이 없습니다');
    if (!window.showDirectoryPicker) return say('저장은 크롬이나 엣지에서만 됩니다');
    pv.saving = true;
    try {
      if (!dir) {
        say('덱 폴더(이 파일과 slides 폴더가 있는 폴더)를 골라 주세요');
        dir = await window.showDirectoryPicker({ mode: 'readwrite' });
      }
      var src = await dir.getDirectoryHandle('slides');
      for (var c of changes) {
        await rewrite(src, c.file, function (t) { return setNotes(t, c.text); });
      }
      // the deck and its 완성본 (complete.sh) get the same notes, whichever of the two is open.
      // NFC: a path opened from Finder can arrive decomposed, and the -완성본 match would miss it
      var page = decodeURIComponent(location.pathname.split('/').pop()).normalize('NFC');
      var base = page.replace(/-완성본\.html$/, '.html');
      var names = [page, base, base.replace(/\.html$/, '-완성본.html')].filter(function (x, i, a) { return a.indexOf(x) === i; });
      var saved = [], skipped = [];
      for (var j = 0; j < names.length; j++) {
        try {
          await rewrite(dir, names[j], function (t) { return patchBuilt(t, changes); });
          saved.push(names[j]);
        } catch (err) {
          if (err.name !== 'NotFoundError' || names[j] === page) skipped.push(names[j]);
        }
      }
      changes.forEach(function (c) { if (notesText(c.index) === c.text) delete dirty[c.index]; });
      var warning = skipped.length ? ' 다시 만들어야 할 파일: ' + skipped.join(', ') : '';
      if (Object.keys(dirty).length) return say('저장 중 바뀐 대본이 있습니다. 다시 저장해 주세요.' + warning);
      pv.save.disabled = true;
      setEditing(false);
      say((saved.length ? '저장했습니다: slides 폴더, ' + saved.join(', ') + '. 발표 창은 새로고침하면 반영됩니다'
                        : '원본 슬라이드에만 저장했습니다. 다시 빌드하면 발표 파일에 반영됩니다') + warning);
    } catch (err) {
      if (err.name === 'AbortError') return say('폴더를 고르지 않아 저장하지 않았습니다');
      if (err.name === 'NotFoundError') { dir = null; return say('고른 폴더에서 slides 폴더나 슬라이드 파일을 찾지 못했습니다. 덱 폴더를 다시 골라 주세요'); }
      say('저장하지 못했습니다: ' + err.message);
    } finally {
      pv.saving = false;
    }
  }

  function showNotes() {
    var n = slides[cur].querySelector('.notes');
    notesPanel.textContent = n ? n.textContent.trim() : '(노트 없음)';
  }

  function clearFocus(svg) {
    svg.classList.remove('is-focus');
    svg.removeAttribute('data-focus');
    svg.querySelectorAll('.is-on').forEach(function (x) { x.classList.remove('is-on'); });
  }

  // click a node: highlight it with its edges and neighbours; click it again to clear
  function focusNode(node) {
    var svg = node.closest('svg');
    var id = node.getAttribute('data-id');
    var same = svg.getAttribute('data-focus') === id;
    clearFocus(svg);
    if (same) return;
    svg.classList.add('is-focus');
    svg.setAttribute('data-focus', id);
    node.classList.add('is-on');
    svg.querySelectorAll('[data-from="' + id + '"], [data-to="' + id + '"]').forEach(function (e) {
      e.classList.add('is-on');
      var other = e.getAttribute('data-from') === id ? e.getAttribute('data-to') : e.getAttribute('data-from');
      var o = svg.querySelector('.dg-node-g[data-id="' + other + '"]');
      if (o) o.classList.add('is-on');
    });
  }

  document.addEventListener('keydown', function (e) {
    if (presenter && (e.metaKey || e.ctrlKey) && (e.key === 's' || e.key === 'S' || e.code === 'KeyS')) { e.preventDefault(); saveNotes(); return; }
    // keys typed into the script textarea are text, not navigation
    if (e.target.tagName === 'TEXTAREA' || e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key;
    if (k === 'ArrowRight' || k === 'PageDown' || k === ' ' || k === 'Enter') { e.preventDefault(); next(); }
    else if (k === 'ArrowLeft' || k === 'PageUp' || k === 'Backspace') { e.preventDefault(); prev(); }
    // presenter window: up/down move a long script instead of the slide
    else if (presenter && (k === 'ArrowDown' || k === 'ArrowUp')) {
      e.preventDefault();
      pv.notes.scrollBy({ top: (k === 'ArrowDown' ? 1 : -1) * pv.notes.clientHeight * 0.5, behavior: 'smooth' });
    }
    else if (k === 'Home') { go(0); }
    else if (k === 'End') { go(slides.length - 1, true); }
    else if (k === 'n' || k === 'N') { if (notesPanel) { notesPanel.hidden = !notesPanel.hidden; if (!notesPanel.hidden) showNotes(); } }
    // e.code too, so P still works while a Korean IME is on
    else if ((k === 'p' || k === 'P' || e.code === 'KeyP') && !presenter) { e.preventDefault(); openPresenter(); }
    else if (k === 'f' || k === 'F') {
      if (document.fullscreenElement) document.exitFullscreen();
      else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
    }
  });

  deck.addEventListener('click', function (e) {
    var node = e.target.closest('[data-interactive~="focus"] .dg-node-g');
    if (node) { focusNode(node); return; }
    // clicking a video plays or pauses it; it must not also advance the slide
    if (e.target.closest('a, button, video, audio, [data-interactive]')) return;
    next();
  });

  var touchX = null;
  deck.addEventListener('touchstart', function (e) { touchX = e.touches[0].clientX; }, { passive: true });
  deck.addEventListener('touchend', function (e) {
    if (touchX === null) return;
    var dx = e.changedTouches[0].clientX - touchX;
    touchX = null;
    if (Math.abs(dx) > 50) { if (dx < 0) next(); else prev(); }
  });

  // pause SVG pulse animations for reduced motion
  if (reduce) deck.querySelectorAll('svg').forEach(function (s) { if (s.pauseAnimations) s.pauseAnimations(); });

  window.addEventListener('resize', function () { if (pv) paint(); else fit(); });
  window.addEventListener('hashchange', function () {
    var n = parseInt(location.hash.slice(1), 10);
    if (n >= 1 && n <= slides.length && n - 1 !== cur) go(n - 1);
  });
  window.addEventListener('beforeprint', function () {
    slides.forEach(function (s) {
      s.querySelectorAll('[data-motion~="count"][data-final]').forEach(function (el) { el.textContent = el.getAttribute('data-final'); });
    });
  });

  deck.classList.add('is-ready');
  if (checking) deck.classList.add('is-checking');
  if (presenter) startPresenter(); else fit();
  var start = parseInt((location.hash || '').slice(1), 10);
  cur = start >= 1 && start <= slides.length ? start - 1 : 0;
  go(cur);
  quiet = false;
  // a new or reloaded presenter window asks the deck where it is (slide and build step)
  if (presenter) send({ type: 'deck:hello' });

  if (checking) {
    var run = function () { window.__deckCheck = checkLayout(); };
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(run); else run();
  }

  function checkLayout() {
    var issues = [];
    var exempt = '.cover__media, .section__media, .slide__media, .slide__foot, .notes';
    slides.forEach(function (slide, i) {
      var sr = slide.getBoundingClientRect();
      var hasFoot = !!slide.querySelector('.slide__foot');
      var cs = getComputedStyle(slide);
      var box = {
        left: parseFloat(cs.paddingLeft) - 2,
        right: 1920 - parseFloat(cs.paddingRight) + 2,
        top: parseFloat(cs.paddingTop) - 2,
        bottom: hasFoot ? 922 : 954
      };
      slide.querySelectorAll('*').forEach(function (el) {
        if (el.closest(exempt) || el.closest('svg') && el.tagName.toLowerCase() !== 'svg') return;
        var r = el.getBoundingClientRect();
        if (!r.width && !r.height) return;
        var x0 = (r.left - sr.left) / scale, x1 = (r.right - sr.left) / scale;
        var y0 = (r.top - sr.top) / scale, y1 = (r.bottom - sr.top) / scale;
        var why = [];
        if (x0 < box.left || x1 > box.right || y0 < box.top || y1 > box.bottom) why.push('outside margins');
        var st = getComputedStyle(el);
        if ((st.overflow === 'hidden' || st.overflowY === 'hidden') && (el.scrollHeight > el.clientHeight + 2 || el.scrollWidth > el.clientWidth + 2)) why.push('clipped content');
        var ownText = Array.prototype.some.call(el.childNodes, function (c) { return c.nodeType === 3 && c.textContent.trim(); });
        if (ownText && parseFloat(st.fontSize) < 24) why.push('font under 24px');
        if (why.length) {
          el.classList.add('is-overflow');
          var label = el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '');
          issues.push({ slide: i + 1, element: label, problem: why.join(', '), text: (el.textContent || '').trim().slice(0, 40) });
        }
      });
    });
    issues.forEach(function (x) { console.warn('slide ' + x.slide + ': ' + x.element + ' ' + x.problem + ' "' + x.text + '"'); });
    var banner = document.createElement('div');
    banner.className = 'check-banner';
    banner.textContent = issues.length ? 'layout check: ' + issues.length + ' issue(s), see console' : 'layout check: ok';
    document.body.appendChild(banner);
    return issues;
  }
})();
