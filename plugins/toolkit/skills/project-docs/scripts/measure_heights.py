#!/usr/bin/env python3
"""보드를 실제 브라우저로 그려 내용 높이를 재고 canvas.json과 docs-state.json의 h를 맞춘다.

  python3 measure_heights.py [--root <ROOT>] [--out <출력 폴더>] [--project <PROJECT>] [--files a.dc.html,b.dc.html] [--pad 40]

--out 기본은 <ROOT>/docs/project-docs, --project 기본은 <out>/project. 상태 파일은 <out>/docs-state.json.

Design 캔버스는 보드 높이를 자동으로 맞추지 않는다. h가 내용보다 작으면 잘리고 크면 여백이 남는다.
ego-browser가 있어야 한다. 없으면 MEASURE SKIPPED로 끝나고 아무것도 바꾸지 않는다.
보드마다 <!doctype html> 표준 모드 문서로 그린 뒤, body 바로 아래 요소들의 아래 끝 중 가장 큰 값에 pad를 더한다.
화면 높이를 최솟값으로 잡지 않으므로 짧은 보드에 여백이 생기지 않는다.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

MAX_H = 8000  # Design 캔버스의 보드 높이 상한

JS = r"""
const fs = await import("node:fs");
const boards = JSON.parse(fs.readFileSync(__BOARDS__, "utf8"));
const task = await taskSpace("project-docs measure heights");
const ps = await task.pages();
const page = ps.length ? ps[0] : await task.newPage();
await page.goto("about:blank");
const out = {};
for (const [f, html] of Object.entries(boards)) {
  out[f] = await page.evaluate((html) => {
    document.open(); document.write(html); document.close();
    let bottom = 0;
    for (const el of document.body.children) {
      const r = el.getBoundingClientRect();
      bottom = Math.max(bottom, r.bottom + parseFloat(getComputedStyle(el).marginBottom || "0"));
    }
    return Math.ceil(bottom + window.scrollY);
  }, html);
}
console.log("RESULT " + JSON.stringify(out));
"""


def board_parts(src):
    """보드 소스의 helmet style과 x-dc 본문. 스크립트는 뺀다."""
    style = "".join(re.findall(r"<helmet>(.*?)</helmet>", src, re.S))
    body = src.split("<x-dc>", 1)[1].split("</x-dc>", 1)[0] if "<x-dc>" in src else src
    body = re.sub(r"<helmet>.*?</helmet>|<script\b.*?</script>", "", body, flags=re.S)
    return style, body


def page_html(src):
    """보드 소스에서 런타임 없이 그릴 수 있는 문서를 만든다. 스크립트는 넣지 않는다."""
    style, body = board_parts(src)
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8">{style}</head><body style="margin:0;width:1280px">{body}</body></html>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="docs/project-docs")
    ap.add_argument("--project")
    ap.add_argument("--files", default="")
    ap.add_argument("--pad", type=int, default=40)
    a = ap.parse_args()
    a.out = os.path.join(a.root, a.out)
    a.project = a.project or os.path.join(a.out, "project")
    if not shutil.which("ego-browser"):
        print("MEASURE SKIPPED ego-browser 없음. h는 그대로 둔다")
        return 0
    files = [f for f in a.files.split(",") if f] or sorted(f for f in os.listdir(a.project) if f.endswith(".dc.html"))
    with tempfile.TemporaryDirectory() as tmp:
        bj = os.path.join(tmp, "boards.json")
        json.dump({f: page_html(open(os.path.join(a.project, f), encoding="utf-8").read()) for f in files}, open(bj, "w"), ensure_ascii=False)
        js = JS.replace("__BOARDS__", json.dumps(bj))
        p = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=1800)
        line = next((l[l.index("RESULT "):] for l in (p.stdout + "\n" + p.stderr).splitlines() if "RESULT {" in l), None)
        if not line:
            err = [l for l in (p.stderr + p.stdout).splitlines() if l.strip()][-3:]
            print("MEASURE SKIPPED " + " / ".join(err))
            return 1
        got = json.loads(line[len("RESULT "):])
    heights = {f: max(200, min(MAX_H, -(-(v + a.pad) // 10) * 10)) for f, v in got.items()}
    over = [f for f, v in got.items() if v + a.pad > MAX_H]
    cpath = os.path.join(a.project, "canvas.json")
    if os.path.exists(cpath):
        c = json.load(open(cpath, encoding="utf-8"))
        for f, h in heights.items():
            if f in c.get("boards", {}):
                c["boards"][f]["h"] = h
        json.dump(c, open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    spath = os.path.join(a.out, "docs-state.json")
    if os.path.exists(spath):
        s = json.load(open(spath, encoding="utf-8"))
        for d in s.get("docs", {}).values():
            for b in d.get("boards", []):
                if b.get("file") in heights:
                    b["h"] = heights[b["file"]]
        json.dump(s, open(spath, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for f in over:
        print(f"OVER {f} 내용이 {MAX_H}px를 넘는다. 보드를 나눈다")
    print(f"MEASURE OK boards={len(heights)} over={len(over)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
