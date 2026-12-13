#!/usr/bin/env python3
"""Build a slide-creator deck into one self-contained HTML file and lint it.

usage:
  python3 build_deck.py DECK_DIR [--out FILE] [--artifact DIR]
  python3 build_deck.py --selftest

DECK_DIR:
  deck.json       {"title": "...", "org": "[회사명]", "logo": "images/logo.png", "lang": "ko", "footer": true}
                  "logo" (optional) replaces the company name in every footer
  slides/*.html   one <section class="slide ..."> per file, built in filename order
  specs/*.json    diagram/chart specs, pulled in by <svg data-diagram="specs/a.json"></svg>
                  or <svg data-chart="specs/b.json"></svg>
  images/*        <img src="images/a.jpg"> is inlined as a data URI
  videos/*        <video src="videos/a.mp4"> stays a file next to the deck (too big to inline)

--artifact DIR writes a copy ready to publish as a Claude artifact: the page without the
html/head/body wrapper (the artifact host adds its own) and the videos copied under DIR/videos/
with plain ASCII names. It prints the files to pass along with the page.

The default build with videos writes complete.sh: sh complete.sh creates <deck>-완성본.html
with videos inlined. A separate --out preview leaves complete.sh untouched.

Errors (exit 1) break the design system; warnings are taste and density problems
to fix or consciously keep. Stdlib only, Python 3.9+.
"""
import base64
import json
import mimetypes
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, '..', 'assets'))

NO_FOOTER = {'slide--cover', 'slide--closing', 'slide--section', 'slide--statement'}
NO_TITLE_NEEDED = NO_FOOTER
MOTIONS = {'fade', 'rise', 'stagger', 'draw', 'grow', 'count', 'sequence'}
INTERACTIONS = {'focus'}
STYLE_OK = {
    'grid-column', 'grid-row', 'width', 'max-width', 'height', 'flex', 'flex-basis',
    'text-align', 'object-position', 'align-self', 'justify-self',
    # svg drawing props, only with token or plain values (checked separately)
    'fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-dashoffset', 'opacity',
}
VOID = {'area', 'br', 'col', 'embed', 'hr', 'img', 'input', 'meta', 'source', 'wbr'}
BANNED_TAGS = {'script', 'style', 'link', 'iframe', 'lineargradient', 'radialgradient', 'filter'}
BAD_GLYPHS = {
    '·': 'middot', '→': 'arrow', '←': 'arrow', '⇒': 'arrow',
    '—': 'em dash', '–': 'en dash', '…': 'ellipsis char',
    '“': 'curly quote', '”': 'curly quote', '‘': 'curly quote', '’': 'curly quote',
    '•': 'bullet char',
}
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿️]')
EYEBROW = re.compile(r'^[A-Z][A-Z0-9 &/.:-]{5,}$')
PLACEHOLDER = re.compile(r'\[[^\[\]]{1,24}\]')
HEX = re.compile(r'#[0-9a-fA-F]{3,8}\b')
INCLUDE = re.compile(r'<svg\s+data-(diagram|chart)="([^"]+)"\s*(?:/>|>\s*</svg>)')


