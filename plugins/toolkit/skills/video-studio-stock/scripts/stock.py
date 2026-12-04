#!/usr/bin/env python3
"""Stock footage and stills for video-studio scenes: search, thumbs, rank, fetch, credits.

Stdlib only plus ffmpeg/ffprobe. Written from the public API docs of each source.
Paths are relative to the current directory (run it from videos/<slug>/).
"""
import argparse, json, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request
from pathlib import Path

UA = "video-studio-stock/0.1 (ggyul-skills; stock footage for video scenes)"
KEYLESS = ["wikimedia", "nasa", "archive", "openverse"]
KEYED = {"pexels": "PEXELS_API_KEY", "pixabay": "PIXABAY_API_KEY"}
ZOOM = 0.08          # Ken Burns push: scale at the last frame is 1 + ZOOM
KB_OVERSAMPLE = 4    # zoompan rounds x/y to input pixels; oversampling keeps the push smooth
MIN_SPEED = 0.8      # slowest slow-down for a source shorter than the scene


# ---------- pure helpers (self-tested) ----------

NC_ND = re.compile(r"(\bnc\b|-nc\b|-nc-|noncommercial|non-commercial|\bnd\b|-nd\b|noderiv)")


def classify_license(name, url=""):
    """Return (label, share_alike) for a reuse-safe license, or None to drop it."""
    s = f"{name or ''} {url or ''}".lower().replace("_", " ")
    if not s.strip() or NC_ND.search(s):
        return None
    ver = re.search(r"(\d\.\d)", s)
    v = f" {ver.group(1)}" if ver else ""
    if "publicdomain/zero" in s or re.search(r"\bcc0\b|cc-zero", s):
        return ("CC0", False)
    if re.search(r"public ?domain|\bpdm\b|\bpd\b|\bpd-", s):
        return ("Public domain", False)
    if re.search(r"by-sa|by sa", s):
        return (f"CC BY-SA{v}", True)
    if re.search(r"\bcc by\b|licenses/by/|^cc by|\bcc-by\b", s) or s.split()[:2] == ["cc", "by"]:
        return (f"CC BY{v}", False)
    if "pexels" in s:
        return ("Pexels License", False)
    if "pixabay" in s:
        return ("Pixabay Content License", False)
    return None


def fit_plan(src, want, start=None):
    """How to fill `want` seconds from a `src`-second video.
    Returns {start, speed, pad}: trim at start (centered by default, skipping intro and outro cards),
    or slow down to at most MIN_SPEED and freeze the last frame for the rest."""
    if src >= want:
        s = (src - want) / 2 if start is None else min(max(start, 0.0), src - want)
        return {"start": round(s, 3), "speed": 1.0, "pad": 0.0}
    speed = max(src / want, MIN_SPEED)
    return {"start": 0.0, "speed": round(speed, 4), "pad": round(want - src / speed, 3)}


def kenburns_filter(w, h, fps, frames):
    k = KB_OVERSAMPLE
    last = max(frames - 1, 1)
    return (f"scale={w*k}:{h*k}:force_original_aspect_ratio=increase,crop={w*k}:{h*k},"
            f"zoompan=z='1+{ZOOM}*on/{last}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2'"
            f":d={frames}:s={w}x{h}:fps={fps},setsar=1,scale=out_range=tv")


def video_filter(w, h, fps, plan):
    f = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1"
    if plan["speed"] != 1.0:
        f += f",setpts=PTS/{plan['speed']}"
    f += f",fps={fps}"
    if plan["pad"] > 0:
        f += f",tpad=stop_mode=clone:stop_duration={plan['pad'] + 1}"
    return f


def safe_id(source, native):
    return f"{source}-" + re.sub(r"[^A-Za-z0-9._-]+", "_", str(native))[:80]


def strip_html(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s or "")).strip()


def attribution(c):
    who = f" by {c['creator']}" if c.get("creator") else ""
    lic = c["license"] + (f" ({c['license_url']})" if c.get("license_url") else "")
    return f"\"{c['title']}\"{who}, {lic}, via {c['source']}"


# ---------- network ----------

