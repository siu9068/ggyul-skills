#!/usr/bin/env python3
"""Render a JSON chart spec to an inline SVG snippet (bar | hbar | line).

The SVG carries geometry and class names only. Colors, strokes and fonts come
from the deck CSS, so nothing here sets fill, stroke or font (except
fill="none" on line paths).

Usage:
  python3 chart.py spec.json [--out out.svg]
  python3 chart.py - < spec.json
  python3 chart.py --selftest
"""
import argparse
import hashlib
import json
import math
import sys
from xml.sax.saxutils import escape

FS = 26        # chart text size set by the deck CSS; used for layout math only
LH = 30        # line height of wrapped category labels
HEAD = 56      # top band for unit + legend
ROOM = 36      # space for a value label beyond a bar end or a point
GAP = 12       # text-to-plot gap
BAR_GAP = 8    # gap between bars inside a group
SVG_NS = 'http://www.w3.org/2000/svg'


class SpecError(Exception):
    pass


def warn(msg):
    print('warning: ' + msg, file=sys.stderr)


def text_w(s):
    """Estimated width in px at FS: Hangul/CJK 1em, alnum 0.58em, space 0.3em, other 0.35em."""
    em = 0.0
    for ch in s:
        if ch == ' ':
            em += 0.3
        elif ord(ch) >= 0x1100:
            em += 1.0
        elif ch.isalnum():
            em += 0.58
        else:
            em += 0.35
    return em * FS


def r1(x):
    return round(x, 1) + 0.0  # + 0.0 turns -0.0 into 0.0


def num(x):
    s = '%.1f' % r1(x)
    return s[:-2] if s.endswith('.0') else s


def fmt(v, d):
    return '{:,.{}f}'.format(round(v, d) + 0.0, d)


def decimals_of(x):
    # Keep enough digits for small ticks, including steps such as 2.5e-5.
    first = max(0, -math.floor(math.log10(abs(x)))) if x else 0
    limit = max(3, first + 1)
    for d in range(first, limit):
        if abs(x - round(x, d)) < 1e-6 * 10 ** -d:
            return d
    return limit


def attrs(d):
    return ''.join(' %s="%s"' % (k, escape(v if isinstance(v, str) else num(v), {'"': '&quot;'}))
                   for k, v in d.items())


def el(name, a, text=None, inner=None):
    if text is None and inner is None:
        return '<%s%s/>' % (name, attrs(a))
    return '<%s%s>%s</%s>' % (name, attrs(a), inner if inner is not None else escape(text), name)


def wrap(label, width):
    """One line, or two lines split at the space that best balances them."""
    if text_w(label) <= width or ' ' not in label:
        return [label]
    words = label.split(' ')
    splits = [(' '.join(words[:i]), ' '.join(words[i:])) for i in range(1, len(words))]
    return list(min(splits, key=lambda p: max(text_w(p[0]), text_w(p[1]))))


def nice_scale(lo, hi, n, fixed_lo, fixed_hi):
    """(start, top, step) with at most n intervals of a {1, 2, 2.5, 5} x 10^k step."""
    if hi <= lo:
        hi = lo + 1
    if fixed_hi or (n == 1 and lo < 0 < hi):
        return lo, hi, (hi - lo) / n
    k = math.floor(math.log10((hi - lo) / n))
    while True:
        for m in (1, 2, 2.5, 5):
            step = m * 10 ** k
            start = lo if fixed_lo else math.floor(lo / step + 1e-9) * step
            count = math.ceil((hi - start) / step - 1e-9)
            if count <= n:
                return start, start + count * step, step
        k += 1


def opt_num(spec, key, default, integer=False):
    v = spec.get(key)
    if v is None:
        return default
    if isinstance(v, bool) or not isinstance(v, int if integer else (int, float)) or not math.isfinite(v):
        raise SpecError('%s must be %s, got %r' % (key, 'an integer' if integer else 'a number', v))
    return v


def validate(spec):
    if not isinstance(spec, dict):
        raise SpecError('spec must be a JSON object')
    if spec.get('type') not in ('bar', 'hbar', 'line'):
        raise SpecError('unknown type %r (expected bar, hbar or line)' % spec.get('type'))
    cats, series = spec.get('categories'), spec.get('series')
    if not isinstance(cats, list) or not cats:
        raise SpecError('categories must be a non-empty list')
    if not isinstance(series, list) or not series:
        raise SpecError('series must be a non-empty list')
    if len(series) > 3:
        raise SpecError('at most 3 series allowed, got %d' % len(series))
    for i, s in enumerate(series):
        vals = s.get('values') if isinstance(s, dict) else None
        if not isinstance(vals, list) or len(vals) != len(cats):
            raise SpecError('series %d has %s values but there are %d categories'
                            % (i + 1, len(vals) if isinstance(vals, list) else 'no', len(cats)))
        for v in vals:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise SpecError('series %d: non-numeric value %r' % (i + 1, v))


