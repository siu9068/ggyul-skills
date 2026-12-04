#!/usr/bin/env python3
"""Fetch brand and file-type icons into a deck, for <div class="icons"> rows and table heads.

usage:
  python3 icons.py DECK_DIR NAME [NAME ...]
  python3 icons.py --selftest

Each icon lands in DECK_DIR/images/icons/<name>.svg. NAME is a common name (gmail, slack, notion,
claude, pdf, excel ...) or an explicit source:
  logos:<icon>    Iconify "logos" set, full colour (CC0)
  simple:<slug>   Simple Icons, one colour in the brand's own hex (CC0)
  vscode:<icon>   Iconify "vscode-icons" set, file types (MIT)
A bare name not in the alias table tries logos:<name>-icon, logos:<name>, simple:<name> in turn.
One line per icon reports where it came from and its licence, for the deck report.
Brand marks stay trademarks of their owners; use them to name the product, not as decoration.
"""
import json
import os
import re
import sys
import urllib.request

CDN = 'https://cdn.jsdelivr.net/npm/'
# pinned so the same name gives the same file on every build
LOGOS = '@iconify-json/logos@1.2.4/icons.json'
VSCODE = '@iconify-json/vscode-icons@1.2.30/icons.json'
SIMPLE = 'simple-icons@16.35.0/'
LICENCE = {'logos': 'Iconify logos, CC0', 'vscode': 'vscode-icons, MIT', 'simple': 'Simple Icons, CC0'}
CACHE = os.path.join(os.path.expanduser('~'), '.cache', 'slide-creator')

# names people use, mapped to an icon that exists and reads well at 44px (icon marks, not wordmarks)
ALIAS = {
    'gmail': 'logos:google-gmail', 'google-docs': 'simple:googledocs', 'google-sheets': 'simple:googlesheets',
    'google-calendar': 'logos:google-calendar', 'google-drive': 'logos:google-drive',
    'notion': 'logos:notion-icon', 'slack': 'logos:slack-icon', 'x': 'logos:x', 'twitter': 'logos:x',
    'linkedin': 'logos:linkedin-icon', 'youtube': 'logos:youtube-icon', 'imessage': 'simple:imessage',
    'claude': 'logos:claude-icon', 'anthropic': 'logos:anthropic-icon', 'openai': 'logos:openai-icon',
    'chatgpt': 'logos:openai-icon', 'gpt': 'logos:openai-icon', 'gemini': 'simple:googlegemini',
    'chrome': 'logos:chrome', 'perplexity': 'logos:perplexity-icon', 'comet': 'logos:perplexity-icon',
    '1password': 'simple:1password', 'bitwarden': 'simple:bitwarden', 'apple': 'logos:apple',
    'macos': 'logos:apple', 'windows': 'logos:microsoft-windows-icon', 'github': 'logos:github-icon',
    'telegram': 'logos:telegram', 'discord': 'logos:discord-icon', 'figma': 'logos:figma',
    'jira': 'logos:jira', 'confluence': 'logos:confluence', 'teams': 'logos:microsoft-teams',
    'kakaotalk': 'simple:kakaotalk', 'kakao': 'simple:kakaotalk', 'naver': 'simple:naver',
    'pdf': 'vscode:file-type-pdf2', 'word': 'vscode:file-type-word', 'excel': 'vscode:file-type-excel',
    'powerpoint': 'vscode:file-type-powerpoint',
}


def fetch(rel):
    path = os.path.join(CACHE, rel.replace('/', '_'))
    if not os.path.isfile(path):
        os.makedirs(CACHE, exist_ok=True)
        with urllib.request.urlopen(CDN + rel, timeout=30) as r:
            data = r.read()
        with open(path, 'wb') as f:
            f.write(data)
    with open(path, 'rb') as f:
        return f.read()


def iconify_svg(data, name):
    """One icon of an Iconify JSON set as a standalone SVG, or None. Aliases point at a parent icon."""
    ic = data['icons'].get(name)
    if ic is None:
        al = data.get('aliases', {}).get(name)
        if not al or al['parent'] not in data['icons']:
            return None
        ic = dict(data['icons'][al['parent']], **{k: v for k, v in al.items() if k != 'parent'})
    w, h = ic.get('width', data.get('width', 16)), ic.get('height', data.get('height', 16))
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            'viewBox="%s %s %s %s">%s</svg>' % (ic.get('left', 0), ic.get('top', 0), w, h, ic['body']))


def slug(title):
    s = title.lower().replace('+', 'plus').replace('.', 'dot').replace('&', 'and')
    return re.sub(r'[^a-z0-9]', '', s)


def simple_svg(name):
    try:
        svg = fetch(SIMPLE + 'icons/%s.svg' % name).decode('utf-8')
    except Exception:
        return None
    hexes = {slug(i['title']) if 'slug' not in i else i['slug']: i['hex']
             for i in json.loads(fetch(SIMPLE + 'data/simple-icons.json'))}
    return svg.replace('<svg ', '<svg fill="#%s" ' % hexes.get(name, '1A2130'), 1)


def resolve(spec):
    tries = [ALIAS.get(spec.lower(), spec)] if ':' in ALIAS.get(spec.lower(), spec) else \
        ['logos:%s-icon' % spec, 'logos:%s' % spec, 'simple:%s' % slug(spec)]
    for t in tries:
        src, name = t.split(':', 1)
        if src == 'simple':
            svg = simple_svg(name)
        else:
            svg = iconify_svg(json.loads(fetch(LOGOS if src == 'logos' else VSCODE)), name)
        if svg and '<script' not in svg.lower():
            return svg, t
    return None, None


def main(deck, names):
    out = os.path.join(deck, 'images', 'icons')
    os.makedirs(out, exist_ok=True)
    missing = 0
    for n in names:
        svg, src = resolve(n)
        file = re.sub(r'[^a-z0-9-]', '-', n.lower().split(':')[-1])
        if not svg:
            missing += 1
            print('missing %s: not in logos, simple-icons or vscode-icons; try an explicit source or the brand press kit' % n)
            continue
        with open(os.path.join(out, file + '.svg'), 'w', encoding='utf-8') as f:
            f.write(svg)
        print('images/icons/%s.svg  <- %s (%s)' % (file, src, LICENCE[src.split(':')[0]]))
    return missing


def selftest():
    data = {'width': 24, 'height': 24, 'icons': {'a': {'body': '<path d="M0 0h1"/>', 'width': 32}},
            'aliases': {'b': {'parent': 'a'}}}
    assert iconify_svg(data, 'a').startswith('<svg') and 'viewBox="0 0 32 24"' in iconify_svg(data, 'a')
    assert iconify_svg(data, 'b') == iconify_svg(data, 'a') and iconify_svg(data, 'z') is None
    assert slug('Google Gemini') == 'googlegemini' and slug('Dot.js+') == 'dotdotjsplus'
    assert all(':' in v for v in ALIAS.values())
    print('selftest ok')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--selftest']:
        selftest()
        sys.exit(0)
    if len(a) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(1 if main(a[0], a[1:]) else 0)
