#!/usr/bin/env python3
"""Turn a JSON diagram spec (flowchart / org tree / architecture) into an inline SVG snippet.

The SVG carries geometry and class names only. Colors, strokes and fonts come from the deck CSS.

    python3 diagram.py spec.json [--out out.svg]
    python3 diagram.py - < spec.json
    python3 diagram.py --selftest
"""
import argparse
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

NODE_FS, LABEL_FS = 28, 24   # keep in sync with .dg-text / .dg-edge-label / .dg-group-label in the deck CSS
LINE_H = 1.35
TEXT_PAD = 20                # horizontal text padding inside a node
LOOP_OUT = 40                # U routes run this far beyond the outermost box
RADIUS = 8                   # bend rounding
GROUP_PAD, GROUP_TOP = 24, 48
MARGIN = 24                  # empty border around the whole drawing
SIDES = {"top": (0, -1), "bottom": (0, 1), "left": (-1, 0), "right": (1, 0)}
KINDS = ("step", "decision", "terminal", "note")
ROUTES = ("auto", "h", "v", "hv", "vh")


class SpecError(Exception):
    pass


# ---------- text ----------

def char_em(ch):
    o = ord(ch)
    if ch == " ":
        return 0.3
    if o < 128:
        return 0.56 if ch.isalnum() else 0.35
    if 0x1100 <= o <= 0x11FF or 0x2E80 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or 0xF900 <= o <= 0xFAFF \
            or 0xFF00 <= o <= 0xFFEF:
        return 1.0
    return 0.56


def text_w(s, fs):
    return sum(char_em(c) for c in s) * fs


def wrap(text, maxw, fs):
    """Greedy wrap at spaces; '\\n' forces a break. Returns (lines, words wider than maxw)."""
    lines, wide = [], []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            if not word:
                continue
            if text_w(word, fs) > maxw:
                wide.append(word)
            trial = cur + " " + word if cur else word
            if cur and text_w(trial, fs) > maxw:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
    return lines, wide


def node_lines(n, box, warns):
    x, y, w, h = box
    maxw = w * 0.55 if n["kind"] == "decision" else w - 2 * TEXT_PAD
    lines, wide = wrap(n["label"], maxw, NODE_FS)
    for word in wide:
        warns.append("node %r: word %r is wider than the box" % (n["id"], word))
    lh = NODE_FS * LINE_H
    if n["kind"] == "decision":
        # each line box (ink ~0.8em tall) must sit inside the diamond |x|/(w/2) + |y|/(h/2) <= 1
        fits = all(text_w(l, NODE_FS) / w + (abs((i - (len(lines) - 1) / 2) * lh) + 0.4 * NODE_FS) / (h / 2) <= 1.0
                   for i, l in enumerate(lines))
    else:
        fits = NODE_FS * (1 + LINE_H * (len(lines) - 1)) + 24 <= h
    if not fits:
        warns.append("node %r: label (%d lines) overflows its %s shape; shorten it or raise cellHeight"
                     % (n["id"], len(lines), n["kind"]))
    return lines


# ---------- spec ----------

def is_int(v, lo=0):
    return isinstance(v, int) and not isinstance(v, bool) and v >= lo


def is_pair(v, lo):
    return isinstance(v, (list, tuple)) and len(v) == 2 and all(is_int(x, lo) for x in v)


def is_pos(v):
    # half-cell steps allowed, e.g. [1.5, 0] centers a parent over two children
    return (isinstance(v, (list, tuple)) and len(v) == 2
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0 and (x * 2) == int(x * 2) for x in v))