def render(spec):
    validate(spec)
    kind, cats, series = spec['type'], [str(c) for c in spec['categories']], spec['series']
    W, H = opt_num(spec, 'width', 1664), opt_num(spec, 'height', 560)
    ticks, dec = opt_num(spec, 'ticks', 4, True), opt_num(spec, 'decimals', None, True)
    y_min, y_max = opt_num(spec, 'yMin', None), opt_num(spec, 'yMax', None)
    if W <= 0 or H <= 0 or ticks < 1 or (dec is not None and not 0 <= dec <= 4):
        raise SpecError('width, height and ticks must be positive; decimals 0..4')
    if y_min is not None and y_max is not None and y_max <= y_min:
        raise SpecError('yMax must be greater than yMin')
    title = str(spec.get('title') or '')
    if not title:
        warn('no title: the chart will have no accessible name')
    cid = str(spec.get('id') or 'ch-' + hashlib.sha1(
        json.dumps(spec, sort_keys=True).encode()).hexdigest()[:6])
    ns, nc = len(series), len(cats)
    vals = [v for s in series for v in s['values']]
    has_neg = min(vals) < 0

    # Color roles: accent series (else the last one) is s1, the rest s2, s3 in order.
    acc = [i for i, s in enumerate(series) if s.get('accent')]
    if len(acc) > 1:
        warn('more than one accent series; using the first')
    order = [acc[0] if acc else ns - 1]
    order += [i for i in range(ns) if i != order[0]]
    role = {j: 's%d' % (k + 1) for k, j in enumerate(order)}

    hl = spec.get('highlight')
    if hl is not None:
        if kind == 'line' or ns > 1:
            warn('highlight ignored: only bar/hbar with a single series support it')
            hl = None
        elif isinstance(hl, bool) or not isinstance(hl, int) or not 0 <= hl < nc:
            raise SpecError('highlight must be a category index 0..%d, got %r' % (nc - 1, hl))

    lo = y_min if y_min is not None else min(0, min(vals))
    hi = y_max if y_max is not None else max(0, max(vals))
    lo, top, step = nice_scale(lo, hi, ticks, y_min is not None, y_max is not None)
    if min(vals) < lo or max(vals) > top:
        warn('values outside yMin..yMax are clipped to the plot')
    if kind != 'line' and lo > 0:
        warn('yMin > 0 truncates the bars, so bar lengths misstate the values')
    tick_vals = [lo + i * step for i in range(int(round((top - lo) / step)) + 1)]
    tdec = max(decimals_of(step), decimals_of(lo))
    tick_lbls = [fmt(v, tdec) for v in tick_vals]
    base = min(max(0, lo), top)

    lv = spec.get('valueLabels')
    show = lv is not False                      # bar/hbar: on unless false
    line_mode = 'all' if lv is True else 'none' if lv is False else 'last'
    any_lbl = show if kind != 'line' else line_mode != 'none'
    if dec is None and any_lbl:
        labeled = [s['values'][-1] for s in series] if kind == 'line' and line_mode == 'last' else vals
        dec = next((d for d in range(5) if all(round(v, d) == v for v in labeled)), None)
        if dec is None:
            dec = 4
            warn('value labels rounded to 4 decimal places; consider changing the unit')

    # Head: unit at the left, legend flowing right after it (a wider real font can't clip it).
    head, axes, marks, values = [], [], [], []
    unit = str(spec.get('unit') or '')
    head_h = HEAD if unit or ns > 1 else 0
    x = 0
    if unit:
        head.append(el('text', {'class': 'ch-unit', 'x': 0, 'y': 24}, unit))
        x = text_w(unit) + 40
    if ns > 1:
        for j, s in enumerate(series):
            name = str(s.get('name', ''))
            head.append(el('rect', {'class': 'ch-swatch ch-swatch--' + role[j], 'x': x, 'y': 6, 'width': 20, 'height': 20}))
            head.append(el('text', {'class': 'ch-legend', 'x': x + 28, 'y': 24}, name))
            x += 28 + text_w(name) + 32
        if x - 32 > W:
            warn('legend is wider than the chart')

    # Plot box. Vertical charts (bar, line) put values on y; hbar puts them on x.
    vertical = kind != 'hbar'
    if vertical:
        x0, x1 = max(text_w(t) for t in tick_lbls) + GAP, W
        band = (x1 - x0) / nc
        cat_lines = [wrap(c, band - 16) for c in cats]
        if any(text_w(line) > band - 16 for lines in cat_lines for line in lines):
            warn('some category labels are wider than their band')
        nl = max(len(lines) for lines in cat_lines)
        below = ROOM if any_lbl and ((kind == 'bar' and has_neg) or (kind == 'line' and ns > 1)) else 0
        y0 = head_h + (ROOM if any_lbl else GAP)
        y1 = H - below - GAP - nl * LH
    else:
        vw = max(text_w(fmt(v, dec)) for v in vals) + 10 if show else 0
        tw = max(text_w(t) for t in tick_lbls)
        neg_room = vw if has_neg else 0  # value labels left of negative bars
        x0 = max(max(text_w(c) for c in cats) + GAP + neg_room, tw / 2 + 2)
        x1 = W - max(vw, tw / 2 + 2)
        y0, y1 = head_h + 8, H - GAP - LH
        band = (y1 - y0) / nc
    if x1 - x0 < 80 or y1 - y0 < 40:
        raise SpecError('%sx%s is too small for this chart' % (num(W), num(H)))

    def S(v):  # value -> px along the value axis
        t = (min(max(v, lo), top) - lo) / (top - lo)
        return y1 - t * (y1 - y0) if vertical else x0 + t * (x1 - x0)

    def rule(cls, p):  # gridline or baseline across the plot at value-axis px p
        return el('line', {'class': cls, 'x1': x0, 'y1': p, 'x2': x1, 'y2': p} if vertical else
                  {'class': cls, 'x1': p, 'y1': y0, 'x2': p, 'y2': y1})

    b = r1(S(base))
    for v, lbl in zip(tick_vals, tick_lbls):
        if abs(v - base) > step * 1e-6:
            axes.append(rule('ch-grid', S(v)))
        axes.append(el('text', {'class': 'ch-tick', 'x': x0 - GAP, 'y': S(v) + 8, 'text-anchor': 'end'} if vertical
                       else {'class': 'ch-tick', 'x': S(v), 'y': y1 + GAP + 22, 'text-anchor': 'middle'}, lbl))
    axes.append(rule('ch-baseline', b))
    for c in range(nc):
        if not vertical:
            axes.append(el('text', {'class': 'ch-cat', 'x': x0 - neg_room - GAP, 'y': y0 + band * (c + 0.5) + 8,
                                    'text-anchor': 'end'}, cats[c]))
            continue
        cx, lines = x0 + band * (c + 0.5), cat_lines[c]
        ys = [y1 + below + GAP + 22 + k * LH for k in range(len(lines))]
        a = {'class': 'ch-cat', 'x': cx, 'y': ys[0], 'text-anchor': 'middle'}
        if len(lines) == 1:
            axes.append(el('text', a, lines[0]))
        else:
            axes.append(el('text', a, inner=''.join(el('tspan', {'x': cx, 'y': y}, t) for t, y in zip(lines, ys))))

    if kind != 'line':
        group = band * 0.6
        thick = (group - BAR_GAP * (ns - 1)) / ns
        if thick < 2:
            raise SpecError('too many bars for %sx%s' % (num(W), num(H)))
        if show and vertical and thick < max(text_w(fmt(v, dec)) for v in vals):
            warn('value labels are wider than the bars; consider "valueLabels": false')
        i = 0
        for c in range(nc):
            for j, s in enumerate(series):
                v = s['values'][c]
                p = r1((x0 if vertical else y0) + band * c + (band - group) / 2 + j * (thick + BAR_GAP))
                e = r1(S(v))  # bar end on the value axis; the other end is the baseline b
                cls = 'ch-bar ' + ('ch-bar--' + role[j] if hl is None else
                                   'ch-bar--hl' if c == hl else 'ch-bar--dim')
                if v < 0:
                    cls += ' ch-bar--neg'
                dv, idx = json.dumps(v), '--i:%d' % i
                box = ({'x': p, 'y': min(e, b), 'width': thick, 'height': abs(e - b)} if vertical else
                       {'x': min(e, b), 'y': p, 'width': abs(e - b), 'height': thick})
                marks.append(el('rect', dict({'class': cls}, **box, style=idx, **{'data-v': dv})))
                if show:
                    if vertical:
                        la = {'x': p + thick / 2, 'y': e - 10 if v >= 0 else e + 29, 'text-anchor': 'middle'}
                    else:
                        la = {'x': e + 10 if v >= 0 else e - 10, 'y': p + thick / 2 + 8,
                              'text-anchor': 'start' if v >= 0 else 'end'}
                    values.append(el('text', dict({'class': 'ch-value'}, **la, style=idx, **{'data-v': dv}),
                                     fmt(v, dec)))
                i += 1
    else:
        px = [x0 + band * (c + 0.5) for c in range(nc)]
        for j in reversed(order):  # accent series painted last, on top
            pts = [(px[c], S(v)) for c, v in enumerate(series[j]['values'])]
            d = 'M' + ' L'.join('%s %s' % (num(x), num(y)) for x, y in pts)
            marks.append(el('path', {'class': 'ch-line ch-line--' + role[j], 'd': d, 'fill': 'none',
                                     'pathLength': '1', 'style': '--i:%d' % j}))
            for c, (x, y) in enumerate(pts):
                marks.append(el('circle', {'class': 'ch-dot ch-dot--' + role[j], 'cx': x, 'cy': y,
                                           'r': 7, 'style': '--i:%d' % c}))
        for c in range(nc):
            if line_mode == 'none' or (line_mode == 'last' and c != nc - 1):
                continue
            placed = []  # highest point labels above; a crowded lower one goes below its own point
            for j in sorted(range(ns), key=lambda j: -series[j]['values'][c]):
                v = series[j]['values'][c]
                y = S(v) - 16
                if any(abs(y - q) < 28 for q in placed):
                    y = S(v) + 35
                placed.append(y)
                values.append(el('text', {'class': 'ch-value', 'x': px[c], 'y': y, 'text-anchor': 'middle',
                                          'data-v': json.dumps(v), 'style': '--i:%d' % c}, fmt(v, dec)))

    root = {'class': 'chart-svg chart-svg--' + kind, 'id': cid, 'xmlns': SVG_NS,
            'viewBox': '0 0 %s %s' % (num(W), num(H)), 'width': W, 'height': H, 'role': 'img'}
    if title:
        root['aria-label'] = title
    out = ['<svg%s>' % attrs(root)] + (['  <title>%s</title>' % escape(title)] if title else [])
    for name, items in (('ch-head', head), ('ch-axes', axes), ('ch-marks', marks), ('ch-values', values)):
        out += ['  <g class="%s">' % name] + ['    ' + x for x in items] + ['  </g>']
    return '\n'.join(out + ['</svg>']) + '\n'


