#!/usr/bin/env python3
"""보드를 실제 브라우저로 그려 내용 높이를 재고 canvas.json과 docs-state.json의 h를 맞춘다.

  python3 measure_heights.py [--root <ROOT>] [--out <출력 폴더>] [--project <PROJECT>] [--files a.dc.html,b.dc.html] [--pad 40]

--out 기본은 <ROOT>/docs/project-docs, --project 기본은 <out>/project. 상태 파일은 <out>/docs-state.json.

Design 캔버스는 보드 높이를 자동으로 맞추지 않는다. h가 내용보다 작으면 잘리고 크면 여백이 남는다.
ego-browser가 있어야 한다. 없으면 MEASURE SKIPPED로 끝나고 아무것도 바꾸지 않는다.
보드마다 <!doctype html> 표준 모드 문서로 그린 뒤, body 바로 아래 요소들의 아래 끝 중 가장 큰 값에 pad를 더한다.
SVG 글자 가림, 노드의 겹침과 잘림, 직각 연결선의 교차와 관통, 가로 넘침과 표의 한글 한 글자 줄바꿈은 LAYOUT FAIL과 함께 보드별로 알린다.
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
  out[f] = await page.evaluate(async (html) => {
    document.open(); document.write(html); document.close();
    await document.fonts.ready;
    await Promise.all([...document.images].map(image => image.decode()));
    let bottom = 0;
    for (const el of document.body.children) {
      const r = el.getBoundingClientRect();
      bottom = Math.max(bottom, r.bottom + parseFloat(getComputedStyle(el).marginBottom || "0"));
    }
    const height = Math.ceil(bottom + window.scrollY);
    for (const el of document.querySelectorAll("main,th,td")) {
      if (el.clientWidth && el.scrollWidth > el.clientWidth + 2)
        return {height, issue: "가로 넘침 " + el.tagName + " " + el.innerText.slice(0, 36)};
      if (!el.clientWidth || !el.matches("main > table > * > tr > :is(th,td)") || el.closest("[data-screen]")) continue;
      const css = getComputedStyle(el);
      const width = el.clientWidth - parseFloat(css.paddingLeft) - parseFloat(css.paddingRight);
      if (width > 2.2 * parseFloat(css.fontSize)) continue;
      // 행 높이는 옆 칸과 병합에도 영향을 받으므로 실제 한글이 그려진 줄 수를 센다.
      const nodes = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      const range = document.createRange();
      while (nodes.nextNode()) {
        const node = nodes.currentNode;
        for (const match of node.data.matchAll(/[가-힣]{2,}/g)) {
          range.setStart(node, match.index);
          range.setEnd(node, match.index + match[0].length);
          if (range.getClientRects().length === match[0].length)
            return {height, issue: "한글 한 글자 줄바꿈 " + el.tagName + " " + el.innerText.slice(0, 36)};
        }
      }
    }
    const story = document.querySelector('main[data-doc="d04"]');
    if (story && (story.hasAttribute("data-screen") || story.querySelector("[data-n], [data-desc]"))) {
      const wire = story.querySelector(".sb-wire")?.getBoundingClientRect();
      const notes = story.querySelector(".sb-notes")?.getBoundingClientRect();
      if (!wire || !notes || wire.right > notes.left || Math.abs(wire.top - notes.top) > 2 ||
          wire.width < 2 * notes.width || wire.width > 2.6 * notes.width)
        return {height, issue: "스토리보드 와이어프레임과 화면 설명의 좌우 배치 오류"};
      const body = story.querySelector(".sb-body")?.getBoundingClientRect();
      const sidebar = story.querySelector('[data-kind="사이드바"]')?.getBoundingClientRect();
      const brand = story.querySelector('[data-kind="브랜드"]')?.getBoundingClientRect();
      if ((sidebar && (!body || sidebar.right > body.left)) || (brand && (!body || brand.left < body.right)))
        return {height, issue: "스토리보드 사이드바 또는 브랜드 위치 오류"};
      for (const region of story.querySelectorAll(".sb-wire [data-kind]")) {
        if (region.scrollWidth > region.clientWidth + 2)
          return {height, issue: "스토리보드 가로 넘침 " + region.dataset.kind};
      }
      const cards = story.querySelector(".sb-cards");
      if (cards && (cards.getBoundingClientRect().top < Math.max(wire.bottom, notes.bottom) ||
                    getComputedStyle(cards).gridTemplateColumns.split(" ").length !== 2))
        return {height, issue: "스토리보드 하단 기능 카드 2열 배치 오류"};
    }
    const diagrams = [];
    for (const svg of document.querySelectorAll("svg")) {
      const frame = svg.getBoundingClientRect(), labels = [];
      for (const text of svg.querySelectorAll("text")) {
        const r = text.getBoundingClientRect(), name = text.textContent.trim();
        if (!r.width || !r.height || !name || text.closest("defs")) continue;
        if (r.left < frame.left - 2 || r.right > frame.right + 2 ||
            r.top < frame.top - 2 || r.bottom > frame.bottom + 2)
          return {height, issue: "SVG 글자 잘림 " + name};
        for (const prev of labels) {
          const p = prev.rect;
          const x = Math.min(r.right, p.right) - Math.max(r.left, p.left);
          const y = Math.min(r.bottom, p.bottom) - Math.max(r.top, p.top);
          if (x > 2 && y > Math.min(r.height, p.height) / 4)
            return {height, issue: "SVG 글자 겹침 " + prev.name + ", " + name};
        }
        labels.push({rect: r, name, text});
      }
      // 화면 좌표로 통일한다. 그룹 테두리, 시퀀스 생명선, 표 구분선은 연결선이 아니다.
      const rect = r => [r.left, r.top, r.right, r.bottom];
      const nodes = [], segments = [];
      for (const el of svg.querySelectorAll("rect,polygon,circle,ellipse")) {
        const r = el.getBoundingClientRect();
        if (el.closest("defs,marker,clipPath,[data-group]") || !r.width || !r.height) continue;
        const css = getComputedStyle(el);
        if (css.fill !== "none" || el.hasAttribute("data-node")) nodes.push(rect(r));
        // 뒤에 그린 불투명 도형이 글자를 덮으면 글자끼리의 충돌 검사만으로는 놓친다.
        if (css.fill === "none" || css.fill === "transparent" || css.fill.endsWith(", 0)") ||
            css.visibility !== "visible" || +css.fillOpacity < 1 || +css.opacity < 1) continue;
        for (const label of labels) {
          if (!(label.text.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
          const box = label.rect, x = box.left + box.width / 2, y = box.top + box.height / 2;
          if (x <= r.left || x >= r.right || y <= r.top || y >= r.bottom) continue;
          const transform = el.getScreenCTM();
          if (transform && el.isPointInFill(new DOMPoint(x, y).matrixTransform(transform.inverse())))
            return {height, issue: "SVG 글자 가림 " + label.name};
        }
      }
      let id = 0;
      for (const el of svg.querySelectorAll("path,line,polyline")) {
        const css = getComputedStyle(el);
        if (el.closest("defs,marker,clipPath") || css.display === "none" ||
            (css.markerStart === "none" && css.markerEnd === "none" && !el.hasAttribute("data-connector"))) continue;
        const matrix = el.getScreenCTM(), length = el.getTotalLength();
        if (!matrix || !length) continue;
        // 브라우저가 해석한 경로를 약 3px 간격으로 읽어 연속한 수평, 수직 구간만 합친다.
        const steps = Math.min(4096, Math.ceil(length * Math.hypot(matrix.a, matrix.b) / 3));
        let a = el.getPointAtLength(0).matrixTransform(matrix), prev = null;
        id++;
        for (let i = 1; i <= steps; i++) {
          const b = el.getPointAtLength(length * i / steps).matrixTransform(matrix);
          const axis = Math.abs(a.x - b.x) < .01 ? 1 : Math.abs(a.y - b.y) < .01 ? 2 : 0;
          if (axis && axis === prev) segments.at(-1).splice(3, 2, b.x, b.y);
          else if (axis) segments.push([id, a.x, a.y, b.x, b.y]);
          a = b;
          prev = axis;
        }
      }
      diagrams.push([rect(frame), nodes, segments]);
    }
    return {height, diagrams};
  }, html);
}
console.log("RESULT " + JSON.stringify(out));
"""