def get(url, headers=None, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if raw else json.loads(data)


def download(url, dest, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    tmp = Path(str(dest) + ".part")
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.replace(dest)
    return dest


def cand(source, native, kind, title, url, thumb, page, lic, lic_url, creator,
         duration=None, width=None, height=None):
    ok = classify_license(lic, lic_url)
    if not ok or not url:
        return None
    c = {"source": source, "id": safe_id(source, native), "kind": kind, "title": strip_html(title) or str(native),
         "url": url, "thumb": thumb, "page": page, "duration": duration, "width": width, "height": height,
         "license": ok[0], "share_alike": ok[1], "license_url": lic_url or "", "creator": strip_html(creator)}
    c["attribution"] = attribution(c)
    return c


# ---------- sources: each returns candidates already license-filtered ----------

def s_wikimedia(q, kind, n):
    p = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": min(n * 2, 50),
         "gsrsearch": f"{q} filetype:{'video' if kind == 'video' else 'bitmap'}",
         "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 640}
    d = get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))
    out = []
    pages = sorted(d.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]
        mime = ii.get("mime", "")
        if kind == "image" and mime not in ("image/jpeg", "image/png", "image/webp"):
            continue
        if kind == "video" and not re.match(r"(video/|application/ogg)", mime):
            continue
        em = {k: v.get("value", "") for k, v in ii.get("extmetadata", {}).items()}
        out.append(cand("wikimedia", pg.get("pageid"), kind, pg.get("title", "").removeprefix("File:"),
                        ii.get("url"), ii.get("thumburl"), ii.get("descriptionurl"),
                        em.get("LicenseShortName", ""), em.get("LicenseUrl", ""), em.get("Artist", ""),
                        ii.get("duration"), ii.get("width"), ii.get("height")))
    return out


def s_nasa(q, kind, n):
    d = get("https://images-api.nasa.gov/search?" + urllib.parse.urlencode(
        {"q": q, "media_type": kind, "page_size": min(n, 100)}))
    out = []
    for it in d.get("collection", {}).get("items", []):
        m = (it.get("data") or [{}])[0]
        links = it.get("links") or []
        thumb = next((l["href"] for l in links if l.get("rel") == "preview"), links[0]["href"] if links else None)
        canon = next((l for l in links if l.get("rel") == "canonical"), {})
        nid = m.get("nasa_id")
        # NASA media is not copyrighted unless noted; the credit line names the center or creator.
        out.append(cand("nasa", nid, kind, m.get("title"), it.get("href"), thumb,
                        f"https://images.nasa.gov/details/{urllib.parse.quote(nid or '')}",
                        "public domain (NASA media guidelines)", "https://www.nasa.gov/nasa-brand-center/images-and-media/",
                        m.get("secondary_creator") or m.get("photographer") or f"NASA {m.get('center', '')}".strip(),
                        None, canon.get("width"), canon.get("height")))
    return out


def s_archive(q, kind, n):
    if kind != "video":
        return []
    p = [("q", f"({q}) AND mediatype:movies AND licenseurl:*"), ("rows", min(n * 2, 100)), ("output", "json")]
    p += [("fl[]", f) for f in ("identifier", "title", "creator", "licenseurl")]
    d = get("https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(p))
    out = []
    for doc in d.get("response", {}).get("docs", []):
        i = doc["identifier"]
        cr = doc.get("creator")
        out.append(cand("archive", i, kind, doc.get("title"), f"https://archive.org/metadata/{i}",
                        f"https://archive.org/services/img/{i}", f"https://archive.org/details/{i}",
                        doc.get("licenseurl", ""), doc.get("licenseurl", ""),
                        ", ".join(cr) if isinstance(cr, list) else cr or ""))
    return out


def s_openverse(q, kind, n):
    if kind != "image":
        return []
    d = get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(
        {"q": q, "page_size": min(n, 20), "license_type": "commercial,modification"}))
    return [cand("openverse", r["id"], kind, r.get("title"), r.get("url"), r.get("thumbnail"),
                 r.get("foreign_landing_url"), f"cc {r.get('license', '')} {r.get('license_version') or ''}",
                 r.get("license_url", ""), r.get("creator", ""), None, r.get("width"), r.get("height"))
            for r in d.get("results", [])]