def parse(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("nodes"), list) or not spec["nodes"]:
        raise SpecError("spec must be an object with a non-empty 'nodes' list")
    nodes, index = [], {}
    for i, n in enumerate(spec["nodes"]):
        if not isinstance(n, dict) or n.get("id") in (None, ""):
            raise SpecError("node #%d: needs an 'id'" % i)
        nid = str(n["id"])
        if nid in index:
            raise SpecError("duplicate node id %r" % nid)
        if not is_pos(n.get("pos")):
            raise SpecError("node %r: missing or invalid 'pos' (expected [col, row], whole or half steps)" % nid)
        if not is_pair(n.get("span", [1, 1]), 1):
            raise SpecError("node %r: invalid 'span' (expected [cols, rows], each >= 1)" % nid)
        kind = n.get("kind", "step")
        if kind not in KINDS:
            raise SpecError("node %r: unknown kind %r (use %s)" % (nid, kind, ", ".join(KINDS)))
        if n.get("build") is not None and not is_int(n["build"]):
            raise SpecError("node %r: 'build' must be a non-negative integer" % nid)
        index[nid] = i
        nodes.append(dict(n, id=nid, i=i, kind=kind, span=list(n.get("span", [1, 1])),
                          label=str(n.get("label", ""))))

    edges = []
    for i, e in enumerate(spec.get("edges", [])):
        if not isinstance(e, dict):
            raise SpecError("edge #%d: must be an object" % i)
        for k in ("from", "to"):
            if str(e.get(k)) not in index:
                raise SpecError("edge #%d: unknown node id %r in '%s'" % (i, e.get(k), k))
        for k in ("fromSide", "toSide"):
            if k in e and e[k] not in SIDES:
                raise SpecError("edge #%d: %s must be one of %s" % (i, k, ", ".join(SIDES)))
        if e.get("route", "auto") not in ROUTES:
            raise SpecError("edge #%d: route must be one of %s" % (i, ", ".join(ROUTES)))
        edges.append(dict(e, **{"from": str(e["from"]), "to": str(e["to"])}))

    need = int(math.ceil(max(n["pos"][0] + n["span"][0] for n in nodes)))
    cols = spec.get("cols", need)
    if not is_int(cols, 1) or cols < need:
        raise SpecError("cols=%r but nodes need %d columns" % (cols, need))
    groups = []
    for i, g in enumerate(spec.get("groups", [])):
        if not isinstance(g, dict) or not is_pair(g.get("from"), 0) or not is_pair(g.get("to"), 0):
            raise SpecError("group #%d: needs 'from' and 'to' as [col, row]" % i)
        if max(g["from"][0], g["to"][0]) >= cols:
            raise SpecError("group #%d: column outside the %d-column grid" % (i, cols))
        groups.append(g)

    gap, width = spec.get("gap", [96, 72]), spec.get("width", 1664)
    cell_h = spec.get("cellHeight")
    if cell_h is None:
        # no cellHeight: size rows so the drawing fills about `height` px (default 460, the body under a title and lead)
        rows = int(math.ceil(max(n["pos"][1] + n["span"][1] for n in nodes)))
        try:
            cell_h = (float(spec.get("height", 460)) - float(gap[1]) * (rows - 1) - 60) / rows
        except (TypeError, ValueError, IndexError):
            cell_h = 112
        cell_h = max(96, min(180, cell_h))
    try:
        ok = width > 0 and cell_h > 0 and len(gap) == 2 and gap[0] >= 0 and gap[1] >= 0
    except TypeError:
        ok = False
    if not ok:
        raise SpecError("width and cellHeight must be positive numbers, gap a [x, y] pair")
    if spec.get("id"):
        prefix = re.sub(r"[^A-Za-z0-9_-]", "-", str(spec["id"]))
        prefix = prefix if re.match(r"[A-Za-z_]", prefix) else "dg-" + prefix
    else:
        raw = json.dumps(spec, sort_keys=True, ensure_ascii=False).encode("utf-8")
        prefix = "dg-" + hashlib.sha1(raw).hexdigest()[:6]
    return dict(nodes=nodes, byid={n["id"]: n for n in nodes}, edges=edges, groups=groups, cols=cols, gap=gap,
                width=width, cellHeight=cell_h, prefix=prefix, title=str(spec.get("title") or ""))


# ---------- geometry ----------

def sign(v):
    return (v > 0) - (v < 0)


def anchor(b, side):
    x, y, w, h = b
    return {"top": (x + w / 2, y), "bottom": (x + w / 2, y + h),
            "left": (x, y + h / 2), "right": (x + w, y + h / 2)}[side]


def pick_sides(e, b1, b2):
    dx, dy = (b2[0] + b2[2] / 2) - (b1[0] + b1[2] / 2), (b2[1] + b2[3] / 2) - (b1[1] + b1[3] / 2)
    hs = ("right", "left") if dx >= 0 else ("left", "right")
    vs = ("bottom", "top") if dy >= 0 else ("top", "bottom")
    route = e.get("route", "auto")
    if route == "auto":
        route = "h" if abs(dx) >= abs(dy) else "v"
    s1, s2 = {"h": hs, "v": vs, "hv": (hs[0], vs[1]), "vh": (vs[0], hs[1])}[route]
    return e.get("fromSide", s1), e.get("toSide", s2)


