"""docling-parse: docling for text and tables, Sonnet-read numbers for pictures, Sonnet proofreading.

  extract <input> [--out DIR]   docling.md, pictures/NNN.png, pages/NNN.{png,md}, pictures.json  (needs docling)
  prompts <DIR>... [--recheck]  writes batch prompt files for the Sonnet agents, prints their paths
  merge <DIR>                   pages + fixes/NNN.json + numbers/NNN.json -> <stem>.md       (stdlib only)

docling stays the source of the text. Proofreading agents compare each page image with that page's
docling Markdown and return pinpoint fixes; merge applies a fix only when its anchor matches exactly
one place in that page. merge also cross-checks every picture value and unit against an OCR pass
over the same crop. It exits 3 when anything needs a second look; `prompts --recheck` builds those.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

# ponytail: fixed floor on the crop's pixels (PDF crops are 2x, DOCX/PPTX images native) for icons and
# bullets; tune if real figures get skipped.
MIN_SIDE_PX = 64
# Apple Vision on macOS (via ocrmac), RapidOCR elsewhere; both read Korean and Latin with these.
OCR_LANGS = ["iso:ko-Kore", "iso:en-Latn"]
BATCH = 5
TEMPLATE = Path(__file__).resolve().parent.parent / "references" / "prompts.md"
# A leading minus counts only where it can be a sign, not inside AB-1034-55 or 2026-10-12.
NUM = re.compile(r"(?:(?<![\w.])[-−])?\d+(?:[.,]\d+)*")
CAPTION = re.compile(r"[\[<(]?\s*(그림|사진|도표|차트|표|figure|fig\.?|chart|photo|table)\s*\d", re.I)
# A thousands separator that is not followed by exactly three digits (12,40) is a misread, not a value.
BAD_GROUPING = re.compile(r"\d,(?!\d{3}(?!\d))")
# prompts/ is left alone: a batch there can hold other documents' items.
OWNED = ("pictures", "pages", "numbers", "fixes")


def digits(text: str) -> list:
    """Number tokens with thousands commas dropped, so OCR's '6203' and Sonnet's '6,203' compare equal."""
    return [t.replace(",", "").replace("−", "-") for t in NUM.findall(text or "")]


squash = lambda s: re.sub(r"\s+", " ", s or "").strip()


def converter_for(src: Path):
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.backend_options import HTMLBackendOptions
    from docling.datamodel.pipeline_options import OcrAutoOptions, PdfPipelineOptions
    from docling.document_converter import DocumentConverter, HTMLFormatOption, ImageFormatOption, PdfFormatOption

    opts = PdfPipelineOptions(
        generate_picture_images=True,
        generate_page_images=True,  # the proofreaders compare each page image with docling's text
        # 144 dpi: a letter page comes out ~1600 px tall, about the most a vision model takes in unscaled.
        images_scale=2.0,
        ocr_options=OcrAutoOptions(lang=OCR_LANGS),
    )
    return DocumentConverter(format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=opts),
        InputFormat.IMAGE: ImageFormatOption(pipeline_options=opts),
        # Local <img> files only; remote fetching stays off so parsing never calls out to the web.
        InputFormat.HTML: HTMLFormatOption(backend_options=HTMLBackendOptions(
            fetch_images=True, enable_local_fetch=True, source_uri=src)),
    })


def ocr_read(doc):
    """All text docling found, and each fragment's center, for the cross-check's number and pairing tests."""
    from docling_core.types.doc import TextItem
    items = [i for i, _ in doc.iterate_items(traverse_pictures=True) if isinstance(i, TextItem)]
    boxes = []
    for i in items:
        if i.prov:
            b = i.prov[0].bbox
            boxes.append([i.text, round((b.l + b.r) / 2), round((b.t + b.b) / 2)])
    return "\n".join(i.text for i in items), boxes


def context_of(md_lines: list, marker: str) -> str:
    """Up to two prose lines before the picture (never past another picture or this section's heading) and
    the caption right after it: titles and units cut out of the crop live here."""
    at = next((i for i, l in enumerate(md_lines) if marker in l), None)
    if at is None:
        return ""
    is_pic = lambda l: l.lstrip().startswith("![")
    prose = lambda l: l.strip() and not l.lstrip().startswith(("|", "![", "<!--"))
    before, after = [], []
    for l in reversed(md_lines[:at]):
        if is_pic(l) or len(before) == 2:
            break
        if prose(l):
            before.insert(0, l.strip())
        if l.lstrip().startswith("#"):   # this section's heading is context; the one before it is not
            break
    for l in md_lines[at + 1:]:   # what follows a picture is its caption or already the next topic
        if prose(l):
            if CAPTION.match(l.strip()):
                after.append(l.strip())
            break
    return " / ".join(l[:200] for l in before + after)


def extract(src: Path, out: Path) -> None:
    from docling.datamodel.base_models import InputFormat
    from docling_core.types.doc import ImageRefMode, PictureItem

    # A rerun must not merge last run's readings into this document.
    for sub in OWNED:
        shutil.rmtree(out / sub, ignore_errors=True)
    (out / "check.json").unlink(missing_ok=True)

    converter = converter_for(src)
    result = converter.convert(src)
    doc = result.document
    (out / "pictures").mkdir(parents=True, exist_ok=True)
    pictures = []
    body_pictures = [item for item, _ in doc.iterate_items() if isinstance(item, PictureItem)]

    # docling drops a picture covering >90% of the page, so a photo given as the input file (meter, price
    # tag, receipt) comes back as OCR text with no picture, and its numbers lose their labels. Such an input
    # is also handed to Sonnet whole as picture 001; its OCR text stays as body text and is proofread. A
    # scanned page is mostly white paper, a photo is not.
    # ponytail: 80% near-white cut; a scan full of dark photos would also get a whole-page read (duplicate numbers).
    whole = None
    if result.input.format == InputFormat.IMAGE and not body_pictures:
        from PIL import Image
        img = Image.open(src).convert("RGB")
        hist = img.convert("L").histogram()
        if sum(hist[226:]) / sum(hist) < 0.8:
            img.save(out / "pictures" / "001.png")
            text, boxes = ocr_read(doc)
            whole = {"id": "001", "page": 1, "caption": "", "context": "", "file": "pictures/001.png",
                     "width": img.width, "height": img.height, "skip": None, "whole": True,
                     "ocr": digits(text), "ocr_text": text[:2000], "ocr_boxes": boxes}
            pictures.append(whole)

    for n, pic in enumerate(body_pictures, 1):
        pid = f"{n:03d}"
        img = pic.get_image(doc)
        entry = {"id": pid, "page": pic.prov[0].page_no if pic.prov else None, "caption": pic.caption_text(doc),
                 "context": "", "file": None, "width": None, "height": None, "skip": None, "ocr": [], "ocr_text": ""}
        if img is None:
            entry["skip"] = "no image data"
        else:
            entry.update(file=f"pictures/{pid}.png", width=img.width, height=img.height)
            img.save(out / entry["file"])
            if pic.image is not None:
                pic.image.uri = Path(entry["file"])  # REFERENCED export writes this path at the picture's spot
            if max(img.width, img.height) < MIN_SIDE_PX:
                entry["skip"] = "too small"
        pictures.append(entry)

    md = doc.export_to_markdown(image_mode=ImageRefMode.REFERENCED)
    if whole:   # the photo leads; merge puts it back on top since the page Markdown has no link for it
        md = f"![Image]({whole['file']})\n\n{md}"
    (out / "docling.md").write_text(md, encoding="utf-8")
    lines = md.splitlines()
    for p in pictures:
        if p["skip"] or p.get("whole"):
            continue
        p["context"] = context_of(lines, f"]({p['file']})")
        # An independent OCR read of the exact crop Sonnet will see; merge uses it only as a cross-check.
        text, boxes = ocr_read(converter.convert(out / p["file"]).document)
        p["ocr"], p["ocr_text"], p["ocr_boxes"] = digits(text), text[:2000], boxes

    # Only paginated inputs (PDF, images) carry page images; DOCX/PPTX/XLSX/HTML are read structurally.
    # The per-page Markdown joined back together is docling.md; merge rebuilds the document from it.
    proof = []
    for page_no, page in sorted(doc.pages.items()):
        if page.image is None or page.image.pil_image is None:
            continue
        (out / "pages").mkdir(exist_ok=True)
        pid = f"{page_no:03d}"
        page.image.pil_image.save(out / "pages" / f"{pid}.png")
        (out / "pages" / f"{pid}.md").write_text(
            doc.export_to_markdown(page_no=page_no, image_mode=ImageRefMode.REFERENCED), encoding="utf-8")
        proof.append(pid)
    write_meta(out, src, len(doc.pages), len(doc.tables), pictures, proof)


def write_meta(out: Path, src: Path, pages: int, tables: int, pictures: list, proof: list) -> None:
    to_read = [p for p in pictures if not p["skip"]]
    (out / "pictures.json").write_text(json.dumps(
        {"source": src.name, "stem": src.stem, "pages": pages, "tables": tables, "pictures": pictures,
         "proof_pages": proof}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"pages={pages} tables={tables} pictures={len(pictures)} "
          f"to_read={len(to_read)} skipped={len(pictures) - len(to_read)} proof_pages={len(proof)}")
    for p in pictures:
        if p["skip"]:
            print(f"skip {p['id']} page={p['page']} {p['skip']}")


def template(section: str) -> str:
    text = TEMPLATE.read_text(encoding="utf-8")
    return text.split(f"<!-- {section} -->", 1)[1].split("<!-- end -->", 1)[0].strip() + "\n"


def prompts(outs: list, recheck: bool) -> None:
    reads, proofs = [], []
    for out in outs:
        meta = json.loads((out / "pictures.json").read_text(encoding="utf-8"))
        flags = json.loads((out / "check.json").read_text(encoding="utf-8")) if recheck else {}
        pic_flags, page_flags = flags.get("pictures", {}), flags.get("pages", {})
        (out / "numbers").mkdir(exist_ok=True)   # the agents only Write files; they cannot make folders
        (out / "fixes").mkdir(exist_ok=True)
        for p in meta["pictures"]:
            if p["skip"] or (recheck and p["id"] not in pic_flags):
                continue
            line = (f"- {meta['source']} 그림 {p['id']}" + (f" ({p['page']}쪽)" if p["page"] else "") + "\n"
                    f"  - 이미지: {out / p['file']}\n  - 결과 파일: {out / 'numbers' / (p['id'] + '.json')}\n"
                    f"  - 그림 주변 글: {p['context'] or p['caption'] or '(없음)'}")
            if recheck:
                f = pic_flags[p["id"]]
                line += ("\n  - 판독 실패: 결과 파일이 없거나 형식이 틀렸다" if f.get("unread") else
                         f"\n  - OCR에 없는 값: {', '.join(f['unconfirmed']) or '(없음)'}"
                         f"\n  - OCR에만 있는 숫자: {', '.join(f['ocr_only']) or '(없음)'}"
                         f"\n  - 그림과 주변 글 어디에도 없는 단위: {', '.join(f['units']) or '(없음)'}"
                         f"\n  - 다른 항목의 라벨에 더 가까이 찍힌 값: {', '.join(f.get('pairs', [])) or '(없음)'}")
            reads.append(line)
        for pid in meta.get("proof_pages", []):
            if recheck and pid not in page_flags:
                continue
            line = (f"- {meta['source']} {int(pid)}쪽\n  - 페이지 이미지: {out / 'pages' / (pid + '.png')}\n"
                    f"  - docling Markdown: {out / 'pages' / (pid + '.md')}\n"
                    f"  - 결과 파일: {out / 'fixes' / (pid + '.json')}")
            if recheck:
                f = page_flags[pid]
                if f.get("unread"):
                    line += "\n  - 결과 파일이 없거나 형식이 틀렸다"
                if f.get("rejected"):
                    line += "\n  - 적용하지 못한 수정:" + "".join(
                        f"\n    - {json.dumps(r['fix'], ensure_ascii=False)}: {r['why']}" for r in f["rejected"])
                if f.get("confirm"):
                    line += "\n  - 숫자를 바꾼 수정(이미지로 다시 확인):" + "".join(
                        f"\n    - {json.dumps(x, ensure_ascii=False)}" for x in f["confirm"])
            proofs.append(line)
    pdir = outs[0] / "prompts"
    pdir.mkdir(exist_ok=True)
    for kind, items in ((("recheck", reads), ("reproof", proofs)) if recheck else (("read", reads), ("proof", proofs))):
        for old in pdir.glob(f"{kind}-*.md"):
            old.unlink()
        for b in range(0, len(items), BATCH):
            path = pdir / f"{kind}-{b // BATCH + 1}.md"
            path.write_text(template(kind).replace("{{ITEMS}}", "\n".join(items[b:b + BATCH])), encoding="utf-8")
            print(path)
    if not reads and not proofs:
        print("nothing to do")


def cell(v) -> str:
    return str(v if v is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def numbers_block(file: str, data, flag: dict) -> str:
    if data is None:
        return f"*그림 속 숫자 판독 실패 ({file})*"
    # Notes are italic lines, not blockquotes, so they never pass for a quote from the document.
    rows, note = data.get("numbers") or [], cell(data.get("note"))
    if not rows:
        return f"*그림 속 숫자 없음 ({file})*" + (f"\n\n*판독 메모: {note}*" if note else "")
    lines = [f"**그림 속 숫자** ({file}, Sonnet 판독)", "", "| 항목 | 값 | 단위 |", "|---|---|---|"]
    lines += [f"| {cell(r.get('label'))} | {cell(r.get('value'))} | {cell(r.get('unit'))} |" for r in rows]
    if note:
        lines += ["", f"*판독 메모: {note}*"]
    if flag:
        lines += ["", f"*확인 필요: OCR 대조 불일치 (OCR에 없는 값 {flag['unconfirmed']}, "
                      f"OCR에만 있는 숫자 {flag['ocr_only']}, 근거 없는 단위 {flag['units']}, "
                      f"짝 의심 {flag.get('pairs', [])})*"]
    return "\n".join(lines)


def load_json_list(path: Path, key: str):
    """The file's dict if its `key` is a list of dicts, else None (missing or malformed counts as unread)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    ok = isinstance(data, dict) and isinstance(data.get(key, []), list) \
        and all(isinstance(r, dict) for r in data.get(key, []))
    return data if ok else None


def load_numbers(path: Path):
    data = load_json_list(path, "numbers")
    return data if data is not None and all("value" in r for r in data.get("numbers", [])) else None


def flex(text: str):
    """Regex for `text` that ignores whitespace amounts, since Markdown table padding is never retyped exactly."""
    return re.compile(r"\s*".join(re.escape(t) for t in text.split()))


def block_at(blocks: list, prefix: str):
    """Index of the one block starting with `prefix`, or an error string."""
    want = squash(prefix)
    hits = [i for i, b in enumerate(blocks) if want and squash(b).startswith(want)]
    return hits[0] if len(hits) == 1 else f"block prefix matches {len(hits)} blocks in this page"


def changes_numbers(fix: dict) -> bool:
    """A replace that alters a number (a comma counts: 4,118 and 41,18 differ), or an insert that brings
    new ones: these overrule docling's reading, so they get a second look before they count."""
    raw = lambda s: [t.replace("−", "-") for t in NUM.findall(str(s or ""))]
    if fix.get("op") == "replace":
        return raw(fix.get("find")) != raw(fix.get("replace"))
    # The number in "그림 1." is a figure number; a caption put back in place does not overrule a reading.
    text = CAPTION.sub("", str(fix.get("text", "")), count=1)
    return fix.get("op") == "insert" and bool(raw(text))


def fix_keys(fix: dict) -> list:
    """A numeric fix is the same fix on a rewrite if it keeps its anchor (value corrected on the second
    look) or its new value (anchor quoted longer to be unique)."""
    return [["at", fix.get("op"), squash(str(fix.get("find") or fix.get("after") or ""))],
            ["is", fix.get("op"), squash(str(fix.get("replace", fix.get("text", ""))))]]


def apply_fixes(md: str, fixes: list):
    """Apply proofreading fixes; each must pin exactly one place. Returns (md, applied, rejected)."""
    applied, rejected = 0, []
    # Moves and inserts first: their anchors quote docling's text, which a replace may already have changed.
    for fix in sorted(fixes, key=lambda f: f.get("op") == "replace"):
        op, why = fix.get("op"), None
        blocks = md.split("\n\n")
        if op == "replace" and fix.get("find"):
            hits = list(flex(fix["find"]).finditer(md))
            if len(hits) == 1:
                md = md[:hits[0].start()] + str(fix.get("replace", "")) + md[hits[0].end():]
            else:
                why = f"find matches {len(hits)} places in this page"
        elif op == "move" and fix.get("block") and (fix.get("before") or fix.get("after")):
            i, j = block_at(blocks, fix["block"]), block_at(blocks, fix.get("before") or fix["after"])
            if isinstance(i, str) or isinstance(j, str):
                why = i if isinstance(i, str) else j
            elif i != j:
                moved = blocks.pop(i)
                j -= i < j
                blocks.insert(j if fix.get("before") else j + 1, moved)
                md = "\n\n".join(blocks)
        elif op == "insert" and fix.get("text") and fix.get("after"):
            j = block_at(blocks, fix["after"])
            if isinstance(j, str):
                why = j
            else:
                blocks.insert(j + 1, str(fix["text"]).strip())
                md = "\n\n".join(blocks)
        else:
            why = "unknown op or missing field"
        if why:
            rejected.append({"fix": fix, "why": why})
        else:
            applied += 1
    return md, applied, rejected


def pair_suspects(rows: list, boxes: list) -> list:
    """Values that sit closer to another row's label than to their own on the picture, judged from the OCR
    fragment positions. Only label words unique to one row and found by OCR are used as anchors."""
    words = [set(re.findall(r"[^\s,.%()]+", str(r.get("label", "")))) for r in rows]
    def center(pred):
        hits = [(x, y) for t, x, y in boxes if pred(t)]
        return hits[0] if len(hits) == 1 else None
    anchors, values = [], []
    for i, r in enumerate(rows):
        own = words[i] - set().union(*(w for j, w in enumerate(words) if j != i))
        anchors.append(next((c for w in sorted(own) if not NUM.fullmatch(w) for c in [center(lambda t, w=w: w in t)] if c),
                            None))
        groups = digits(str(r.get("value", "")))
        values.append(center(lambda t, g=groups: bool(g) and all(x in digits(t) for x in g)))
    dist = lambda a, b: ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
    suspects = []
    for i, r in enumerate(rows):
        if anchors[i] is None or values[i] is None:
            continue
        own = dist(values[i], anchors[i])
        if any(a is not None and j != i and dist(values[i], a) < own for j, a in enumerate(anchors)):
            suspects.append(f"{r.get('label', '')}={r.get('value', '')}")
    return suspects


def cross_check(data: dict, pic: dict, rechecked: bool) -> dict:
    """Values with a digit group OCR never saw, OCR numbers nothing accounts for, and units found neither in
    the crop's OCR text nor around the picture. `verified` from a recheck round has the last word; on a
    first read it means nothing, since the reader cannot vouch for itself."""
    if data.get("verified") and rechecked:
        return {}
    rows = data.get("numbers") or []
    seen = set(pic.get("ocr", []))
    unconfirmed = [str(r.get("value", "")) for r in rows
                   if "?" in str(r.get("value", "")) or BAD_GROUPING.search(str(r.get("value", "")))
                   or any(g not in seen for g in digits(str(r.get("value", ""))))]
    # Digits inside labels and units ("1월", "2026년") are accounted for too, not missed values.
    covered = {g for r in rows for k in ("value", "label", "unit") for g in digits(str(r.get(k, "")))}
    ocr_only = sorted({t for t in seen if t not in covered})
    hay = re.sub(r"\s", "", " ".join([pic.get("ocr_text", ""), pic.get("context", ""), pic.get("caption", "")]))
    units = sorted({str(r.get("unit")) for r in rows if r.get("unit") and re.sub(r"\s", "", str(r["unit"])) not in hay})
    pairs = pair_suspects(rows, pic.get("ocr_boxes", []))
    flag = {"unconfirmed": unconfirmed, "ocr_only": ocr_only, "units": units, "pairs": pairs}
    return flag if any(flag.values()) else {}


def merge(out: Path) -> int:
    meta = json.loads((out / "pictures.json").read_text(encoding="utf-8"))
    # `verified` covers only what an earlier merge sent to a recheck round: a picture whose values disagreed
    # with OCR, or the exact numeric fixes a reproof was asked to confirm. A picture read from scratch in
    # that round, or a numeric fix first made there, still has to pass on its own.
    prev = json.loads((out / "check.json").read_text(encoding="utf-8")) if (out / "check.json").exists() else {}
    before = prev.get("flagged_before", {})
    seen_pics = set(before.get("pictures", [])) | {k for k, v in prev.get("pictures", {}).items() if not v.get("unread")}
    asked = {k: list(v) for k, v in before.get("confirm", {}).items()}
    for k, v in prev.get("pages", {}).items():
        asked.setdefault(k, []).extend(key for f in v.get("confirm", []) for key in fix_keys(f))
    page_flags, fixed = {}, 0
    if meta.get("proof_pages"):
        parts = []
        for pid in meta["proof_pages"]:
            page_md = (out / "pages" / f"{pid}.md").read_text(encoding="utf-8").strip()
            data = load_json_list(out / "fixes" / f"{pid}.json", "fixes")
            if data is None:
                page_flags[pid] = {"unread": True}
            else:
                fixes = data.get("fixes", [])
                page_md, applied, rejected = apply_fixes(page_md, fixes)
                fixed += applied
                bad = [r["fix"] for r in rejected]
                confirm = [f for f in fixes if f not in bad and changes_numbers(f)
                           and not (data.get("verified") and any(key in asked.get(pid, []) for key in fix_keys(f)))]
                flag = {k: v for k, v in (("rejected", rejected), ("confirm", confirm)) if v}
                if flag:
                    page_flags[pid] = flag
            parts.append(page_md)
        md = "\n\n".join(parts) + "\n"
    else:
        md = (out / "docling.md").read_text(encoding="utf-8")

    flags, found = {}, 0
    for p in meta["pictures"]:
        if p["skip"]:
            continue
        marker = f"]({p['file']})"
        at = md.find(marker)
        if at < 0 and p.get("whole"):
            md = f"![Image]({p['file']})\n\n{md}"
            at = md.find(marker)
        elif at < 0:
            print(f"warn: picture {p['id']} has no spot in the Markdown; appended at the end", file=sys.stderr)
            md += f"\n\n![Image]({p['file']})"
            at = md.find(marker)
        data = load_numbers(out / "numbers" / f"{p['id']}.json")
        flag = {"unread": True} if data is None else cross_check(data, p, p["id"] in seen_pics)
        if flag:
            flags[p["id"]] = flag
        found += bool(data and data.get("numbers"))
        end = at + len(marker)
        # Keep a caption right under its picture: the numbers go after "그림 1. ..." rather than between.
        nxt = re.match(r"\n\n((?:(?!\n\n).)+)", md[end:], re.S)
        if nxt and CAPTION.match(nxt.group(1).strip()):
            end += 2 + len(nxt.group(1).rstrip("\n"))
        block = numbers_block(p["file"], data, {} if data is None else flag)
        if p.get("whole"):   # the photo's own OCR text follows; say so, or its numbers read as a second source
            block += "\n\n*아래는 사진 속 글을 OCR로 읽고 교정한 본문이다. 숫자는 위 표가 기준이다.*"
        md = md[:end] + "\n\n" + block + md[end:]

    unresolved = [f"- {int(k)}쪽 교정: " + ("결과 없음" if v.get("unread") else ", ".join(
        ([f"적용 못 한 수정 {len(v['rejected'])}건"] if v.get("rejected") else [])
        + ([f"확인 안 된 숫자 수정 {len(v['confirm'])}건"] if v.get("confirm") else [])))
        for k, v in page_flags.items()]
    files = {p["id"]: p["file"] for p in meta["pictures"]}
    unresolved += [f"- {files[k]}: " + ("판독 결과 없음" if v.get("unread") else "OCR 대조 불일치")
                   for k, v in flags.items()]
    if unresolved:
        md = md.rstrip() + "\n\n## 파싱 확인 필요\n\n" + "\n".join(unresolved) + "\n"
    target = out / f"{meta['stem']}.md"
    target.write_text(md, encoding="utf-8")
    (out / "check.json").write_text(json.dumps(
        {"pictures": flags, "pages": page_flags,
         "flagged_before": {"pictures": sorted(seen_pics | {k for k, v in flags.items() if not v.get("unread")}),
                            "confirm": {k: asked.get(k, []) + [key for f in page_flags.get(k, {}).get("confirm", [])
                                                               for key in fix_keys(f)]
                                        for k in set(asked) | set(page_flags)}}},
        ensure_ascii=False, indent=2), encoding="utf-8")
    unread = [k for k, v in flags.items() if v.get("unread")]
    mismatch = [k for k, v in flags.items() if not v.get("unread")]
    print(f"wrote {target} with_numbers={found} unread={len(unread)} mismatch={len(mismatch)} "
          f"page_fixes={fixed} pages_flagged={len(page_flags)}")
    for k in unread:
        print(f"unread picture {k}")
    for k in mismatch:
        print(f"mismatch picture {k} unconfirmed={flags[k]['unconfirmed']} ocr_only={flags[k]['ocr_only']} "
              f"units={flags[k]['units']} pairs={flags[k].get('pairs', [])}")
    for k, v in page_flags.items():
        print(f"page {k} " + ("unread" if v.get("unread") else
                              f"rejected={len(v.get('rejected', []))} confirm={len(v.get('confirm', []))}"))
    return 3 if flags or page_flags else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("extract")
    ex.add_argument("input", type=Path)
    ex.add_argument("--out", type=Path, help="default: <input dir>/<stem>_parsed")
    pr = sub.add_parser("prompts")
    pr.add_argument("outs", type=Path, nargs="+")
    pr.add_argument("--recheck", action="store_true")
    mg = sub.add_parser("merge")
    mg.add_argument("out", type=Path)
    args = ap.parse_args()
    if args.cmd == "extract":
        src = args.input.resolve()
        if not src.is_file():
            ap.error(f"no such file: {src}")
        extract(src, (args.out or src.parent / f"{src.stem}_parsed").resolve())
        return 0
    if args.cmd == "prompts":
        prompts([o.resolve() for o in args.outs], args.recheck)
        return 0
    return merge(args.out.resolve())


if __name__ == "__main__":
    sys.exit(main())
