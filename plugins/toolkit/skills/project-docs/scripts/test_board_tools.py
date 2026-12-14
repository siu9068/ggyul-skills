"""보드 검토, 작성, 정보 후보 추출 검사."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class BoardToolsTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.board = self.root / "input.html"

    def run_tool(self, *args):
        tool = Path(__file__).with_name("board_tools.py")
        return subprocess.check_output([sys.executable, "-B", tool, *args], text=True)

    def test_render(self):
        fragment = ('<h1>예약</h1><h2>신청 조건</h2><table><tr><th>조건</th><td id="FN-001"></td>'
                    '<td style="color:red">거절</td></tr></table>')
        self.board.write_text(fragment)
        html = self.run_tool("render", self.board)
        self.assertIn('<script src="./support.js"></script>', html)
        self.assertIn("data-dc-script", html)
        self.assertIn('<h1 style="font-size:24px;', html)
        self.assertIn('<h2 style="font-size:18px;margin:28px 0 10px">신청 조건</h2>', html)
        self.assertIn('<table style="border-collapse:collapse;', html)
        self.assertIn('<th style="border:', html)
        self.assertIn('<td id="FN-001" style="border:', html)
        self.assertIn('<td style="color:red">거절</td>', html)
        self.assertNotIn("X-001", html)
        self.assertEqual(self.board.read_text(), fragment)

    def test_review_preserves_meaning(self):
        text = ('<tr id="FN-001"><td rowspan="2" style="border:1px solid #000;padding:8px">'
                '<a href="#page-d02">기능 &amp; 정책</a></td><td colspan="2"></td></tr>')
        rest = ('<span style="display:none">비공개</span><svg><text style="padding:2px">조건</text></svg>'
                '<script>const example = \'<td style="padding:3px">\';</script>'
                '<div title=\'a style="padding:4px"\'></div>')
        self.board.write_text(text + rest)
        result = self.run_tool("review", self.board)
        self.assertIn('<tr id="FN-001"><td rowspan="2"><a href="#page-d02">기능 &amp; 정책</a>'
                      '</td><td colspan="2"></td></tr>' + rest, result)
        self.assertEqual(self.board.read_text(), text + rest)

    def test_preserve_hidden_content_and_images(self):
        text = ('<span style="font-size:0">비공개</span>'
                '<span style="background:url(image.png)">사진</span>')
        self.board.write_text(text)
        self.assertIn(text, self.run_tool("review", self.board))

    def test_repeated_custom_styles(self):
        style = 'style="display:flex;gap:8px;color:blue;align-items:center;padding:4px"'
        self.board.write_text(f'<div {style}>취소</div>' * 10 + '<div style="display:none">숨김</div>')
        result = self.run_tool("review", self.board)
        self.assertEqual(result.count(style), 1)
        self.assertEqual(result.count("취소"), 10)
        self.assertIn('style="display:none"', result)

    def test_needs(self):
        project = self.root / "project"
        project.mkdir()
        docs = {}
        for key in ("02", "08", "needs"):
            file = f"{key}.dc.html"
            docs[key] = {"boards": [{"file": file}]}
            (project / file).write_text('<script>const x="미정"</script>\n<table>\n'
                                        '<tr><th>기한</th><td><b>미정</b></td></tr></table>\n'
                                        '<p>담당자 기록 <em>없음</em></p>')
        (self.root / "docs-state.json").write_text(json.dumps({"docs": docs}))
        result = json.loads(self.run_tool("needs", "--out", self.root))
        self.assertEqual(len(result), 2)
        self.assertIn("기한", result[0]["row"])
        self.assertIn("미정", result[0]["row"])
        self.assertEqual(result[0]["sources"], [["02", "02.dc.html", 3], ["08", "08.dc.html", 3]])
        self.assertIn("담당자 기록 없음", result[1]["row"])


if __name__ == "__main__":
    unittest.main()
