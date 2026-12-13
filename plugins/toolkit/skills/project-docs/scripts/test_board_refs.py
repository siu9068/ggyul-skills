"""2차 참조 처리 회귀 테스트. python3 -B test_board_refs.py"""
import tempfile
from types import SimpleNamespace
import unittest
from pathlib import Path

import board_refs
import docs_state as ds


class BoardRefsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.project = self.out / "project"
        self.project.mkdir()
        self.docs = {
            k: {"page": "p" + k, "boards": [{"file": k + ".dc.html", "title": ds.page_name(k)}]}
            for k in ("02", "03")
        }
        ds.save(self.out, {"docs": self.docs})
        self.owner = self.project / "02.dc.html"
        self.owner.write_text('<h1 id="FN-001">주문 취소</h1>')
        self.board = self.project / "03.dc.html"
        self.span = '<span data-unowned="02" data-ref="FN-001">주문 &amp; 취소</span>'
        self.board.write_text(self.span)

    def test_index_link_and_repeat(self):
        self.assertEqual(board_refs.run(self.out)["02"], {"page": "p02", "boards": [
            {"file": self.owner.name, "title": "02 기능 정의서", "ids": ["FN-001"]}]})
        self.assertEqual(self.board.read_text(), self.span)
        self.board.write_bytes(('본문\r\n' + self.span + '<span data-unowned="02">FN-001</span>'
                                '<span data-unowned="02" data-ref="page">기능 정의서</span>').encode())
        self.assertEqual(board_refs.run(self.out, "03"), {"doc": "03", "changed": [self.board.name], "unresolved": {}})
        self.assertEqual(self.board.read_bytes(), ('본문\r\n<a href="#artboard-02">주문 &amp; 취소</a>'
                                                  '<a href="#artboard-02">FN-001</a>'
                                                  '<a href="#page-p02">기능 정의서</a>').encode())
        self.assertEqual(board_refs.run(self.out, "03")["changed"], [])
        self.assertEqual(ds.load(self.out), {"docs": self.docs})

    def test_ambiguous_and_hidden(self):
        raw = ('<span data-unowned="02">주문 취소</span><span data-unowned="04">FN-001</span>'
               '<span data-unowned="02">page</span><span data-unowned="02" data-ref="page">AB-08</span>'
               '<span data-unowned="02">FN-002</span><span data-unowned="02" data-ref="page"><b>문서</b></span>'
               '<span data-unowned="02" data-ref="FN-001">FN-002</span>')
        raw += "".join(f"<{tag}>{self.span}</{tag}>" for tag in ("a", "code", "pre", "svg", "script"))
        raw += f"<!-- {self.span} -->"
        self.board.write_text(raw)
        result = board_refs.run(self.out, "03")
        self.assertTrue(result["unresolved"][self.board.name])
        self.assertEqual(self.board.read_text(), raw)

    def test_duplicate_or_wrong_owner(self):
        for html in ('<div id="FN-001"></div><div id="FN-001"></div>', '<svg><g id="FN-001"></g></svg>'):
            self.owner.write_text(html)
            self.assertEqual(board_refs.run(self.out, "03")["changed"], [])
        self.owner.write_text('<div id="API-001"></div>')
        self.board.write_text(self.span.replace("FN-001", "API-001"))
        self.assertEqual(board_refs.run(self.out, "03")["changed"], [])

    def test_final_check_requires_known_targets(self):
        args = SimpleNamespace(root=str(self.out), out=self.out, doc="03", files=None, prev=None)
        self.board.write_text(self.span + '<span data-unowned="02" data-ref="page">기능 정의서</span>')
        self.assertNotEqual(ds.check_doc(args, ds.load(self.out), ds.scan, final=True), 0)
        board_refs.run(self.out, "03")
        self.assertEqual(ds.check_doc(args, ds.load(self.out), ds.scan, final=True), 0)

    def test_preview(self):
        preview = board_refs.run(self.out, "03", preview=True)
        self.assertEqual(self.board.read_text(), self.span)
        board_refs.run(self.out, "03")
        self.assertEqual(preview, {self.board.name: self.board.read_text()})

    def test_upstream_failed(self):
        ds.save(self.out, {"docs": self.docs, "run": {"closed": ["02"]}})
        with self.assertRaises(ds.Fail):
            board_refs.run(self.out, "03")
        self.assertEqual(self.board.read_text(), self.span)

    def test_frozen_and_unsafe(self):
        ds.save(self.out, {"docs": self.docs, "frozen": True})
        with self.assertRaises(ds.Fail):
            board_refs.run(self.out, "03")
        self.docs["03"]["boards"][0]["file"] = "../03.dc.html"
        ds.save(self.out, {"docs": self.docs})
        with self.assertRaises(ds.Fail):
            board_refs.run(self.out, "03")
        self.assertEqual(self.board.read_text(), self.span)


if __name__ == "__main__":
    unittest.main()