def css_inventory(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    classes = set(re.findall(r'\.([A-Za-z_][\w-]*)', css))
    palette = {h.upper() for h in re.findall(r'--[\w-]+:\s*(#[0-9a-fA-F]{3,8})', css)}
    return classes, palette


class SlideParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.sections = []
        self.classes = set()
        self.styles = []
        self.hexes = []
        self.images = []
        self.banned = set()
        self.motions = []
        self.builds = []
        self.interactions = []
        self.text = []          # visible text outside svg and notes
        self.screen_text = []   # includes SVG labels, excludes notes
        self.notes_text = []
        self.list_items = 0
        self.title_text = None
        self._in_title = False
        self._motion_depth = 0
        self.build_in_motion = False
        self.media_slots = 0
        self.media_imgs = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get('class') or '').split()
        moving = 'data-motion' in a
        if 'data-build' in a and self._motion_depth:
            self.build_in_motion = True
        if tag not in VOID:
            self.stack.append((tag, cls, moving))
            self._motion_depth += moving
        if tag == 'section':
            self.sections.append(cls)
        if tag in BANNED_TAGS:
            self.banned.add(tag)
        self.classes.update(cls)
        for k, v in attrs:
            if v and k in ('fill', 'stroke', 'color', 'bgcolor', 'stop-color'):
                self.hexes += HEX.findall(v)
        if a.get('style'):
            self.styles.append(a['style'])
        if 'media' in cls and 'media--placeholder' not in cls:
            self.media_slots += 1
        if tag == 'img':
            self.images.append(a)
            if self._inside(lambda t, c: 'media' in c):
                self.media_imgs += 1
        if tag == 'video' and self._inside(lambda t, c: 'media' in c):
            self.media_imgs += 1
        if 'data-motion' in a:
            self.motions += (a['data-motion'] or '').split()
        if 'data-build' in a:
            self.builds.append(a['data-build'])
        if 'data-interactive' in a:
            self.interactions += (a['data-interactive'] or '').split()
        if tag == 'li' and self._parent_has('list'):
            self.list_items += 1
        if ('title' in cls or 'statement' in cls) and tag not in VOID:
            self._in_title = True
            self.title_text = ''

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        while self.stack:
            t, cls, moving = self.stack.pop()
            self._motion_depth -= moving
            if 'title' in cls or 'statement' in cls:
                self._in_title = False
            if t == tag:
                break

    def _parent_has(self, c):
        return any(c in cls for _, cls, _m in self.stack[:-1][-1:])

    def _inside(self, pred):
        return any(pred(t, cls) for t, cls, _m in self.stack)

    def handle_data(self, data):
        if not data.strip():
            return
        if self._in_title:
            self.title_text += data
        if self._inside(lambda t, c: 'notes' in c):
            self.notes_text.append(data)
            return
        self.screen_text.append(data)
        if self._inside(lambda t, c: t == 'svg'):
            return
        self.text.append(data)


def lint_slide(name, html, classes, palette):
    errors, warns, info = [], [], []
    p = SlideParser()
    p.feed(html)
    kind = set(p.sections[0]) if p.sections else set()

    if len(p.sections) != 1 or 'slide' not in kind:
        errors.append('must contain exactly one <section class="slide ...">')
    for t in sorted(p.banned):
        errors.append('<%s> is not allowed in a slide (styles, scripts and gradients live in the design system)' % t)
    unknown = sorted(c for c in p.classes if c not in classes)
    if unknown:
        errors.append('unknown class: %s (use design-system classes only)' % ', '.join(unknown))
    for style in p.styles:
        for decl in style.split(';'):
            if ':' not in decl:
                continue
            prop, val = [x.strip() for x in decl.split(':', 1)]
            prop = prop.lower()
            if prop.startswith('--'):
                continue
            if prop not in STYLE_OK:
                errors.append('inline style "%s" overrides the design system' % prop)
            if 'gradient' in val or 'url(' in val:
                errors.append('inline style value "%s" is not allowed' % val)
            p.hexes += HEX.findall(val)
    for h in p.hexes:
        if h.upper() not in palette:
            errors.append('color %s is not a design token' % h)
    for img in p.images:
        if img.get('alt') is None:
            errors.append('<img> without alt')
        src = img.get('src') or ''
        if src.startswith('http'):
            warns.append('remote image %s will not work offline; save it under images/' % src)
    bad_motion = sorted(set(m for m in p.motions if m not in MOTIONS))
    if bad_motion:
        errors.append('unknown data-motion: %s (allowed: %s)' % (', '.join(bad_motion), ', '.join(sorted(MOTIONS))))
    bad_inter = sorted(set(x for x in p.interactions if x not in INTERACTIONS))
    if bad_inter:
        errors.append('unknown data-interactive: %s' % ', '.join(bad_inter))
    for b in p.builds:
        if not re.fullmatch(r'[1-9]\d*', b or ''):
            errors.append('data-build must be a positive integer, got "%s"' % b)

    text = ' '.join(p.screen_text + p.notes_text)
    found = sorted({label + ' ' + ch for ch, label in BAD_GLYPHS.items() if ch in text})
    if found:
        warns.append('typographic glyphs that read as generated: %s' % ', '.join(found))
    if EMOJI.search(text):
        warns.append('emoji or dingbat in slide text')
    for t in p.text:
        if EYEBROW.match(t.strip()):
            warns.append('all-caps label "%s" reads as an AI eyebrow; drop it or write it in Korean' % t.strip())
    visible = re.sub(r'\s+', '', ''.join(p.text))
    if len(visible) > 360:
        warns.append('%d characters of text; split the slide or move detail to notes' % len(visible))
    if p.list_items > 6:
        warns.append('%d list items; keep lists to 6 or split' % p.list_items)
    if not (kind & NO_TITLE_NEEDED) and p.title_text is None:
        warns.append('content slide without a .title heading')
    if p.title_text and len(p.title_text.strip()) > 32 and 'slide--statement' not in kind:
        warns.append('title is %d characters; keep titles under 32' % len(p.title_text.strip()))
    if p.build_in_motion:
        warns.append('click builds inside a data-motion element: the two fight over opacity; keep one of them')
    if '예시 데이터' in ' '.join(p.text):
        warns.append('template text "예시 데이터" left on the slide; replace it with the real source or delete the line')
    if p.media_imgs < p.media_slots:
        errors.append('empty media panel: without the user\'s image, delete the figure and let the text take the full width')
    if 'media--placeholder' in p.classes:
        warns.append('media--placeholder left in the deck; put the user\'s image in it or delete the figure')
    notes = ' '.join(p.notes_text)
    if notes and p.builds:
        steps = len(set(p.builds))
        cues = len(re.findall(r'^[ \t]*\(클릭\)[ \t]*$', notes, re.M))
        if steps != cues:
            warns.append('%d build steps but %d (클릭) lines in notes' % (steps, cues))
    info += PLACEHOLDER.findall(' '.join(p.screen_text))
    info += ['notes:' + x for x in PLACEHOLDER.findall(notes)]
    moving = bool(p.motions or p.builds) or 'dg-pulse' in html
    return errors, warns, info, kind, moving