def selftest():
    import contextlib
    import io
    import xml.etree.ElementTree as ET
    q = '{%s}' % SVG_NS
    cats = ['1분기', '2분기', '3분기', '4분기']
    cases = [
        {'type': 'bar', 'title': '분기별 매출', 'unit': '억 원', 'categories': cats,
         'series': [{'name': '2025', 'values': [12, 15, 14, 18]}, {'name': '2026', 'values': [14, 17, 19, 22.5]}]},
        {'type': 'hbar', 'title': '지역별 점유율 & <비교>', 'unit': '%', 'highlight': 1,
         'categories': ['서울', '경기', '부산', '대구 광역시', 'Other'],
         'series': [{'name': '점유율', 'values': [34.5, 28, 12, 9, 6.5]}]},
        {'type': 'line', 'title': '영업이익 추이', 'categories': cats, 'valueLabels': True,
         'series': [{'name': 'A', 'values': [3, -2, 5, 8]}, {'name': 'B', 'values': [4, -1.5, 5, 7], 'accent': True}]},
    ]
    for spec in cases:
        svg = render(spec)
        assert 'nan' not in svg.lower(), svg
        root = ET.fromstring(svg)
        W, H = float(root.get('width')), float(root.get('height'))
        for e in root.iter():
            tag, g = e.tag[len(q):], lambda k: float(e.get(k))
            if tag == 'rect':
                assert g('width') >= 0 and g('height') >= 0
                xs, ys = [g('x'), g('x') + g('width')], [g('y'), g('y') + g('height')]
            elif tag == 'line':
                xs, ys = [g('x1'), g('x2')], [g('y1'), g('y2')]
            elif tag == 'circle':
                xs, ys = [g('cx') - g('r'), g('cx') + g('r')], [g('cy') - g('r'), g('cy') + g('r')]
            elif tag in ('text', 'tspan'):
                xs, ys = [g('x')], [g('y')]
                if tag == 'text' and e.text:  # estimated text extent must stay inside too
                    w = text_w(e.text)
                    left = g('x') - {'start': 0, 'middle': w / 2, 'end': w}[e.get('text-anchor', 'start')]
                    xs = [left, left + w]
            else:
                continue
            assert all(-0.5 <= v <= W + 0.5 and math.isfinite(v) for v in xs), (tag, e.attrib, e.text)
            assert all(0 <= v <= H and math.isfinite(v) for v in ys), (tag, e.attrib, e.text)
        bars = [e for e in root.iter(q + 'rect') if 'ch-bar' in e.get('class').split()]
        if spec['type'] != 'line':
            assert len(bars) == len(spec['categories']) * len(spec['series'])
            base = root.find('.//%sline[@class="ch-baseline"]' % q)
            for r in bars:  # positive bars start exactly at the baseline
                end = float(r.get('y')) + float(r.get('height')) if spec['type'] == 'bar' else float(r.get('x'))
                assert abs(end - float(base.get('y1' if spec['type'] == 'bar' else 'x1'))) < 0.05
        ticks = [float(e.text.replace(',', '')) for e in root.iter(q + 'text') if e.get('class') == 'ch-tick']
        assert max(ticks) >= max(v for s in spec['series'] for v in s['values'])
        if 'highlight' in spec:
            assert sum('ch-bar--hl' in r.get('class') for r in bars) == 1
        if spec['type'] == 'bar':  # no accent flag: the last series gets s1
            assert all('ch-bar--s1' in r.get('class') for r in bars[1::2])
    assert fmt(1200, 0) == '1,200' and fmt(-0.04, 1) == '0.0'
    assert nice_scale(0, 22, 4, False, False) == (0, 30, 10)
    small = {'type': 'bar', 'title': '비율', 'categories': ['A', 'B'], 'series': [{'values': [0.0001, 0.0002]}]}

    def labels(spec, cls='ch-value'):
        root = ET.fromstring(render(spec))
        return [e.text for e in root.iter(q + 'text') if e.get('class') == cls]

    assert labels(small) == ['0.0001', '0.0002']
    assert labels(small, 'ch-tick') == ['0.00000', '0.00005', '0.00010', '0.00015', '0.00020']
    precise = dict(small, series=[{'values': [0.01234, 0.03456]}])
    with contextlib.redirect_stderr(io.StringIO()) as err:
        assert labels(precise) == ['0.0123', '0.0346']
        assert 'rounded' in err.getvalue()
    with contextlib.redirect_stderr(io.StringIO()) as err:
        assert labels(dict(precise, decimals=2)) == ['0.01', '0.03']
        assert labels(dict(precise, valueLabels=False)) == []
        assert not err.getvalue()
    assert labels(dict(small, ticks=1, series=[{'values': [-1, 1]}]), 'ch-tick') == ['-1', '1']
    assert len(wrap('아주 긴 카테고리 이름', 100)) == 2
    good = cases[0]
    for bad in (dict(good, type='pie'), dict(good, series=[{'values': [1, 2]}]),
                dict(good, series=good['series'] * 2), dict(good, series=[{'values': [1, 2, 'x', 4]}])):
        try:
            render(bad)
        except SpecError:
            continue
        raise AssertionError('accepted bad spec: %r' % bad)


def main(argv=None):
    ap = argparse.ArgumentParser(description='JSON chart spec to inline SVG (bar | hbar | line).')
    ap.add_argument('spec', nargs='?', help='spec JSON path, or - for stdin')
    ap.add_argument('--out', help='write SVG here instead of stdout')
    ap.add_argument('--selftest', action='store_true', help='run built-in checks')
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        print('selftest ok')
        return 0
    if not a.spec:
        ap.error('spec path (or -) is required')
    try:
        if a.spec == '-':
            svg = render(json.load(sys.stdin))
        else:
            with open(a.spec, encoding='utf-8') as f:
                svg = render(json.load(f))
    except (SpecError, json.JSONDecodeError, OSError) as e:
        print('error: %s' % e, file=sys.stderr)
        return 1
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(svg)
    else:
        sys.stdout.write(svg)
    return 0


if __name__ == '__main__':
    sys.exit(main())