def s_pexels(q, kind, n):
    h = {"Authorization": os.environ["PEXELS_API_KEY"]}
    lic = ("Pexels License", "https://www.pexels.com/license/")
    if kind == "video":
        d = get("https://api.pexels.com/v1/videos/search?" + urllib.parse.urlencode({"query": q, "per_page": min(n, 80)}), h)
        out = []
        for v in d.get("videos", []):
            files = sorted((f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")),
                           key=lambda f: f["width"])
            best = next((f for f in files if f["width"] >= 1920), files[-1] if files else {})
            out.append(cand("pexels", v["id"], kind, v.get("url", "").rstrip("/").split("/")[-1], best.get("link"),
                            v.get("image"), v.get("url"), *lic, (v.get("user") or {}).get("name", ""),
                            v.get("duration"), best.get("width"), best.get("height")))
        return out
    d = get("https://api.pexels.com/v1/search?" + urllib.parse.urlencode({"query": q, "per_page": min(n, 80)}), h)
    return [cand("pexels", p["id"], kind, p.get("alt") or "", (p.get("src") or {}).get("original"),
                 (p.get("src") or {}).get("medium"), p.get("url"), *lic, p.get("photographer", ""),
                 None, p.get("width"), p.get("height")) for p in d.get("photos", [])]


def s_pixabay(q, kind, n):
    k = os.environ["PIXABAY_API_KEY"]
    lic = ("Pixabay Content License", "https://pixabay.com/service/license-summary/")
    if kind == "video":
        d = get("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": k, "q": q, "per_page": max(3, min(n, 200))}))
        out = []
        for h in d.get("hits", []):
            v = next((h["videos"][t] for t in ("large", "medium", "small") if (h.get("videos") or {}).get(t, {}).get("url")), {})
            out.append(cand("pixabay", h["id"], kind, h.get("tags", ""), v.get("url"), v.get("thumbnail"),
                            h.get("pageURL"), *lic, h.get("user", ""), h.get("duration"), v.get("width"), v.get("height")))
        return out
    d = get("https://pixabay.com/api/?" + urllib.parse.urlencode({"key": k, "q": q, "image_type": "photo", "per_page": max(3, min(n, 200))}))
    return [cand("pixabay", h["id"], kind, h.get("tags", ""), h.get("largeImageURL"), h.get("webformatURL"),
                 h.get("pageURL"), *lic, h.get("user", ""), None, h.get("imageWidth"), h.get("imageHeight"))
            for h in d.get("hits", [])]


SOURCES = {"wikimedia": s_wikimedia, "nasa": s_nasa, "archive": s_archive, "openverse": s_openverse,
           "pexels": s_pexels, "pixabay": s_pixabay}


def resolve(c):
    """Direct media URL. NASA and archive.org candidates point at a listing until fetch time."""
    if c["source"] == "nasa":
        files = [u.replace("http://", "https://") for u in get(c["url"])]
        prefs = ["~large.mp4", "~orig.mp4", "~medium.mp4"] if c["kind"] == "video" else ["~orig.jpg", "~large.jpg", "~orig.png"]
        return next((u for p in prefs for u in files if u.endswith(p)), None)
    if c["source"] == "archive":
        d = get(c["url"])
        vids = [f for f in d.get("files", []) if f.get("name", "").endswith(".mp4")]
        if not vids:
            return None
        best = max(vids, key=lambda f: int(f.get("width") or 0))
        return f"https://archive.org/download/{c['url'].rsplit('/', 1)[1]}/{urllib.parse.quote(best['name'])}"
    return c["url"]


# ---------- commands ----------

def load(p):
    return json.loads(Path(p).read_text())


def summary(cands):
    by_src, by_lic = {}, {}
    for c in cands:
        by_src[c["source"]] = by_src.get(c["source"], 0) + 1
        by_lic[c["license"]] = by_lic.get(c["license"], 0) + 1
    return by_src, by_lic


