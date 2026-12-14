"""project-docs와 일반 캔버스의 Markdown 변환 회귀 검사."""
import json
import tempfile
import unittest
from pathlib import Path

import dc2md


class MarkdownTest(unittest.TestCase):
    def render(self, project_docs):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)
        board = out / "project"
        board.mkdir()
        if project_docs:
            (out / "docs-state.json").write_text("{}")
            (out / "html").mkdir()
            (out / "html/index.html").touch()
        name = "d08-01.dc.html"
        canvas = {"title": "문서", "pages": [{"id": "d08", "name": "API 명세서"}],
                  "boards": {name: {"title": "요청과 응답", "page": "d08"}}}
        (board / "canvas.json").write_text(json.dumps(canvas))
        (board / name).write_text("""<x-dc><main><h1>요청과 응답</h1>
            <h2>등록</h2><pre><code>POST /rooms HTTP/1.1
Content-Type: application/json

{"hour": 10}</code></pre>
            <h2>오류</h2><pre>{
  "error": "A  B"
}</pre><p>필드 <code>hour</code> 입력</p></main></x-dc>""")
        self.assertEqual(dc2md.main(out), 0)
        return (out / "md/d08.md").read_text(), (out / "INDEX.md").read_text()

    def test_markdown_source_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "project").mkdir()
            (out / "project/canvas.json").write_text("{}")
            (out / "docs-state.json").write_text("{}")
            (out / "md/dev").mkdir(parents=True)
            path = out / "md/needs.md"
            path.write_text("사용자 입력")
            self.assertNotEqual(dc2md.main(out), 0)
            self.assertEqual(path.read_text(), "사용자 입력")

    def test_project(self):
        md, index = self.render(True)
        self.assertEqual(md.count("요청과 응답"), 1)
        self.assertIn("## 요청과 응답\n\n### 등록", md)
        self.assertNotIn("project/", md + index)
        self.assertNotIn(".dc.html", md + index)
        self.assertIn("(html/index.html)", index)
        self.assertIn("(md/d08.md)", index)
        self.assertIn('```http\nPOST /rooms HTTP/1.1\nContent-Type: application/json\n\n{"hour": 10}\n```', md)
        self.assertIn('```json\n{\n  "error": "A  B"\n}\n```', md)
        self.assertIn("필드 hour 입력", md)

    def test_canvas(self):
        md, index = self.render(False)
        self.assertIn("project/d08-01.dc.html", md)
        self.assertIn("project/d08-01.dc.html", index)
        self.assertNotIn("```", md)

    def test_rowspan_keeps_trace_columns_aligned(self):
        parser = dc2md.Extract(project_docs=True)
        parser.feed("""<x-dc><table>
            <tr><th>URS</th><th>DS</th><th>PQ</th></tr>
            <tr><td rowspan="3">URS-001</td><td>DS-022</td><td rowspan="2">PQ-002</td></tr>
            <tr><td>DS-002</td></tr>
            <tr><td>DS-017</td><td>PQ-003</td></tr>
            <tr><td>URS-002</td><td>DS-026</td><td>PQ-004</td></tr>
            </table></x-dc>""")
        self.assertEqual(parser.lines[1:-1], [
            "| URS | DS | PQ |",
            "|---|---|---|",
            "| URS-001 | DS-022 | PQ-002 |",
            "| URS-001 | DS-002 | PQ-002 |",
            "| URS-001 | DS-017 | PQ-003 |",
            "| URS-002 | DS-026 | PQ-004 |",
        ])

    def test_rowspan_stops_at_table_boundary(self):
        parser = dc2md.Extract()
        parser.feed("""<x-dc><table><tr><td rowspan="2">이전</td></tr></table>
            <table><tr><th>항목</th><th>값</th></tr>
            <tr><td colspan="2">기록 없음</td></tr></table></x-dc>""")
        self.assertEqual(parser.lines[-4:-1], ["| 항목 | 값 |", "|---|---|", "| 기록 없음 |  |"])


if __name__ == "__main__":
    unittest.main()