def route_points(s1, b1, s2, b2):
    p1, p2 = anchor(b1, s1), anchor(b2, s2)
    horiz1, horiz2 = s1 in ("left", "right"), s2 in ("left", "right")
    if s1 == s2:  # U route (loop-back)
        if s1 == "top":
            y = min(b1[1], b2[1]) - LOOP_OUT
        elif s1 == "bottom":
            y = max(b1[1] + b1[3], b2[1] + b2[3]) + LOOP_OUT
        else:
            x = min(b1[0], b2[0]) - LOOP_OUT if s1 == "left" else max(b1[0] + b1[2], b2[0] + b2[2]) + LOOP_OUT
            return [p1, (x, p1[1]), (x, p2[1]), p2]
        return [p1, (p1[0], y), (p2[0], y), p2]
    if horiz1 != horiz2:  # L route
        return [p1, (p2[0], p1[1]) if horiz1 else (p1[0], p2[1]), p2]
    if horiz1:  # opposite sides: Z route, collapses to a straight line when aligned
        mx = (p1[0] + p2[0]) / 2
        return [p1, (mx, p1[1]), (mx, p2[1]), p2]
    my = (p1[1] + p2[1]) / 2
    return [p1, (p1[0], my), (p2[0], my), p2]


def simplify(pts):
    out = []
    for p in ((round(x, 1), round(y, 1)) for x, y in pts):
        if out and p == out[-1]:
            continue
        if len(out) >= 2 and (out[-2][0] == out[-1][0] == p[0] or out[-2][1] == out[-1][1] == p[1]):
            out[-1] = p
        else:
            out.append(p)
    return out


def heads_ok(pts, s1, s2):
    """First segment leaves along s1's normal, last one enters against s2's normal."""
    (ax, ay), (bx, by) = pts[0], pts[1]
    (cx, cy), (dx, dy) = pts[-2], pts[-1]
    return ((bx - ax) * SIDES[s1][0] + (by - ay) * SIDES[s1][1] > 0
            and (dx - cx) * SIDES[s2][0] + (dy - cy) * SIDES[s2][1] < 0)


def seg_len(seg):
    (ax, ay), (bx, by) = seg
    return abs(bx - ax) + abs(by - ay)


def crosses(a, b, box, eps=1.0):
    """Axis-aligned segment a-b enters the box interior (touching the border is fine)."""
    x, y, w, h = box
    return (min(a[0], b[0]) < x + w - eps and max(a[0], b[0]) > x + eps
            and min(a[1], b[1]) < y + h - eps and max(a[1], b[1]) > y + eps)


def path_d(pts):
    d = ["M%s,%s" % (f(pts[0][0]), f(pts[0][1]))]
    for (ax, ay), (bx, by), (cx, cy) in zip(pts, pts[1:], pts[2:]):
        r = min(RADIUS, seg_len(((ax, ay), (bx, by))) / 2, seg_len(((bx, by), (cx, cy))) / 2)
        ux, uy, vx, vy = sign(bx - ax), sign(by - ay), sign(cx - bx), sign(cy - by)
        d.append("L%s,%s Q%s,%s %s,%s" % (f(bx - ux * r), f(by - uy * r), f(bx), f(by),
                                          f(bx + vx * r), f(by + vy * r)))
    d.append("L%s,%s" % (f(pts[-1][0]), f(pts[-1][1])))
    return " ".join(d)


