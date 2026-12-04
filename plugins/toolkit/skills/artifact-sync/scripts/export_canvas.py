#!/usr/bin/env python3
"""Design 캔버스의 열람용 HTML(Entire project .zip)과 캔버스 페이지별 PDF를 ego-browser로 내려받아 제자리에 둔다.

  python3 export_canvas.py <url> <docs/artifacts/<id>> <tmp-dir> [--only html|pdf] [--pages prd,story]

ego-browser가 사용자의 로그인된 브라우저로 캔버스를 열고, 아트보드 내보내기 메뉴를 누른다.
다운로드 허용 대화상자가 뜨면, 파일 이름이 기대한 내보내기 파일일 때만 그 한 번을 허용한다("파일 저장").
결과: <dir>/html/ (통째로 교체), <dir>/pdf/<page-id>.pdf (덮어쓰기). 마지막 줄: EXPORT ...
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile

JS = r"""
const CFG = __CFG__;
const task = await taskSpace(CFG.space);
const page = task.page("p1");
const out = [];
const sleep = (ms) => page.waitForTimeout(ms);

async function menuOpen() {
  const s = await page.snapshot();
  return /menuitem[\s\S]{0,80}(모든 아트보드|All artboards|Entire project)/.test(s);
}

async function backToCanvas() {
  await page.keyboard.press("Escape");
  for (const l of ["캔버스로 돌아가기", "Back to canvas"]) {
    try { await page.click(`loc=css:button[aria-label=${JSON.stringify(l)}]`, { timeout: 1500 }); return; } catch (e) {}
  }
}