def expand_includes(html, deck_dir, errors, warns):
    def render(m):
        what, rel = m.group(1), m.group(2)
        path = os.path.join(deck_dir, rel)
        if not os.path.isfile(path):
            errors.append('missing %s spec %s' % (what, rel))
            return ''
        script = os.path.join(HERE, what + '.py')
        r = subprocess.run([sys.executable, script, path], capture_output=True, text=True)
        sink = errors if r.returncode else warns
        for line in r.stderr.splitlines():
            if line.strip():
                sink.append('%s %s: %s' % (what, rel, line.strip()))
        return r.stdout.strip() if r.returncode == 0 else ''
    return INCLUDE.sub(render, html)


IMAGE_SRC = re.compile(r"""(<img\b[^>]*?\ssrc\s*=\s*)(["'])(.*?)\2""", re.I)
MEDIA_SRC = re.compile(r"""(<(?:video|audio|source)\b[^>]*?\ssrc\s*=\s*)(["'])(.*?)\2""", re.I)
EXTERNAL = ('http:', 'https:', 'data:', 'blob:')


def inline_images(html, deck_dir, errors):
    def repl(m):
        src = m.group(3)
        if src.startswith(EXTERNAL):
            return m.group(0)
        path = os.path.join(deck_dir, unquote(unescape(src)))
        if not os.path.isfile(path):
            errors.append('missing image %s' % src)
            return m.group(0)
        return '%s"%s"' % (m.group(1), data_uri(path))
    return IMAGE_SRC.sub(repl, html)


def check_media(html, deck_dir, errors, warns):
    """Videos stay files beside the deck, so a wrong path only shows up when the presenter clicks play."""
    for _, _, src in MEDIA_SRC.findall(html):
        if src.startswith('data:'):
            continue
        if src.startswith(EXTERNAL):
            warns.append('remote video %s will not play offline; save it under videos/' % src)
            continue
        if not os.path.isfile(os.path.join(deck_dir, unquote(unescape(src)))):
            errors.append('missing video %s' % src)
        elif src.startswith(('../', '/')):
            warns.append('video %s lives outside the deck folder; copy it under videos/ so the folder travels as one piece' % src)


def data_uri(path):
    mime = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    with open(path, 'rb') as f:
        return 'data:%s;base64,%s' % (mime, base64.b64encode(f.read()).decode('ascii'))