def layout(sp, side, top, warns):
    W, (gx, gy), ch, cols = sp["width"], sp["gap"], sp["cellHeight"], sp["cols"]
    cw = (W - 2 * side - gx * (cols - 1)) / cols
    if cw < 60:
        raise SpecError("width %s is too small for %d columns" % (W, cols))

    def cell(c, r, sc=1, sr=1):
        return (side + c * (cw + gx), top + r * (ch + gy), cw * sc + gx * (sc - 1), ch * sr + gy * (sr - 1))

    nodes = sp["nodes"]
    boxes = {n["id"]: cell(n["pos"][0], n["pos"][1], *n["span"]) for n in nodes}
    texts = {n["id"]: node_lines(n, boxes[n["id"]], warns) for n in nodes if n["label"]}
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            (ax, ay, aw, ah), (bx, by, bw, bh) = boxes[a["id"]], boxes[b["id"]]
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                warns.append("nodes %r and %r overlap" % (a["id"], b["id"]))

    edges = []
    for i, e in enumerate(sp["edges"]):
        b1, b2 = boxes[e["from"]], boxes[e["to"]]
        s1, s2 = pick_sides(e, b1, b2)
        pts = simplify(route_points(s1, b1, s2, b2))
        name = "edge %s->%s" % (e["from"], e["to"])
        if len(pts) < 2 or not heads_ok(pts, s1, s2):
            warns.append("%s: route (%s to %s) doubles back through a node; set route or fromSide/toSide"
                         % (name, s1, s2))
            pts = pts if len(pts) >= 2 else [pts[0], pts[0]]
        hit = []
        for n in nodes:
            if n["id"] not in (e["from"], e["to"]) and n["id"] not in hit \
                    and any(crosses(a, b, boxes[n["id"]]) for a, b in zip(pts, pts[1:])):
                hit.append(n["id"])
                warns.append("%s passes through node %r" % (name, n["id"]))
        lab = None
        if e.get("label"):
            seg = max(zip(pts, pts[1:]), key=seg_len)
            mx, my = (seg[0][0] + seg[1][0]) / 2, (seg[0][1] + seg[1][1]) / 2
            lines = str(e["label"]).split("\n")
            tw = max(text_w(l, LABEL_FS) for l in lines) + 24
            th = LABEL_FS * (1 + LINE_H * (len(lines) - 1)) + 12
            if (tw if seg[0][1] == seg[1][1] else th) > seg_len(seg) - 24:
                warns.append("%s: label %r is longer than its segment and may cover the arrow; widen gap"
                             % (name, e["label"]))
            # sit beside the line (above a horizontal run, right of a vertical one) so a flow dot on the line stays
            # visible; runs outside the node band (loop-backs) keep the label centered on the line
            band = [boxes[n["id"]] for n in nodes]
            band_top, bottom = min(b[1] for b in band), max(b[1] + b[3] for b in band)
            right = max(b[0] + b[2] for b in band)
            # the gap clears the pulse radius (r=7) plus a little air, or the label background hides half the dot
            if seg[0][1] == seg[1][1] and band_top <= my <= bottom:
                my -= th / 2 + 10
            elif seg[0][0] == seg[1][0] and mx < right:
                mx += tw / 2 + 12
            lab = dict(lines=lines, cx=mx, cy=my, rect=(mx - tw / 2, my - th / 2, tw, th))
            lx, ly, lw, lh = lab["rect"]
            for n in nodes:
                bx, by, bw, bh = boxes[n["id"]]
                if lx < bx + bw - 2 and bx + 2 < lx + lw and ly < by + bh - 2 and by + 2 < ly + lh:
                    warns.append("%s: label %r covers node %r; move the edge or widen gap" % (name, e["label"], n["id"]))
        edges.append(dict(e, i=i, pts=pts, lab=lab))
    shared_segments(edges, warns)

    groups = []
    for g in sp["groups"]:
        c0, c1 = sorted((g["from"][0], g["to"][0]))
        r0, r1 = sorted((g["from"][1], g["to"][1]))
        x0, y0 = cell(c0, r0)[:2]
        x1, y1, w1, h1 = cell(c1, r1)
        L, T, R, B = x0 - GROUP_PAD, y0 - GROUP_TOP, x1 + w1 + GROUP_PAD, y1 + h1 + GROUP_PAD

        def inside(nid):
            (c, r), (sc, sr) = sp["byid"][nid]["pos"], sp["byid"][nid]["span"]
            return c0 <= c and c + sc - 1 <= c1 and r0 <= r and r + sr - 1 <= r1

        # a group also wraps its internal edges (e.g. a loop-back), so its border never hugs them
        for e in edges:
            if inside(e["from"]) and inside(e["to"]):
                for px, py in e["pts"]:
                    L, T, R, B = min(L, px - GROUP_PAD), min(T, py - GROUP_TOP), max(R, px + GROUP_PAD), max(B, py + GROUP_PAD)
                if e["lab"]:
                    lx, ly, lw, lh = e["lab"]["rect"]
                    L, R, B = min(L, lx - GROUP_PAD), max(R, lx + lw + GROUP_PAD), max(B, ly + lh + GROUP_PAD)
        groups.append(dict(label=str(g.get("label", "")).replace("\n", " "), rect=(L, T, R - L, B - T)))

    xs, ys = [], []

    def add(x, y, w=0, h=0):
        xs.extend((x, x + w))
        ys.extend((y, y + h))

    for b in boxes.values():
        add(*b)
    for e in edges:
        for px, py in e["pts"]:
            add(px - 8, py - 8, 16, 16)  # arrowhead / pulse radius
        if e["lab"]:
            add(*e["lab"]["rect"])
    for g in groups:
        x, y, w, h = g["rect"]
        add(x, y, w, h)
        add(x + 20, y + 32 - LABEL_FS, text_w(g["label"], LABEL_FS), LABEL_FS)
    return dict(boxes=boxes, texts=texts, edges=edges, groups=groups, bbox=(min(xs), min(ys), max(xs), max(ys)))