def cmd_search(a):
    out = Path(a.out)
    prev = load(out)["candidates"] if out.exists() else []
    seen = {c["id"] for c in prev}
    new, notes = [], []
    for s in a.sources.split(","):
        s = s.strip()
        if s not in SOURCES:
            sys.exit(f"unknown source {s}; known: {', '.join(SOURCES)}")
        if s in KEYED and not os.environ.get(KEYED[s]):
            notes.append(f"{s}: skipped, {KEYED[s]} not set")
            continue
        try:
            got = SOURCES[s](a.query, a.kind, a.limit)
        except Exception as e:  # one dead source must not sink the search
            notes.append(f"{s}: error {e}")
            continue
        kept = [c for c in got if c and c["id"] not in seen][: a.limit]
        notes.append(f"{s}: {len(kept)} kept, {len(got) - len([c for c in got if c])} dropped by license")
        seen.update(c["id"] for c in kept)
        new += kept
    for c in new:
        c["query"] = a.query
    allc = prev + new
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"candidates": allc}, indent=2, ensure_ascii=False))
    by_src, by_lic = summary(allc)
    print("\n".join(notes))
    print(f"{out}: {len(allc)} candidates ({len(new)} new)")
    print("by source:", ", ".join(f"{k} {v}" for k, v in by_src.items()))
    print("by license:", ", ".join(f"{k} {v}" for k, v in by_lic.items()))


def too_small(kind, src_w, out_w, duration=None):
    """A source narrower than the frame is upscaled and goes soft. A still gets away with it for a shot of 3 s or less.
    An unknown width (None) is not judged here: fetch measures the downloaded file."""
    return bool(src_w) and src_w < out_w and not (kind == "image" and duration is not None and duration <= 3)


def thumb_path(cdir, cid):
    return cdir / "thumbs" / f"{cid}.jpg"


def cmd_thumbs(a):
    cpath = Path(a.candidates)
    (cpath.parent / "thumbs").mkdir(exist_ok=True)
    for c in load(cpath)["candidates"]:
        dest = thumb_path(cpath.parent, c["id"])
        if dest.exists() or not c.get("thumb"):
            continue
        try:
            download(c["thumb"], dest)
            # normalise to a real jpeg so every reader sees the extension it expects
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(dest), "-vf", "scale='min(640,iw)':-2",
                            "-frames:v", "1", str(dest) + ".jpg"], check=True)
            os.replace(str(dest) + ".jpg", dest)
            print("ok", dest)
        except Exception as e:
            dest.unlink(missing_ok=True)
            print("fail", c["id"], e)


def cmd_rank(a):
    cpath = Path(a.candidates).resolve()
    rows = []
    out_w = int(a.size.lower().split("x")[0])
    for c in load(cpath)["candidates"]:
        t = thumb_path(cpath.parent, c["id"])
        if c["kind"] == "video" and too_small("video", c.get("width"), out_w):
            print(f"skip {c['id']}: {c.get('width')} px wide, the frame is {out_w}")
            continue
        if t.exists():
            rows.append(f"- id={c['id']} kind={c['kind']} duration={c.get('duration')} "
                        f"size={c.get('width')}x{c.get('height')} title={c['title']!r} thumbnail={t}")
    if not rows:
        sys.exit("no thumbnails; run thumbs first")
    prompt = (f"You pick stock media for one video scene.\nScene intent: {a.intent}\n"
              f"Output frame: {a.size}. Prefer footage over stills when both fit, sharp high-resolution sources, "
              "no burned-in text, logos or watermarks, and a subject that reads at a glance.\n"
              "Open every thumbnail below with the Read tool and compare them.\n" + "\n".join(rows) +
              '\nAnswer with only one JSON object and nothing else: {"pick": "<id>", "why": "<one sentence>"}')
    r = subprocess.run(["claude", "-p", prompt, "--output-format", "json", "--allowedTools", "Read",
                        "--add-dir", str(cpath.parent / "thumbs")],
                       capture_output=True, text=True, cwd=cpath.parent, timeout=600)
    if r.returncode:
        sys.exit(f"claude failed: {r.stderr.strip()[-400:]}")
    text = json.loads(r.stdout).get("result", "")
    m = re.search(r"\{[^{}]*\"pick\"[^{}]*\}", text)
    if not m:
        sys.exit(f"no JSON in claude reply: {text[:400]}")
    pick = json.loads(m.group(0))
    (cpath.parent / "rank.json").write_text(json.dumps(pick, indent=2, ensure_ascii=False))
    print(json.dumps(pick, ensure_ascii=False))


