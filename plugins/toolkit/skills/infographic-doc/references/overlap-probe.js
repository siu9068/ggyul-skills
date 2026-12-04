// overlap-probe.js — deterministic render-time overlap/clip detector for the infographic-doc.
//
// WHY: text-overlap, arrow-over-box, and clipping are RENDER-TIME geometry bugs — invisible in the markup,
// only real once the browser lays out box sizes and (variable-width) text. Do not "look carefully" and guess;
// measure. Both the Generator (before READY_FOR_QA) and the Evaluator (probe 6) run this against the RENDERED page.
//
// HOW TO RUN (no extra deps — just headless Chrome):
//   1. Copy the target HTML; inject this whole file inside a <script> tag right before </body>.
//   2. Render the copy with:  chrome --headless=new --virtual-time-budget=2500 --window-size=1280,3600 \
//        --screenshot=probe.png file://<copy>.html   (repeat at 390px width for mobile)
//   3. Read probe.png: the fixed banner reports counts; RED = text-over-text, ORANGE(dashed) = clipped text.
//   4. Also eyeball the render for ARROW-OVER-BOX (a connector crossing a box it doesn't connect to) — that one
//      is not auto-flagged here; prevent it by construction (infographic-patterns.md Part C, P4) and confirm by eye.
//   5. Target: TEXT-OVERLAP 0 and CLIPPED 0 at BOTH widths. Any hit → fix (Part C P1–P5) and re-run until clean.
(function () {
  function run() {
    var texts = [];
    document.querySelectorAll('svg text').forEach(function (t) {
      if ((t.textContent || '').trim()) texts.push({ svg: t.ownerSVGElement, r: t.getBoundingClientRect() });
    });
    document.querySelectorAll('body *').forEach(function (e) {
      if (e.closest('svg')) return;
      if (e.id && e.id.indexOf('ovp') === 0) return;
      if (e.children.length === 0 && (e.textContent || '').trim()) texts.push({ svg: null, r: e.getBoundingClientRect() });
    });
    var area = function (r) { return Math.max(0, r.width) * Math.max(0, r.height); };
    var inter = function (a, b) {
      var x = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
      var y = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
      return x * y;
    };
    var frag = document.createElement('div'), overlaps = 0, clips = 0;
    var box = function (cls, l, t, w, h) {
      var d = document.createElement('div'); d.className = cls;
      d.style.cssText = 'position:absolute;z-index:99998;pointer-events:none;left:' + (l + scrollX) +
        'px;top:' + (t + scrollY) + 'px;width:' + w + 'px;height:' + h + 'px;' +
        (cls === 'ovp-hit' ? 'outline:2px solid red;background:rgba(255,0,0,.28);'
                           : 'outline:2px dashed #e67e00;background:rgba(230,126,0,.22);');
      frag.appendChild(d);
    };
    for (var i = 0; i < texts.length; i++)
      for (var j = i + 1; j < texts.length; j++) {
        var a = texts[i].r, b = texts[j].r; if (area(a) < 9 || area(b) < 9) continue;
        var ov = inter(a, b);
        if (ov > Math.min(area(a), area(b)) * 0.30 && ov > 16) {
          overlaps++;
          var l = Math.max(a.left, b.left), t = Math.max(a.top, b.top);
          box('ovp-hit', l, t, Math.min(a.right, b.right) - l, Math.min(a.bottom, b.bottom) - t);
        }
      }
    texts.forEach(function (o) {
      if (!o.svg) return; var s = o.svg.getBoundingClientRect(), r = o.r;
      if (r.right > s.right + 2 || r.left < s.left - 2 || r.bottom > s.bottom + 2 || r.top < s.top - 2) {
        clips++; box('ovp-clip', r.left, r.top, r.width, r.height);
      }
    });
    document.body.appendChild(frag);
    var ban = document.createElement('div'); ban.id = 'ovp-banner';
    ban.style.cssText = 'position:fixed;top:0;left:0;z-index:99999;background:#111;color:#fff;font:700 15px monospace;padding:6px 12px;';
    ban.textContent = 'TEXT-OVERLAP: ' + overlaps + '   CLIPPED-TEXT: ' + clips + '   (texts: ' + texts.length + ')';
    document.body.appendChild(ban);
  }
  if (document.readyState === 'complete') setTimeout(run, 500);
  else window.addEventListener('load', function () { setTimeout(run, 500); });
})();