# ---------- output ----------

def f(v):
    if not math.isfinite(v):
        raise ValueError("non-finite coordinate")
    r = round(v, 1) + 0.0  # + 0.0 turns -0.0 into 0.0
    return str(int(r)) if r == int(r) else "%.1f" % r


def esc(s):
    return escape(str(s), {'"': "&quot;"})


def text_el(cls, lines, cx, cy, fs):
    lh = fs * LINE_H
    y0 = cy - lh * (len(lines) - 1) / 2 + fs * 0.35  # 0.35em puts the glyph middle on the line center
    spans = "".join('<tspan x="%s" y="%s">%s</tspan>' % (f(cx), f(y0 + i * lh), esc(l)) for i, l in enumerate(lines))
    return '<text class="%s" text-anchor="middle">%s</text>' % (cls, spans)



def shared_segments(edges, warns):
    """Two edges that run along the same line read as one connection (A to C instead of A to B, B to C).
    Edges that leave the same node or enter the same node may share a trunk on purpose (org chart bus)."""
    def segs(pts):
        return [(a, b) for a, b in zip(pts, pts[1:]) if seg_len((a, b)) > 1]
    for i, e in enumerate(edges):
        for f in edges[i + 1:]:
            if e["from"] == f["from"] or e["to"] == f["to"]:
                continue
            hit = False
            for a1, b1 in segs(e["pts"]):
                for a2, b2 in segs(f["pts"]):
                    if abs(a1[1] - b1[1]) < 1 and abs(a2[1] - b2[1]) < 1 and abs(a1[1] - a2[1]) < 2:
                        lo, hi = max(min(a1[0], b1[0]), min(a2[0], b2[0])), min(max(a1[0], b1[0]), max(a2[0], b2[0]))
                        hit = hit or hi - lo > 8
                    elif abs(a1[0] - b1[0]) < 1 and abs(a2[0] - b2[0]) < 1 and abs(a1[0] - a2[0]) < 2:
                        lo, hi = max(min(a1[1], b1[1]), min(a2[1], b2[1])), min(max(a1[1], b1[1]), max(a2[1], b2[1]))
                        hit = hit or hi - lo > 8
            if hit:
                warns.append("edges %s->%s and %s->%s run along the same line; move a node or set route/fromSide"
                             % (e["from"], e["to"], f["from"], f["to"]))

def order_attrs(sp, *ids):
    # an edge appears with the later of its two ends, so a loop-back edge never shows before its source
    ns = [sp["byid"][i] for i in ids]
    s = ' data-order="%d"' % max(n["i"] for n in ns)
    builds = [n["build"] for n in ns if n.get("build") is not None]
    return s + (' data-build="%d"' % max(builds) if builds else "")