def export_artifact(page, deck_dir, out_dir, name):
    """Write a copy for the Claude artifact host: it supplies doctype, head, charset and viewport itself,
    and serves only files published next to the page, so videos move under videos/ with ASCII names."""
    os.makedirs(os.path.join(out_dir, 'videos'), exist_ok=True)
    files, seen = [], {}

    def move(m):
        src = m.group(3)
        if src.startswith(EXTERNAL):
            return m.group(0)
        src = unquote(unescape(src))
        if src not in seen:
            ext = os.path.splitext(src)[1].lower() or '.mp4'
            seen[src] = 'videos/video-%02d%s' % (len(seen) + 1, ext)
            shutil.copyfile(os.path.join(deck_dir, src), os.path.join(out_dir, seen[src]))
            files.append(seen[src])
        return '%s"%s"' % (m.group(1), seen[src])

    page = MEDIA_SRC.sub(move, page)
    for pat in (r'<!doctype html>\s*', r'<html\b[^>]*>\s*', r'</?head>\s*', r'<meta charset="[^"]*">\s*',
                r'<meta name="viewport"[^>]*>\s*', r'</?body>\s*', r'</html>\s*'):
        page = re.sub(pat, '', page, flags=re.I)
    path = os.path.join(out_dir, name)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(page)
    return path, files


def build(deck_dir, out=None, quiet=False, artifact=None):
    deck_dir = os.path.abspath(deck_dir)
    with open(os.path.join(deck_dir, 'deck.json'), encoding='utf-8') as f:
        meta = json.load(f)
    title = meta.get('title') or 'Untitled'
    org = meta.get('org', '')
    with open(os.path.join(ASSETS, 'deck.css'), encoding='utf-8') as f:
        css = f.read()
    with open(os.path.join(ASSETS, 'deck.js'), encoding='utf-8') as f:
        js = f.read()
    with open(os.path.join(ASSETS, 'shell.html'), encoding='utf-8') as f:
        shell = f.read()
    classes, palette = css_inventory(css)

    slide_dir = os.path.join(deck_dir, 'slides')
    files = sorted(n for n in os.listdir(slide_dir) if n.endswith('.html'))
    if not files:
        raise SystemExit('no slides in %s' % slide_dir)

    report = {'errors': [], 'warnings': [], 'placeholders': []}
    foot_left = escape(org or '')
    if meta.get('logo'):
        logo = os.path.join(deck_dir, meta['logo'])
        if os.path.isfile(logo):
            alt = escape(org or 'logo')
            foot_left = '<img class="slide__logo" src="%s" alt="%s">' % (data_uri(logo), alt)
        else:
            report['errors'].append('deck.json: missing logo %s' % meta['logo'])
    built, accents = [], 0
    for i, name in enumerate(files, 1):
        with open(os.path.join(slide_dir, name), encoding='utf-8') as f:
            html = re.sub(r'<!--.*?-->', '', f.read(), flags=re.S).strip()
        errs, inc_warns = [], []
        html = expand_includes(html, deck_dir, errs, inc_warns)
        html = inline_images(html, deck_dir, errs)
        check_media(html, deck_dir, errs, inc_warns)
        e, w, info, kind, _ = lint_slide(name, html, classes, palette)
        errs += e
        report['errors'] += ['%s: %s' % (name, x) for x in errs]
        report['warnings'] += ['%s: %s' % (name, x) for x in inc_warns + w]
        if info:
            counts = {}
            for x in info:
                counts[x] = counts.get(x, 0) + 1
            report['placeholders'].append('%s: %s' % (name, ', '.join(k + (' x%d' % v if v > 1 else '') for k, v in counts.items())))
        accents += 'slide--accent' in kind
        open_tag = re.search(r'<section\b[^>]*>', html)
        footer_off = open_tag and 'data-footer="off"' in open_tag.group(0)
        if meta.get('footer', True) and not (kind & NO_FOOTER) and not footer_off:
            foot = '<footer class="slide__foot"><span>%s</span><span>%d</span></footer>\n' % (foot_left, i)
            k = html.rfind('</section>')
            html = html[:k] + foot + html[k:]
        # the presenter window's 저장 writes notes back to this source file
        html = html.replace('<section', '<section data-file="%s"' % name, 1)
        built.append(html)

    if PLACEHOLDER.search(org or ''):
        report['placeholders'].insert(0, 'deck.json: org %s (footer of every content slide)' % org)
    if accents > 1:
        report['warnings'].append('deck: %d accent statement slides; one per deck keeps it meaningful' % accents)

    page = (shell.replace('{{LANG}}', escape(meta.get('lang', 'ko')))
                 .replace('{{TITLE}}', escape(title))
                 .replace('{{CSS}}', css)
                 .replace('{{JS}}', js)
                 .replace('{{SLIDES}}', '\n'.join(built)))
    default = os.path.join(deck_dir, os.path.basename(deck_dir) + '.html')
    out = out or default
    out_dir = os.path.dirname(os.path.abspath(out))
    if artifact and os.path.realpath(artifact) in (os.path.realpath(deck_dir), os.path.realpath(out_dir)):
        report['errors'].append('--artifact must use a separate folder from the deck and output HTML')
    published = standalone = None
    if not report['errors']:
        preview = page
        if os.path.realpath(out_dir) != os.path.realpath(deck_dir):
            prefix = escape(os.path.relpath(deck_dir, out_dir)) + '/'

            def rebase(m):
                src = m.group(3)
                if src.startswith(EXTERNAL) or os.path.isabs(src):
                    return m.group(0)
                return m.group(1) + m.group(2) + prefix + src + m.group(2)

            preview = MEDIA_SRC.sub(rebase, page)
        with open(out, 'w', encoding='utf-8') as f:
            f.write(preview)
        if artifact:
            published = export_artifact(page, deck_dir, os.path.abspath(artifact), os.path.basename(out))
        if os.path.abspath(out) == default and any(not src.startswith(EXTERNAL) for _, _, src in MEDIA_SRC.findall(page)):
            with open(os.path.join(ASSETS, 'complete.sh'), encoding='utf-8') as f:
                script = f.read().replace('{{PAGE}}', shlex.quote(os.path.basename(out)))
            standalone = os.path.join(os.path.dirname(out), 'complete.sh')
            with open(standalone, 'w', encoding='utf-8') as f:
                f.write(script)
            os.chmod(standalone, 0o755)
    if not quiet:
        for x in report['errors']:
            print('error: ' + x)
        for x in report['warnings']:
            print('warning: ' + x)
        if report['placeholders']:
            print('placeholders to fill (slide text, notes and diagram labels):')
            for line in report['placeholders']:
                print('  ' + line)
        if report['errors']:
            print('build failed: %d error(s), nothing written' % len(report['errors']))
        else:
            print('built %d slides -> %s (%d warning(s))' % (len(files), out, len(report['warnings'])))
            if standalone:
                print('one-file copy with videos inlined: sh %s' % shlex.quote(standalone))
        if published:
            print('artifact page -> %s' % published[0])
            print('artifact files (root %s): %s' % (os.path.dirname(published[0]), ', '.join(published[1]) or 'none'))
    return report, out