def diagram_issue(frame, nodes, segments):
    """직각 도식만 검사한다. 2px 이내의 접점과 포함 관계는 허용한다."""
    def contains(a, b, pad=0):
        return a[0] - pad <= b[0] and a[1] - pad <= b[1] and b[2] <= a[2] + pad and b[3] <= a[3] + pad

    def intersects(a, b):
        return all(a[k] + 2 < b[k + 2] and b[k] + 2 < a[k + 2] for k in (0, 1))

    # 배경이나 여러 노드를 묶는 상자는 내부 연결선을 가로막지 않는다.
    boxes = [a for a in nodes if not any(a != b and contains(a, b) for b in nodes)]
    for i, box in enumerate(boxes):
        pos = f"({box[0] - frame[0]:.0f}, {box[1] - frame[1]:.0f})"
        if not contains(frame, box, 2):
            return "SVG 노드 잘림 " + pos
        if any(intersects(box, prev) for prev in boxes[:i]):
            return "SVG 노드 겹침 " + pos
    lines = []
    for ident, x, y, u, v in segments:
        line = min(x, u), min(y, v), max(x, u), max(y, v)
        if not contains(frame, line, 2):
            return f"SVG 연결선 잘림 {ident}"
        if any(intersects(line, box) for box in boxes):
            return f"SVG 노드 관통 연결선 {ident}"
        vertical = abs(x - u) < .01
        for other, prev, upright in lines:
            if ident == other:
                continue
            if vertical != upright and intersects(line, prev):
                return f"SVG 연결선 교차 {other}, {ident}"
            if vertical == upright:
                axis = int(vertical)
                overlap = min(line[axis + 2], prev[axis + 2]) - max(line[axis], prev[axis])
                if abs(line[1 - axis] - prev[1 - axis]) < 1 and overlap > 4:
                    return f"SVG 연결선 겹침 {other}, {ident}"
        lines.append((ident, line, vertical))