def render(sp, sc, height):
    p, W, title = sp["prefix"], sp["width"], esc(sp["title"])
    o = ['<svg class="diagram-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s" '
         'role="img" aria-label="%s">' % (f(W), f(height), f(W), f(height), title),
         "  <title>%s</title>" % title,
         '  <defs><marker id="%s-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" '
         'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path class="dg-arrow" d="M0,0 L10,5 L0,10 z"/>'
         "</marker></defs>" % p,
         '  <g class="dg-groups">']
    for g in sc["groups"]:
        x, y, w, h = g["rect"]
        o.append('    <rect class="dg-group" x="%s" y="%s" width="%s" height="%s"/>' % (f(x), f(y), f(w), f(h)))
        if g["label"]:
            o.append('    <text class="dg-group-label" x="%s" y="%s">%s</text>' % (f(x + 20), f(y + 32), esc(g["label"])))
    o.append('  </g>\n  <g class="dg-edges">')
    labels, pulses = [], []
    for e in sc["edges"]:
        eid = "%s-e%d" % (p, e["i"])
        rel = ' data-from="%s" data-to="%s"%s' % (esc(e["from"]), esc(e["to"]), order_attrs(sp, e["from"], e["to"]))
        cls = "dg-edge dg-edge--dashed" if e.get("style") == "dashed" else "dg-edge"
        start = ' marker-start="url(#%s-arrow)"' % p if e.get("both") else ""
        # pathLength="1" lets solid edges draw on; on a dashed edge it would rescale the dash pattern into one solid dash
        plen = "" if e.get("style") == "dashed" else ' pathLength="1"'
        o.append('    <path id="%s" class="%s" d="%s" fill="none"%s marker-end="url(#%s-arrow)"%s%s/>'
                 % (eid, cls, path_d(e["pts"]), plen, p, start, rel))
        if e["lab"]:
            x, y, w, h = e["lab"]["rect"]
            labels.append('    <g class="dg-edge-label-g"%s><rect class="dg-edge-label-bg" x="%s" y="%s" width="%s" '
                          'height="%s"/>%s</g>' % (rel, f(x), f(y), f(w), f(h),
                                                   text_el("dg-edge-label", e["lab"]["lines"], e["lab"]["cx"],
                                                           e["lab"]["cy"], LABEL_FS)))
        if e.get("flow"):
            pulses.append('  <circle class="dg-pulse" r="7"%s><animateMotion dur="2.4s" repeatCount="indefinite" '
                          'rotate="auto"><mpath href="#%s"/></animateMotion></circle>' % (rel, eid))
    o.append('  </g>')
    o.extend(pulses)  # under nodes and labels, so a moving dot never covers text
    o.append('  <g class="dg-nodes">')
    for n in sp["nodes"]:
        x, y, w, h = sc["boxes"][n["id"]]
        build = ' data-build="%d"' % n["build"] if n.get("build") is not None else ""
        o.append('    <g class="dg-node-g" data-id="%s" data-order="%d"%s>' % (esc(n["id"]), n["i"], build))
        mods = "".join(" dg-node--" + m for m in ("accent", "muted") if n.get(m))
        if n["kind"] == "decision":
            pts = [(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)]
            o.append('      <polygon class="dg-node dg-node--decision%s" points="%s"/>'
                     % (mods, " ".join("%s,%s" % (f(a), f(b)) for a, b in pts)))
        elif n["kind"] != "note":
            kind = " dg-node--terminal" if n["kind"] == "terminal" else ""
            o.append('      <rect class="dg-node%s%s" x="%s" y="%s" width="%s" height="%s"/>'
                     % (kind, mods, f(x), f(y), f(w), f(h)))
        if n["id"] in sc["texts"]:
            cls = "dg-text" + (" dg-text--accent" if n.get("accent") else "") \
                + (" dg-text--muted" if n.get("muted") or n["kind"] == "note" else "")
            o.append("      " + text_el(cls, sc["texts"][n["id"]], x + w / 2, y + h / 2, NODE_FS))
        o.append("    </g>")
    o.append('  </g>\n  <g class="dg-labels">')
    o.extend(labels)
    o.append("  </g>")
    o.append("</svg>")
    return "\n".join(o) + "\n"


def build(spec):
    """Return (svg_text, warnings)."""
    sp = parse(spec)
    warns = [] if sp["title"] else ["no 'title'; the SVG has an empty accessible name"]
    side = MARGIN  # grow the side padding until loop-backs, groups and labels fit inside the fixed width
    for _ in range(5):
        x0, y0, x1, y1 = layout(sp, side, 0, [])["bbox"]
        need = MARGIN + max(0, side - x0, x1 - (sp["width"] - side))
        if need <= side + 0.5:
            break
        side = need
    scene = layout(sp, side, MARGIN - y0, warns)
    return render(sp, scene, y1 - y0 + 2 * MARGIN), warns


# ---------- selftest ----------