def selftest():
    tmp = tempfile.mkdtemp()
    report, out = build(os.path.join(ASSETS, 'templates'), os.path.join(tmp, 'gallery.html'), quiet=True)
    assert not report['errors'], report['errors']
    assert os.path.getsize(out) > 10000
    with open(out, encoding='utf-8') as f:
        assert f.read().count('<section data-file="') == len(os.listdir(os.path.join(ASSETS, 'templates', 'slides')))
    with open(os.path.join(ASSETS, 'deck.css'), encoding='utf-8') as f:
        classes, palette = css_inventory(f.read())
    assert '#2A5CAA' in palette and 'slide' in classes
    bad = ('<section class="slide fancy-card"><h2 class="title" style="color:#FF0000">'
           '매출 → 성장 \U0001F680</h2><div style="background:linear-gradient(red,blue)"></div>'
           '<img src="x.png"><p data-motion="bounce">x</p><style>p{}</style>'
           '<figure class="cover__media media"></figure></section>')
    e, w, _, _, _ = lint_slide('bad', bad, classes, palette)
    joined = ' | '.join(e + w)
    for needle in ('unknown class: fancy-card', '"color"', '#FF0000', 'background', 'without alt',
                   'bounce', '<style>', 'arrow', 'emoji', 'empty media panel'):
        assert needle in joined, (needle, joined)

    cues = ('<section class="slide"><h2 class="title">순서</h2><p data-build="1">가</p>'
            '<p data-build="1">나</p><p data-build="2">다</p><aside class="notes">%s</aside></section>')
    assert lint_slide('steps', cues % '(클릭)\n가, 나\n(클릭)\n다', classes, palette)[1] == []
    assert lint_slide('steps', cues % '(클릭)\n가, 나\n(클릭) 다', classes, palette)[1] == [
        '2 build steps but 1 (클릭) lines in notes']

    # logo footer, a demo video, stagger motion, the artifact copy, and the one-file copy
    deck = os.path.join(tmp, 'demo-deck')
    for d in ('slides', 'images', 'videos'):
        os.makedirs(os.path.join(deck, d))
    with open(os.path.join(deck, 'deck.json'), 'w', encoding='utf-8') as f:
        json.dump({'title': 'A & B <demo>', 'org': 'R&D', 'logo': 'images/logo.png'}, f)
    with open(os.path.join(deck, 'images', 'logo.png'), 'wb') as f:
        f.write(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='))
    with open(os.path.join(deck, 'videos', '시연.mp4'), 'wb') as f:
        f.write(b'\0' * 64)
    slide = ('<section class="slide"><header class="slide__head"><h2 class="title">%s</h2></header>'
             '<div class="slide__body">%s</div></section>')
    with open(os.path.join(deck, 'slides', '01-list.html'), 'w', encoding='utf-8') as f:
        f.write(slide % ('목록', '<ul class="list" data-motion="stagger"><li>하나</li><li>둘</li></ul>'))
    with open(os.path.join(deck, 'slides', '02-video.html'), 'w', encoding='utf-8') as f:
        f.write(slide % ('시연', '<figure class="video"><video src="videos/시연.mp4" controls></video></figure>'))
    report, out = build(deck, quiet=True, artifact=os.path.join(tmp, 'publish'))
    assert not report['errors'], report['errors']
    with open(out, encoding='utf-8') as f:
        page = f.read()
    assert page.count('class="slide__logo" src="data:image/png;base64,') == 2
    assert '<title>A &amp; B &lt;demo&gt;</title>' in page and 'alt="R&amp;D"' in page
    with open(os.path.join(tmp, 'publish', 'demo-deck.html'), encoding='utf-8') as f:
        pub = f.read()
    assert pub.lstrip().startswith('<title>') and '<html' not in pub and 'src="videos/video-01.mp4"' in pub
    assert os.path.isfile(os.path.join(tmp, 'publish', 'videos', 'video-01.mp4'))
    subprocess.run(['sh', os.path.join(deck, 'complete.sh')], check=True, capture_output=True)
    with open(os.path.join(deck, 'demo-deck-완성본.html'), encoding='utf-8') as f:
        one = f.read()
    assert 'src="data:video/mp4;base64,' in one and 'src="videos/' not in one
    # Preview builds must not change the deck's packaging script or an unrelated one.
    preview = os.path.join(tmp, 'preview.html')
    other_script = os.path.join(tmp, 'complete.sh')
    with open(other_script, 'w', encoding='utf-8') as f:
        f.write('unrelated')
    report, _ = build(deck, preview, quiet=True)
    assert not report['errors']
    with open(other_script, encoding='utf-8') as f:
        assert f.read() == 'unrelated'
    with open(preview, encoding='utf-8') as f:
        assert 'src="demo-deck/videos/시연.mp4"' in f.read()
    report, _ = build(deck, quiet=True, artifact=deck)
    assert report['errors']
    with open(out, encoding='utf-8') as f:
        assert f.read() == page

    with open(os.path.join(deck, 'slides', '02-video.html'), 'w', encoding='utf-8') as f:
        f.write(slide % ('[00]', """<img src='images/logo.png' alt="logo"><video src = 'videos/시연.mp4'></video>
                              <aside class="notes">[00]</aside>"""))
    report, _ = build(deck, quiet=True, artifact=os.path.join(tmp, 'publish'))
    assert not report['errors'] and report['placeholders'] == ['02-video.html: [00], notes:[00]'], report
    with open(os.path.join(tmp, 'publish', 'demo-deck.html'), encoding='utf-8') as f:
        pub = f.read()
    assert 'images/logo.png' not in pub and 'videos/video-01.mp4' in pub
    subprocess.run(['sh', os.path.join(deck, 'complete.sh')], check=True, capture_output=True)
    with open(os.path.join(deck, 'demo-deck-완성본.html'), encoding='utf-8') as f:
        assert 'data:video/mp4;base64,' in f.read()
    os.remove(os.path.join(deck, 'videos', '시연.mp4'))
    report, _ = build(deck, quiet=True)
    assert any('missing video videos/시연.mp4' in x for x in report['errors']), report['errors']
    print('selftest ok')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['--selftest']:
        selftest()
        sys.exit(0)
    if not args or args[0].startswith('-'):
        print(__doc__)
        sys.exit(2)
    out = args[args.index('--out') + 1] if '--out' in args else None
    artifact = args[args.index('--artifact') + 1] if '--artifact' in args else None
    rep, _ = build(args[0], out, artifact=artifact)
    sys.exit(1 if rep['errors'] else 0)