async function openMenu(p) {
  // 1) 앞 단계의 단독 보기를 닫고 캔버스 페이지를 다시 연다.
  // 2) 그 페이지 첫 보드의 "<제목> 아트보드 내보내기" 버튼을 force로 누른다. 메뉴가 바로 열리거나,
  //    이름 띠가 버튼을 덮고 있으면 단독 보기가 열린다. 그때는 상단 "내보내기" 버튼을 누른다.
  // 3) 보드가 많아 캔버스가 크게 축소돼 있으면 보드 버튼이 그려지지 않는다.
  //    "아트보드 N개 중 1번째: <제목>" 버튼으로 첫 보드를 선택하고 선택 항목 맞춤 확대(⇧2)를 한 뒤 다시 찾는다.
  await page.goto(CFG.url + "#page-" + p.id, { timeout: 60000 });
  await page.reload({ timeout: 60000 });
  await sleep(2000);
  await backToCanvas();
  await page.goto(CFG.url + "#page-" + p.id, { timeout: 60000 });
  const find = (s, re) => s.split("\n").map((l) => l.match(/button "([^"]*)" \[ref=(\d+)/)).find((m) => m && re(m[1]));
  for (let i = 0; i < 8; i++) {
    await sleep(1500);
    const s = await page.snapshot({ scope: "full_page" });
    const exp = find(s, (n) => n.startsWith(p.title) && /(아트보드 내보내기|export)/i.test(n));
    if (exp) {
      try {
        await page.click("@" + exp[2], { label: "open artboard export", force: true });
        await sleep(1000);
        if (await menuOpen()) return true;
        for (const l of ["내보내기", "Export"]) {
          try { await page.click(`loc=css:button[aria-label=${JSON.stringify(l)}]`, { label: "open export menu", timeout: 3000 }); } catch (e) { continue; }
          await sleep(800);
          if (await menuOpen()) return true;
        }
      } catch (e) {}
      await page.keyboard.press("Escape");
    }
    // 메뉴가 안 열렸다: 첫 보드를 선택하고 선택 항목 맞춤 확대를 한 뒤 다시 시도한다
    const sel = find(s, (n) => /^(아트보드 \d+개 중 \d+번째|Artboard \d+ of \d+): /.test(n) && n.endsWith(p.title));
    if (!sel) continue;
    try { await page.click("@" + sel[2], { label: "select first artboard", force: true }); } catch (e) { continue; }
    const z = find(await page.snapshot(), (n) => /%, (확대\/축소|Zoom)/.test(n));
    if (!z) { await page.keyboard.press("Shift+2"); continue; }
    try {
      await page.click("@" + z[2], { label: "open zoom menu" });
      await page.click("text=선택 항목에 맞게 확대/축소", { label: "zoom to selection", timeout: 2000 }).catch(() => page.click("text=Zoom to selection", { timeout: 2000 }));
    } catch (e) { await page.keyboard.press("Escape"); }
  }
  const s = await page.snapshot();
  CFG.lastButtons = s.split("\n").filter((l) => /button "/.test(l)).map((l) => l.trim()).slice(0, 12);
  return false;
}

async function exportItem(texts, expectName) {
  const dl = page.waitForEvent("download", { timeout: CFG.timeout });
  let clicked = false;
  for (const t of texts) {
    try { await page.click(`text=${JSON.stringify(t)}`, { label: "export menu item", timeout: 3000 }); clicked = true; break; } catch (e) {}
  }
  if (!clicked) { dl.catch(() => {}); return { ok: false, why: "menu item not found: " + texts.join(" | ") }; }
  let settled = null;
  dl.then((d) => { settled = d; }, (e) => { settled = e; });
  for (let i = 0; i < CFG.timeout / 1000 && settled === null; i++) {
    const s = await page.snapshot();
    const m = s.match(/dialog "[^"]*(다운로드하도록|download)[^"]*"[\s\S]{0,900}/i);
    if (m) {
      const nameOk = expectName.test(m[0]);
      const b = m[0].match(/button \[ref=(\d+)[^\n]*\n\s*text "(파일 저장|Save file|Save)"/);
      if (!nameOk || !b) return { ok: false, why: "unexpected download dialog: " + m[0].slice(0, 200) };
      await page.click("@" + b[1], { label: "allow this download once" });
    }
    await sleep(1000);
  }
  if (settled === null || settled instanceof Error) return { ok: false, why: "no download: " + (settled && settled.message) };
  return { ok: true, d: settled };
}

if (CFG.html) {
  const first = CFG.pages[0];
  if (!(await openMenu(first))) out.push({ kind: "html", ok: false, why: "export button not found: " + first.title + " " + JSON.stringify(CFG.lastButtons) });
  else {
    const r = await exportItem(["Entire project (.zip)", "전체 프로젝트(.zip)"], /project\.zip/);
    if (r.ok) { await r.d.saveAs(CFG.tmp + "/project.zip"); out.push({ kind: "html", ok: true, name: r.d.suggestedFilename() }); }
    else out.push({ kind: "html", ok: false, why: r.why });
  }
}
async function exportPdf(p) {
  if (!(await openMenu(p))) return { ok: false, why: "export button not found: " + p.title + " " + JSON.stringify(CFG.lastButtons) };
  const snap = await page.snapshot();
  const cm = snap.match(/(모든 아트보드|All artboards)[\s\S]{0,120}?(\d+)\s*(개|artboards)/);
  if (!cm || Number(cm[2]) !== p.count) { await page.keyboard.press("Escape"); return { ok: false, why: `menu shows ${cm ? cm[2] : "?"} artboards, page ${p.id} has ${p.count}` }; }
  const r = await exportItem(["모든 아트보드(.pdf)", "All artboards (.pdf)"], /\.pdf/);
  if (r.ok) await r.d.saveAs(CFG.tmp + "/" + p.id + ".pdf");
  return r.ok ? { ok: true } : { ok: false, why: r.why };
}

for (const p of CFG.pdf ? CFG.pages : []) {
  // 페이지 로딩이 늦어 버튼을 못 찾는 일시 실패가 있다. 한 번만 다시 시도한다.
  let r = await exportPdf(p);
  if (!r.ok) r = await exportPdf(p);
  out.push(r.ok ? { kind: "pdf", page: p.id, ok: true } : { kind: "pdf", page: p.id, ok: false, why: r.why });
}
await backToCanvas();
await task.finish({ keep: [] });
console.log("RESULT " + JSON.stringify(out));
"""


def pages_of(canvas):
    pages = canvas.get("pages") or [{"id": "main", "name": canvas.get("title", "main")}]
    first = pages[0]["id"]
    boards = canvas.get("boards", {})
    order = (canvas.get("order") or []) + [b for b in boards if b not in (canvas.get("order") or [])]
    res = []
    for p in pages:
        for b in order:
            if b in boards and boards[b].get("page", first) == p["id"]:
                stem = b[: -len(".dc.html")] if b.endswith(".dc.html") else b
                count = sum(1 for x in boards.values() if x.get("page", first) == p["id"])
                res.append({"id": p["id"], "title": boards[b].get("title") or stem, "count": count})
                break
    return res, set(boards)


def safe_zip(path, boards):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        bad = [n for n in names if n.startswith("/") or ".." in n.split("/")]
        if bad:
            return f"zip에 위험한 경로: {bad[:3]}"
        need = {"_runtime/support.js", "canvas.json"} | set(boards)
        missing = sorted(need - set(names))
        if missing:
            return f"zip에 빠진 파일: {missing[:5]}"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("dir")
    ap.add_argument("tmp")
    ap.add_argument("--only", choices=["html", "pdf"])
    ap.add_argument("--pages", help="쉼표로 구분한 캔버스 페이지 id. 없으면 전부")
    ap.add_argument("--timeout", type=int, default=180000)
    a = ap.parse_args()
    d, tmp = os.path.abspath(a.dir), os.path.abspath(a.tmp)
    aid = os.path.basename(d)
    with open(os.path.join(d, "project", "canvas.json"), encoding="utf-8") as f:
        pages, boards = pages_of(json.load(f))
    all_ids = [p["id"] for p in pages]
    if a.pages:
        want = set(a.pages.split(","))
        pages = [p for p in pages if p["id"] in want]
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    cfg = {"space": f"artifact-sync-export {aid}", "url": a.url, "tmp": tmp, "pages": pages,
           "html": a.only != "pdf", "pdf": a.only != "html", "timeout": a.timeout}
    js = JS.replace("__CFG__", json.dumps(cfg, ensure_ascii=False))
    p = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=1800)
    line = next((l[l.index("RESULT ") + 7:] for l in reversed((p.stdout + "\n" + p.stderr).splitlines()) if "RESULT [" in l), None)
    if not line:
        err = [l for l in (p.stderr + p.stdout).strip().splitlines() if l.strip()]
        why = [" / ".join(err[-4:])] if err else ["ego-browser 출력 없음"]
        print(f"EXPORT SKIPPED {aid} html=SKIPPED pdf=0/{len(pages) if cfg['pdf'] else 0} {why[0]}")
        return 1
    results = json.loads(line)
    html = "SKIPPED"
    reasons = []
    for r in results:
        if not r["ok"]:
            reasons.append(f"{r['kind']}{'/' + r['page'] if r.get('page') else ''}: {r['why']}")
    hr = next((r for r in results if r["kind"] == "html"), None)
    if hr and hr["ok"]:
        zp = os.path.join(tmp, "project.zip")
        err = safe_zip(zp, boards)
        if err:
            reasons.append("html: " + err)
        else:
            stage = os.path.join(tmp, "html")
            with zipfile.ZipFile(zp) as z:
                z.extractall(stage)
            dst = os.path.join(d, "html")
            shutil.rmtree(dst, ignore_errors=True)
            shutil.move(stage, dst)
            html = "OK"
    pdf_ok = 0
    pdf_dir = os.path.join(d, "pdf")
    for r in results:
        if r["kind"] != "pdf" or not r["ok"]:
            continue
        src = os.path.join(tmp, r["page"] + ".pdf")
        with open(src, "rb") as f:
            if f.read(5) != b"%PDF-":
                reasons.append(f"pdf/{r['page']}: PDF가 아니다")
                continue
        os.makedirs(pdf_dir, exist_ok=True)
        shutil.move(src, os.path.join(pdf_dir, r["page"] + ".pdf"))
        pdf_ok += 1
    if os.path.isdir(pdf_dir) and not a.pages:
        for old in os.listdir(pdf_dir):
            if old.endswith(".pdf") and old[:-4] not in all_ids:
                os.remove(os.path.join(pdf_dir, old))
    pdf_total = len(pages) if cfg["pdf"] else 0
    want_html = cfg["html"]
    full = (html == "OK" or not want_html) and pdf_ok == pdf_total
    status = "OK" if full else ("PARTIAL" if html == "OK" or pdf_ok else "SKIPPED")
    print(f"EXPORT {status} {aid} html={html} pdf={pdf_ok}/{pdf_total} {'; '.join(reasons)}".rstrip())
    return 0 if status != "SKIPPED" else 1


if __name__ == "__main__":
    sys.exit(main())