FLOW = {
    "id": "approval", "title": "결재 흐름", "cols": 4,
    "nodes": [
        {"id": "a", "label": "요청 접수", "pos": [0, 0], "kind": "terminal"},
        {"id": "b", "label": "금액 100만 원 이상?", "pos": [1, 0], "kind": "decision"},
        {"id": "c", "label": "팀장 승인", "pos": [2, 0]},
        {"id": "d", "label": "자동 승인", "pos": [1, 1], "accent": True},
        {"id": "e", "label": "외부 결제 대행", "pos": [3, 0], "muted": True, "span": [1, 2]},
        {"id": "n", "label": "영업일 기준 2일", "pos": [2, 1], "kind": "note"},
    ],
    "edges": [
        {"from": "a", "to": "b"},
        {"from": "b", "to": "c", "label": "예"},
        {"from": "b", "to": "d", "label": "아니오", "route": "v"},
        {"from": "c", "to": "a", "fromSide": "top", "toSide": "top", "label": "반려", "style": "dashed"},
        {"from": "c", "to": "e", "flow": True, "both": False},
    ],
    "groups": [{"label": "사내 시스템", "from": [0, 0], "to": [2, 1]}],
}
ORG = {
    "title": "조직도",
    "nodes": [
        {"id": "ceo", "label": "대표이사", "pos": [1, 0], "kind": "terminal"},
        {"id": "dev", "label": "개발본부", "pos": [0, 1]},
        {"id": "biz", "label": "사업본부", "pos": [1, 1]},
        {"id": "ops", "label": "경영지원", "pos": [2, 1], "muted": True},
        {"id": "fe", "label": "프론트엔드 팀", "pos": [0, 2], "build": 2},
    ],
    "edges": [{"from": "ceo", "to": t, "route": "v"} for t in ("dev", "biz", "ops")] + [{"from": "dev", "to": "fe"}],
}
ARCH = {
    "id": "arch", "title": "시스템 구성", "gap": [120, 72],
    "nodes": [
        {"id": "web", "label": "Web App", "pos": [0, 0]},
        {"id": "app", "label": "Mobile App", "pos": [0, 1]},
        {"id": "gw", "label": "API Gateway", "pos": [1, 0], "span": [1, 2], "accent": True},
        {"id": "svc", "label": "Order Service", "pos": [2, 0]},
        {"id": "pay", "label": "Payment Service", "pos": [2, 1]},
        {"id": "db", "label": "PostgreSQL", "pos": [3, 0], "kind": "terminal"},
        {"id": "pg", "label": "PG사", "pos": [3, 1], "muted": True},
    ],
    "edges": [
        {"from": "web", "to": "gw"}, {"from": "app", "to": "gw"},
        {"from": "gw", "to": "svc"}, {"from": "gw", "to": "pay"},
        {"from": "svc", "to": "db", "both": True},
        {"from": "pay", "to": "pg", "style": "dashed", "flow": True, "label": "결제"},
    ],
    "groups": [{"label": "Client", "from": [0, 0], "to": [0, 1]}, {"label": "Backend", "from": [1, 0], "to": [2, 1]}],
}