def board_parts(src):
    """보드 소스의 helmet style과 x-dc 본문. 스크립트는 뺀다."""
    src = re.sub(r"<script\b.*?</script>", "", src, flags=re.S | re.I)
    style = "".join(re.findall(r"<helmet>(.*?)</helmet>", src, re.S))
    body = src.split("<x-dc>", 1)[1].split("</x-dc>", 1)[0] if "<x-dc>" in src else src
    body = re.sub(r"<helmet>.*?</helmet>", "", body, flags=re.S)
    return style, body


def page_html(src):
    """보드 소스에서 런타임 없이 그릴 수 있는 문서를 만든다. 스크립트는 넣지 않는다."""
    style, body = board_parts(src)
    return f'<!doctype html><html lang="ko"><head><meta charset="utf-8">{style}</head><body style="margin:0;width:1280px">{body}</body></html>'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="docs/project-docs")
    ap.add_argument("--project")
    ap.add_argument("--files", default="")
    ap.add_argument("--pad", type=int, default=40)
    a = ap.parse_args(argv)
    a.out = os.path.join(a.root, a.out)
    a.project = a.project or os.path.join(a.out, "project")
    for directory in {os.path.realpath(a.out), os.path.dirname(os.path.realpath(a.project))}:
        state = os.path.join(directory, "docs-state.json")
        if os.path.isfile(state):
            with open(state, encoding="utf-8") as f:
                if json.load(f).get("frozen"):
                    print("ERROR: 동결된 버전의 높이는 바꾸지 않는다")
                    return 2
    if not shutil.which("ego-browser"):
        print("MEASURE SKIPPED ego-browser 없음. h는 그대로 둔다")
        return 0
    files = [f for f in a.files.split(",") if f] or sorted(f for f in os.listdir(a.project) if f.endswith(".dc.html"))
    with tempfile.TemporaryDirectory() as tmp:
        bj = os.path.join(tmp, "boards.json")
        boards = {}
        for name in files:
            with open(os.path.join(a.project, name), encoding="utf-8") as f:
                boards[name] = page_html(f.read())
        with open(bj, "w", encoding="utf-8") as f:
            json.dump(boards, f, ensure_ascii=False)
        js = JS.replace("__BOARDS__", json.dumps(bj))
        p = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=1800)
        line = next((l[l.index("RESULT "):] for l in (p.stdout + "\n" + p.stderr).splitlines() if "RESULT {" in l), None)
        if not line:
            err = [l for l in (p.stderr + p.stdout).splitlines() if l.strip()][-3:]
            print("MEASURE SKIPPED " + " / ".join(err))
            return 1
        result = json.loads(line[len("RESULT "):])
    issues = {f: item["issue"] for f, item in result.items() if item.get("issue")}
    for f, item in result.items():
        for diagram in item.get("diagrams", []):
            issue = diagram_issue(*diagram)
            if issue:
                issues[f] = issue
                break
    if issues:
        for f, issue in issues.items():
            print(f"LAYOUT FAIL {f} {issue}")
        return 1
    got = {f: item["height"] for f, item in result.items()}
    heights = {f: max(200, min(MAX_H, -(-(v + a.pad) // 10) * 10)) for f, v in got.items()}
    over = [f for f, v in got.items() if v + a.pad > MAX_H]
    cpath = os.path.join(a.project, "canvas.json")
    if os.path.exists(cpath):
        c = json.load(open(cpath, encoding="utf-8"))
        for f, h in heights.items():
            if f in c.get("boards", {}):
                c["boards"][f]["h"] = h
        with open(cpath, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
            f.write("\n")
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
    if over:
        return 1
    print(f"MEASURE OK boards={len(heights)} over=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
