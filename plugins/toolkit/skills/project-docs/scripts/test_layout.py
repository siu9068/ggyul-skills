"""정적 문서 탐색과 높이 검사 회귀 테스트. python3 -B test_layout.py"""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import board_tools
import build_html
import document_index
import measure_heights
import md_render


class LayoutTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.project = self.out / "project"
        self.project.mkdir()
        self.state = self.out / "docs-state.json"
        self.state.write_text("{}")

    def test_page_filename(self):
        self.assertEqual(build_html.page_filename({"id": "v05-ds", "name": "V05 설계 명세"}), "v05-ds-설계-명세.html")
        self.assertEqual(build_html.page_filename({"id": "needs", "name": "요청 / 확인 #1"}), "needs-요청-확인-1.html")

    def test_navigation(self):
        canvas = {"title": "문서 & 이력", "pages": [{"id": "d08", "name": "08 API"}, {"id": "v01", "name": "V01 계획"}],
                  "boards": {"a.dc.html": {"page": "d08", "title": "EX-08 API 1/2 요청 & 응답"},
                             "b.dc.html": {"page": "d08", "title": "EX-08 API 2/2 오류"}}}
        (self.project / "canvas.json").write_text(json.dumps(canvas))
        for f in canvas["boards"]:
            (self.project / f).write_text('<x-dc><helmet><style>.test{color:red}</style><script>bad()</script></helmet><main><h1>API</h1></main></x-dc>')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(build_html.main(["--out", str(self.out)]), 0)
        index = (self.out / "html/index.html").read_text()
        self.assertEqual(index.count('href="d08-API.html"'), 1)
        self.assertIn('href="v01-계획.html"', index)
        self.assertTrue((self.out / "html/v01-계획.html").is_file())
        self.assertIn("개발 문서", index)
        self.assertIn("CSV 밸리데이션", index)
        page = (self.out / "html/d08-API.html").read_text()
        self.assertIn('href="v01-계획.html"', page)
        self.assertIn('href="#artboard-a">1. 요청 &amp; 응답</a>', page)
        self.assertIn('href="#artboard-b">2. 오류</a>', page)
        self.assertEqual(page.count(".test{color:red}"), 1)
        self.assertNotIn("<script", page)

    def test_document_index(self):
        page = {"id": "d03", "name": "정책 & 권한"}
        sections = [("artboard-a", "권한 <관리>"), ("artboard-b", "수정")]
        listing = document_index.render(page, sections, ["", ""])
        self.assertIn('href="#artboard-a">권한 &lt;관리&gt;</a>', listing)
        self.assertLess(listing.index("권한 &lt;관리&gt;"), listing.index("수정"))
        single = ["<h2>ID 규칙</h2><h2>역할</h2>"]
        self.assertFalse(document_index.render(page, sections[:1], single))
        single[0] += '<h2><a href="#ref">자료</a> 삭제</h2>'
        listing = document_index.render(page, sections[:1], single)
        self.assertNotIn("ID 규칙", listing)
        self.assertIn('href="#pd-topic-2">자료 삭제</a>', listing)
        self.assertIn('<h2 id="pd-topic-2"><a href="#ref">자료</a> 삭제</h2>', single[0])

    @unittest.skipUnless(os.getenv("PROJECT_DOCS_BROWSER") == "1", "ego-browser 실측은 PROJECT_DOCS_BROWSER=1")
    def test_korean_table_wrapping(self):
        table = ('<table><thead><tr><th>상태</th><th>요청 경로</th></tr></thead>'
                 '<tbody><tr><td><a href="#">처리중</a></td><td><code>/' + 'reservations/' * 24 +
                 '</code></td></tr></tbody></table>')
        (self.project / "normal.dc.html").write_text(board_tools.styled("<h1>조회</h1>" + table, render=True))
        wide = md_render.table(["URS ID", *[f"PQ-{i:03}" for i in range(1, 14)]],
                               [["URS-001", "O", *([""] * 12)]])
        css = (md_render.TEMPLATES / "document.css").read_text(encoding="utf-8")
        (self.project / "wide.dc.html").write_text(
            f'<helmet><style>{css}</style></helmet><main class="pd-document">{wide}</main>')
        narrow = ('<table style="table-layout:fixed;width:400px;overflow-wrap:anywhere">'
                  '<colgroup><col style="width:20px"><col></colgroup>')
        broken = table.replace('<table>', narrow)
        reader = '<section class="pd-board"><main>' + broken + '</main></section>'
        (self.project / "reader.dc.html").write_text(build_html.doc("이전 보드", "", reader))
        (self.project / "header.dc.html").write_text('<main>' + broken + '</main>')
        (self.project / "link.dc.html").write_text('<main>' + broken.replace("상태", "값") + '</main>')
        (self.project / "screen.dc.html").write_text('<main><div data-screen="SCR-001">' + broken + '</div></main>')
        (self.project / "story.dc.html").write_text(
            '<main data-doc="d04"><div class="sb-wire" data-n="1">와이어</div>'
            '<div class="sb-notes" data-desc="1">설명</div></main>')
        (self.project / "sidebar.dc.html").write_text(
            '<main data-doc="d04" data-screen="SCR-001" style="display:grid;grid-template-columns:7fr 3fr">'
            '<div class="sb-wire"><div data-kind="사이드바">메뉴</div><div class="sb-body">본문</div></div>'
            '<div class="sb-notes">설명</div></main>')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = measure_heights.main(["--out", str(self.out)])
        self.assertEqual(result, 1, buf.getvalue())
        self.assertEqual(sorted(buf.getvalue().splitlines()), [
            "LAYOUT FAIL header.dc.html 한글 한 글자 줄바꿈 TH 상태",
            "LAYOUT FAIL link.dc.html 한글 한 글자 줄바꿈 TD 처리중",
            "LAYOUT FAIL sidebar.dc.html 스토리보드 사이드바 또는 브랜드 위치 오류",
            "LAYOUT FAIL story.dc.html 스토리보드 와이어프레임과 화면 설명의 좌우 배치 오류",
        ])

    def test_permission_matrix_preserves_function(self):
        head = ["정책 ID", "기능"] + [f"역할{i}" for i in range(13)]
        rows = [["POL-001", name, *(["조회"] * 13)] for name in ("등록", "취소")]
        tables = ET.fromstring("<root>" + md_render.table(head, rows) + "</root>")
        self.assertEqual([td.text for td in tables[1].findall("tbody/tr/td[2]")], ["등록", "취소"])

    def test_wide_table(self):
        head = ["대상"] + [f"열{i}" for i in range(1, 31)]
        rows = [['<span id="item">항목</span>', *head[1:]], ['<a href="#item">참조</a>', *(["", "O"] * 15)]]
        for size, count in ((12, 1), (14, 1), (15, 2), (31, 3)):
            with self.subTest(size=size):
                raw = md_render.table(head[:size], [row[:size] for row in rows])
                tables = ET.fromstring("<root>" + raw + "</root>")
                self.assertEqual(len(tables), count)
                self.assertEqual(raw.count('id="item"'), 1)
                self.assertEqual(raw.count('href="#item"'), len(tables))
                for table in tables:
                    cols = table.findall("thead/tr/th")
                    self.assertLessEqual(len(cols), 14)
                    self.assertEqual(cols[0].text, head[0])
                    self.assertEqual(["".join(tr[0].itertext()) for tr in table.findall("tbody/tr")], ["항목", "참조"])
                    if len(cols) > 12:
                        self.assertIn("table-layout:fixed", table.get("style", ""))
                self.assertEqual([th.text for t in tables for th in t.findall("thead/tr/th")[1:]], head[1:size])
                for i, row in enumerate(rows):
                    self.assertEqual([td.text or "" for t in tables for td in t.findall("tbody/tr")[i][1:]], row[1:size])

    def test_diagram_geometry(self):
        frame = [0, 0, 200, 100]
        node = [60, 20, 120, 80]
        line = [1, 10, 50, 180, 50]
        check = measure_heights.diagram_issue
        self.assertIn("노드 겹침", check(frame, [node, [90, 40, 160, 95]], []))
        self.assertIn("노드 잘림", check(frame, [[-15, 10, 90, 30]], []))
        self.assertIn("연결선 잘림", check(frame, [], [[1, 100, 10, 220, 10]]))
        self.assertIn("노드 관통", check(frame, [node], [line]))
        self.assertIn("연결선 교차", check(frame, [], [line, [2, 40, 10, 40, 80]]))
        self.assertIn("연결선 겹침", check(frame, [], [line, [2, 30, 50, 140, 50]]))
        # 그룹 배경, 노드 경계에서 맞닿는 선, 분기점은 허용한다.
        self.assertIsNone(check(frame, [frame, node], [[1, 10, 50, 60, 50], [2, 40, 20, 40, 50]]))

    @patch("measure_heights.shutil.which", return_value=None)
    def test_frozen(self, _):
        self.state.write_text('{"frozen":true}')
        for args in (["--out", str(self.out)], ["--project", str(self.project)]):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(measure_heights.main(args), 2)
        self.assertEqual(self.state.read_text(), '{"frozen":true}')

    @patch("measure_heights.shutil.which", return_value="ego-browser")
    @patch("measure_heights.subprocess.run")
    def test_overlapping_diagram(self, run, _):
        (self.project / "a.dc.html").write_text("<x-dc></x-dc>")
        run.return_value.stdout = 'RESULT {"a.dc.html":{"height":240,"issue":"SVG 글자 겹침"}}'
        run.return_value.stderr = ""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(measure_heights.main(["--out", str(self.out)]), 1)
        self.assertIn("LAYOUT FAIL a.dc.html SVG 글자 겹침", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
