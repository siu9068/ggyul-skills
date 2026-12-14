"""열람본의 정보 위계, 격리, 링크와 발행 전 검사. python3 -B test_reading.py"""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import build_html
import docs_state as ds
from test_accuracy import evidence


with TemporaryDirectory() as root:
    out = Path(root)
    project = out / "project"
    project.mkdir()
    canvas = {"pages": [{"id": "d02"}, {"id": "d08", "name": "08 API 명세서"}], "boards": {}}
    (out / "docs-state.json").write_text(json.dumps({"docs": {"08": {"page": "d08"}}}))
    for page in ("d02", "d08"):
        canvas["boards"][page + ".dc.html"] = {"page": page}
    (project / "canvas.json").write_text(json.dumps(canvas))
    svg = '<svg viewBox="0 0 40 40"><defs><marker id="arr"/></defs><line marker-end="url(#arr)"/></svg>'
    info = '<table><tr><td>문서 번호</td><td>AB-02</td></tr></table>'
    info += '<h2>ID 규칙</h2><table><tr><th>ID</th><th>형식</th><th>예시</th></tr></table>'
    data = '<table><tr><td>시험 결과</td><td></td></tr></table>'
    first = project / "d02.dc.html"
    pending = '<span data-unowned="08">API 명세서</span><span data-unowned="08">처리명</span>'
    first.write_text('<main><h1>예약</h1>' + info + data + pending + svg + svg + "<a href='#page-d08'>API</a></main>")
    (project / "d08.dc.html").write_text('<main><h1>API</h1>' + data + '</main>')
    assert build_html.main(["--out", root]) == 0
    published = out / "html/d02.html"
    text = published.read_text()
    assert '<a href="d08-API-명세서.html">API</a>' in text and '#page-d08' not in text
    assert '<a href="d08-API-명세서.html">API 명세서</a>' in text
    assert '<span data-unowned="08">처리명</span>' in text
    assert text.index('class="pd-meta"') < text.index("AB-02") < text.index("예시") < text.rindex("</details>") < text.index("시험 결과")
    assert 'class="pd-meta"' not in (out / "html/d08-API-명세서.html").read_text()
    ids = re.findall(r'\bid="([^"]+)"', text)
    assert len(ids) == len(set(ids))
    assert sum('url(#' + i + ')' in text for i in ids) == 2
    assert first.read_text().count('id="arr"') == 2
    (project / "d08.dc.html").write_text('<a href="#artboard-missing">오류</a>')
    first.write_text("<main>변경</main>")
    assert build_html.main(["--out", root]) != 0
    assert published.read_text() == text
print("ok")

with TemporaryDirectory() as root:
    out = Path(root)
    project = out / "project"
    project.mkdir()
    path = project / "d08-01.dc.html"
    title = "AB-08 API 명세서 1/1 예약"
    entry = {"status": "자체 승인", "page": "d08", "boards": [{"file": path.name, "title": title}]}
    (out / "docs-state.json").write_text(json.dumps({"scope": "dev", "docs": {"08": entry}}))

    def verify(body, *args):
        path.write_text("<x-dc><main>" + body + "</main></x-dc>")
        assert not ds.main(["--root", root, "--out", root, "record", "--doc", "08", "--status", "자체 승인",
                            "--reviewed", "--evidence", evidence(path.name)])
        return ds.main(["--root", root, "--out", root, "verify", *args])

    heading = f"<h1>{title}</h1>"
    rendered = build_html.reading_body(heading, "d08")
    assert '<span class="pd-prefix">AB-08 API 명세서 1/1 </span>예약' in rendered
    assert verify(heading.replace("예약", "취소")) == 1
    assert verify(heading + '<svg viewBox="0 0 120 20"><path marker-end="url(#absent)"/></svg>') == 1
    assert verify(heading + svg) == 0
    assert verify(heading + svg.replace("arr", "flow-tip-1")) == 0
    assert verify(heading + '<span id="flow-tip-1">앵커</span>') == 1
    assert verify(heading + svg.replace('url(#arr)', 'url(#flow-tip-1)')) == 1
    example = '<pre><code data-json>{"text":"A &amp; B","ids":[1,2]}</code></pre>'
    assert verify(heading + example) == 0
    assert verify(heading + example.replace("[1,2]", "[1,]")) == 1
    assert verify(heading + example.replace("[1,2]", "NaN")) == 1
    assert verify(heading + '<pre><code>GET /data</code></pre>') == 0
    inv = out / "inventory.json"
    inv.write_text('{"08":["GET /bookings"]}')
    assert verify(heading, "--inventory", str(inv)) == 1
    inv.write_text('{"08":[]}')
    assert verify(heading, "--inventory", str(inv)) == 0
print("publication checks ok")