def selftest():
    for spec in (FLOW, ORG, ARCH):
        svg, warns = build(spec)
        assert not [w for w in warns if "overlap" in w or "passes through" in w or "doubles back" in w], warns
        root = ET.fromstring(svg)
        W, H = (float(v) for v in root.get("viewBox").split()[2:])
        assert W == spec.get("width", 1664)
        els = list(root.iter())
        cls = lambda el: (el.get("class") or "").split()
        assert sum("dg-node-g" in cls(el) for el in els) == len(spec["nodes"])
        node_tops = []
        for el in els:
            tag, nums = el.tag.split("}")[-1], []
            if tag == "path" and "dg-edge" in cls(el):
                d = el.get("d")
                assert "nan" not in d.lower() and el.get("data-from") and el.get("data-to"), el.attrib
                nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", d)]
            elif tag == "polygon":
                nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", el.get("points"))]
            elif tag == "rect":
                x, y, w, h = (float(el.get(k)) for k in ("x", "y", "width", "height"))
                nums = [x, y, x + w, y + h]
            if tag in ("rect", "polygon") and "dg-node" in cls(el):
                node_tops.append(min(nums[1::2]))
            for x, y in zip(nums[::2], nums[1::2]):
                assert 0 <= x <= W and 0 <= y <= H, (tag, x, y, W, H)
        if spec is FLOW:  # loop-back c->a must run above every node
            loop = next(el for el in els if el.get("id") == "approval-e3")
            assert min(float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", loop.get("d"))[1::2]) < min(node_tops)
            assert root.find(".//{http://www.w3.org/2000/svg}circle").get("data-to") == "e"
    # a straight edge over a node in between is reported
    _, warns = build({"title": "t", "nodes": [{"id": k, "label": k, "pos": [i, 0]} for i, k in enumerate("abc")],
                      "edges": [{"from": "a", "to": "c"}]})
    assert any("passes through node 'b'" in w for w in warns), warns
    for bad in ({"nodes": [{"id": "a", "pos": [0, 0]}], "edges": [{"from": "a", "to": "x"}]},
                {"nodes": [{"id": "a", "pos": [0, 0]}, {"id": "a", "pos": [1, 0]}]},
                {"nodes": [{"id": "a"}]}):
        try:
            build(bad)
        except SpecError:
            continue
        raise AssertionError("accepted invalid spec %r" % bad)

    # half-step positions center a parent over two children; loop-back edges appear with their source
    svg, _ = build({"title": "t", "nodes": [{"id": "p", "label": "P", "pos": [0.5, 0]},
                                             {"id": "a", "label": "A", "pos": [0, 1]}, {"id": "b", "label": "B", "pos": [1, 1]}],
                    "edges": [{"from": "p", "to": "a", "route": "v"}, {"from": "p", "to": "b", "route": "v"},
                              {"from": "b", "to": "p", "fromSide": "right", "toSide": "right"}]})
    root = ET.fromstring(svg)
    rects = {g.get("data-id"): g.find("{http://www.w3.org/2000/svg}rect") for g in root.iter("{http://www.w3.org/2000/svg}g") if g.get("data-id")}
    cx = lambda r: float(r.get("x")) + float(r.get("width")) / 2
    assert abs(cx(rects["p"]) - (cx(rects["a"]) + cx(rects["b"])) / 2) < 0.5
    back = [e for e in root.iter("{http://www.w3.org/2000/svg}path") if e.get("data-from") == "b"][0]
    assert back.get("data-order") == "2", back.get("data-order")

    # two edges sharing a vertical run (app->api and api->db) read as app->db and are reported
    _, warns = build({"title": "t", "nodes": [{"id": "app", "label": "app", "pos": [0, 1]}, {"id": "api", "label": "api", "pos": [1, 0]},
                                               {"id": "db", "label": "db", "pos": [2, 1]}],
                      "edges": [{"from": "app", "to": "api", "route": "hv"}, {"from": "api", "to": "db", "route": "vh"}]})
    assert any("run along the same line" in w for w in warns), warns
    # dashed edges keep their dash pattern: no pathLength (it would stretch one dash over the whole edge)
    svg, _ = build({"title": "t", "nodes": [{"id": "a", "label": "A", "pos": [0, 0]}, {"id": "b", "label": "B", "pos": [1, 0]}],
                    "edges": [{"from": "a", "to": "b", "style": "dashed"}, {"from": "b", "to": "a", "fromSide": "top", "toSide": "top"}]})
    paths = [e for e in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}path") if "dg-edge" in (e.get("class") or "")]
    assert [e.get("pathLength") for e in paths] == [None, "1"], [e.get("pathLength") for e in paths]
    # without cellHeight the rows grow so a two-row drawing fills roughly the default 460px
    svg, _ = build({"title": "t", "nodes": [{"id": "a", "label": "A", "pos": [0, 0]}, {"id": "b", "label": "B", "pos": [0, 1]}],
                    "edges": [{"from": "a", "to": "b"}]})
    assert 400 <= float(ET.fromstring(svg).get("height")) <= 520, ET.fromstring(svg).get("height")
    # A labeled edge must not shift the grid origin when the first row is empty.
    svg, _ = build({"title": "t", "nodes": [{"id": "a", "pos": [0, 1]}, {"id": "b", "pos": [1, 1]}],
                    "edges": [{"from": "a", "to": "b", "label": "yes"}],
                    "groups": [{"from": [0, 1], "to": [1, 1], "label": "group"}]})
    tops = {r.get("class"): float(r.get("y")) for r in ET.fromstring(svg).iter("{http://www.w3.org/2000/svg}rect")}
    assert tops["dg-group"] + GROUP_TOP == tops["dg-node"], tops

def main(argv=None):
    ap = argparse.ArgumentParser(description="Render a diagram JSON spec to an inline SVG snippet.")
    ap.add_argument("spec", nargs="?", help="spec JSON file, or - to read stdin")
    ap.add_argument("--out", help="write the SVG here instead of stdout")
    ap.add_argument("--selftest", action="store_true", help="run built-in checks")
    a = ap.parse_args(argv)
    if a.selftest:
        selftest()
        print("selftest ok")
        return 0
    if not a.spec:
        ap.error("a spec path (or -) is required")
    try:
        if a.spec == "-":
            raw = sys.stdin.read()
        else:
            with open(a.spec, encoding="utf-8") as fh:
                raw = fh.read()
        svg, warns = build(json.loads(raw))
    except (OSError, json.JSONDecodeError, SpecError) as ex:
        print("error: %s%s" % ("invalid JSON: " if isinstance(ex, json.JSONDecodeError) else "", ex), file=sys.stderr)
        return 1
    for w in warns:
        print("warning: " + w, file=sys.stderr)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(svg)
    else:
        sys.stdout.write(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