def ffprobe_duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def cmd_fetch(a):
    cpath = Path(a.candidates)
    c = next((c for c in load(cpath)["candidates"] if c["id"] == a.pick), None)
    if not c:
        sys.exit(f"{a.pick} not in {cpath}")
    url = resolve(c)
    if not url:
        sys.exit(f"no downloadable file for {a.pick}")
    ext = Path(urllib.parse.urlparse(url).path).suffix.lower() or (".mp4" if c["kind"] == "video" else ".jpg")
    src = cpath.parent / f"source-{c['id']}{ext}"
    if not src.exists():
        print("download", url)
        download(url, src)
    w, h = map(int, a.size.lower().split("x"))
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", str(src)],
                       capture_output=True, text=True)
    src_w = int(r.stdout.strip().split(",")[0]) if r.stdout.strip().split(",")[0].isdigit() else None
    if too_small(c["kind"], src_w, w, a.duration):
        sys.exit(f"{a.pick} is {src_w} px wide and the frame is {w}: it would be upscaled and go soft. Pick another candidate.")
    frames = round(a.duration * a.fps)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    enc = ["-frames:v", str(frames), "-r", str(a.fps), "-an", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-movflags", "+faststart", str(out)]
    if c["kind"] == "image":
        plan = None
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", kenburns_filter(w, h, a.fps, frames)] + enc
    else:
        plan = fit_plan(ffprobe_duration(src), a.duration, a.start)
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(plan["start"]), "-i", str(src),
               "-vf", video_filter(w, h, a.fps, plan)] + enc
    subprocess.run(cmd, check=True)
    got = ffprobe_duration(out)
    # first, one third, two thirds, last: a thumbnail is one frame, and a title card or watermark mid-clip hides from it
    sel = "+".join("eq(n\\,%d)" % k for k in sorted({0, frames // 3, 2 * frames // 3, frames - 1}))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", f"select='{sel}',scale=480:-2,tile=4x1",
                    "-frames:v", "1", "-fps_mode", "passthrough", str(cpath.parent / "check.jpg")], check=False)
    pick = {**c, "resolved_url": url, "source_file": str(src), "clip": str(out), "plan": plan,
            "scene": a.scene or cpath.parent.name}
    (cpath.parent / "pick.json").write_text(json.dumps(pick, indent=2, ensure_ascii=False))
    print(f"{out}  {got:.3f} s  {w}x{h}  {a.fps} fps  plan={plan or 'kenburns'}  license={c['license']}")
    if c["share_alike"]:
        print("SHARE-ALIKE: this pick is CC BY-SA; the edited clip and the video using it carry the same license terms.")


def cmd_credits(a):
    root = Path(a.stock)
    picks = [load(p) for p in sorted(root.glob("*/pick.json"))]
    keep = ("scene", "source", "id", "title", "page", "creator", "license", "license_url", "share_alike",
            "attribution", "clip")
    rows = [{k: p.get(k) for k in keep} for p in picks]
    (root / "credits.json").write_text(json.dumps({"credits": rows}, indent=2, ensure_ascii=False))
    lines = ["# Credits", "", "Stock footage and images used in this video:", ""]
    lines += [f"- {r['attribution']}. {r['page'] or ''}".rstrip() for r in rows]
    sa = [r for r in rows if r["share_alike"]]
    if sa:
        lines += ["", "Share-alike (CC BY-SA): " + ", ".join(r["title"] for r in sa) +
                  ". Adapted versions of these are shared under the same license."]
    (root / "CREDITS.md").write_text("\n".join(lines) + "\n")
    print(f"{root / 'credits.json'}: {len(rows)} rows; {root / 'CREDITS.md'} written")


def self_test():
    t = classify_license
    assert t("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0") == ("CC BY-SA 4.0", True)
    assert t("CC BY 2.0") == ("CC BY 2.0", False)
    assert t("cc by 2.0", "https://creativecommons.org/licenses/by/2.0/") == ("CC BY 2.0", False)
    assert t("Public domain") == ("Public domain", False)
    assert t("", "http://creativecommons.org/licenses/publicdomain/") == ("Public domain", False)
    assert t("cc pdm 1.0") == ("Public domain", False)
    assert t("CC0") == ("CC0", False)
    assert t("", "https://creativecommons.org/publicdomain/zero/1.0/") == ("CC0", False)
    assert t("cc by-nc 4.0") is None and t("CC BY-NC-SA 3.0") is None and t("CC BY-ND 4.0") is None
    assert t("", "https://creativecommons.org/licenses/by-nc-nd/4.0/") is None
    assert t("") is None and t("GFDL") is None and t("All rights reserved") is None
    assert t("cc sampling+ 1.0") is None
    assert t("Pexels License")[0] == "Pexels License"
    assert t("public domain (NASA media guidelines)")[0] == "Public domain"
    assert fit_plan(10, 3) == {"start": 3.5, "speed": 1.0, "pad": 0.0}
    assert fit_plan(10, 3, 9) == {"start": 7.0, "speed": 1.0, "pad": 0.0}
    assert fit_plan(10, 3, -1)["start"] == 0.0
    assert fit_plan(2.7, 3) == {"start": 0.0, "speed": 0.9, "pad": 0.0}
    p = fit_plan(1.2, 3)
    assert p["speed"] == MIN_SPEED and abs(1.2 / p["speed"] + p["pad"] - 3) < 1e-6
    assert "tpad" in video_filter(1280, 720, 30, p) and "setpts=PTS/0.8" in video_filter(1280, 720, 30, p)
    assert "tpad" not in video_filter(1280, 720, 30, fit_plan(10, 3))
    kb = kenburns_filter(1280, 720, 30, 90)
    assert "d=90" in kb and "on/89" in kb and "s=1280x720" in kb and "crop=5120:2880" in kb
    assert safe_id("openverse", "a/b c") == "openverse-a_b_c"
    assert too_small("video", 1280, 1920) and not too_small("video", 1920, 1920) and not too_small("video", None, 1920)
    assert too_small("image", 1280, 1920, 5) and not too_small("image", 1280, 1920, 3)
    print("self-test: OK")


def main():
    if "--self-test" in sys.argv:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search")
    s.add_argument("--query", required=True)
    s.add_argument("--kind", choices=["video", "image"], default="video")
    s.add_argument("--sources", default=",".join(KEYLESS + list(KEYED)))
    s.add_argument("--limit", type=int, default=8, help="per source")
    s.add_argument("--out", required=True, help="stock/<id>/candidates.json; merged when it exists")
    s = sp.add_parser("thumbs")
    s.add_argument("--candidates", required=True)
    s = sp.add_parser("rank")
    s.add_argument("--candidates", required=True)
    s.add_argument("--intent", required=True)
    s.add_argument("--size", default="1920x1080")
    s = sp.add_parser("fetch")
    s.add_argument("--candidates", required=True)
    s.add_argument("--pick", required=True)
    s.add_argument("--duration", type=float, required=True)
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--size", default="1920x1080")
    s.add_argument("--start", type=float, help="in-point in the source video; default centres the cut")
    s.add_argument("--scene", help="scene id for credits; default is the candidates folder name")
    s.add_argument("--out", required=True, help="clips/<id>-stock[-<ratio>].mp4")
    s = sp.add_parser("credits")
    s.add_argument("--stock", default="stock")
    a = ap.parse_args()
    {"search": cmd_search, "thumbs": cmd_thumbs, "rank": cmd_rank, "fetch": cmd_fetch, "credits": cmd_credits}[a.cmd](a)


if __name__ == "__main__":
    main()
