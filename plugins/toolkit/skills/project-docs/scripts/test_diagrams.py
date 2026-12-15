"""Markdown 표에서 만드는 정적 도식. python3 -B test_diagrams.py"""
import re
import unittest
from xml.etree import ElementTree as ET

from diagrams import render
from measure_heights import diagram_issue


class DiagramTest(unittest.TestCase):
    def svg(self, kind, rows):
        raw = render(kind, list("가나다라마바사"[:len(rows[0])]), rows, "d18-01-1")
        root = ET.fromstring(raw)
        self.assertEqual(root.get("role"), "img")
        self.assertTrue(root.get("aria-label"))
        frame = list(map(float, root.get("viewBox").split()))
        nodes, segments = [], []
        for i, elem in enumerate(root.iter()):
            if "data-node" in elem.attrib and elem.tag.endswith("rect"):
                x, y, w, h = (float(elem.get(k)) for k in ("x", "y", "width", "height"))
                nodes.append((x, y, x + w, y + h))
            if "marker-end" in elem.attrib or "data-connector" in elem.attrib:
                x, y = map(float, re.match(r"M([\d.]+) ([\d.]+)", elem.get("d")).groups())
                for axis, value in re.findall(r"([HV])([\d.]+)", elem.get("d")):
                    u, v = (float(value), y) if axis == "H" else (x, float(value))
                    segments.append((i, x, y, u, v))
                    x, y = u, v
            if elem.tag.endswith("text"):
                self.assertTrue(0 < float(elem.get("y")) < frame[3])
        self.assertIsNone(diagram_issue(frame, nodes, segments))
        self.assertNotIn("<script", raw)
        return raw

    def test_flow(self):
        rows = [["시작", "권한 확인", ""], ["권한 확인", "저장", "허용"],
                ["저장", "종료", ""], ["권한 확인", "중단", "미허용"], ["중단", "종료", "기록"]]
        svg = self.svg("flow", rows)
        self.assertIn("<polygon", svg)
        self.assertEqual(svg.count("marker-end="), len(rows))
        self.assertIn("&lt;script&gt;", self.svg("architecture", [["웹", "API", "<script>"]]))
        self.assertIn("<circle", self.svg("state", [["시작", "영업", "개점"], ["영업", "마감", "종료"],
                                                   ["마감", "영업", "재개"], ["마감", "종료", "폐업"]]))

    def test_split_repeated_nodes(self):
        rows = [["시작", "선택", "진입"]]
        for i in range(6):
            rows.extend([["선택", f"경로{i}", f"분기{i}"], [f"경로{i}", "선택", f"재시도{i}"]])
        for kind in ("flow", "state", "architecture"):
            with self.subTest(kind=kind):
                raw = render(kind, ["출발", "도착", "조건"], rows, "d18-01-1")
                svgs = ET.fromstring("<root>" + raw + "</root>")
                self.assertGreater(len(svgs), 1)
                self.assertEqual(raw.count("marker-end="), len(rows))
                self.assertEqual(len(set(re.findall(r'<marker id="([^"]+)"', raw))), len(svgs))
                for svg in svgs:
                    self.assertLessEqual(len(svg.findall('.//*[@data-node]')), 12)
                    marker = svg.find('.//{*}marker').get("id")
                    for line in svg.findall('.//*[@marker-end]'):
                        self.assertEqual(line.get("marker-end"), f"url(#{marker})")
                    if kind == "state":
                        self.assertFalse(svg.findall('.//{*}rect[@fill="none"]'))
                for _, _, caption in rows:
                    self.assertEqual(raw.count(f">{caption}</text>"), 1)

    def test_models(self):
        for kind in ("class", "erd"):
            rows = [["Order", "PK id, FK user_id", "User", "N:1"], ["User", "PK id, name", "", ""]]
            svg = self.svg(kind, rows)
            self.assertIn("FK user_id", svg)
            self.assertIn("N:1", svg)
            self.assertEqual(svg.count("data-node="), 2)

    def test_sequence(self):
        rows = [["1", "사용자", "서버", "입력", "형식", "요청", ""],
                ["1", "사용자", "서버", "입력", "제한", "요청", ""],
                ["2", "서버", "서버", "긴동작" * 18, "", "", "검증 성공"],
                ["3", "서버", "사용자", "결과", "", "응답", ""]]
        svg = self.svg("sequence", rows)
        self.assertEqual(svg.count("marker-end="), 3)
        self.assertIn('stroke-dasharray="7 5"', svg)
        self.assertIn("검증 성공", svg)
        self.assertEqual(self.svg("sequence", rows), svg)

    def test_wireframe_regions(self):
        headers = ["화면 ID", "영역", "유형", "레이블", "값"]
        def draw(rows, uid="d04-02"):
            return render("screen", headers, [["SCR-001", "영역", *row] for row in rows], uid)
        rows = [("사이드바", "탐색", "홈, 목록"), ("상단바", "경로", "계정"),
                ("필터", "검색", "기간, 상태"), ("표", "주문", "번호, <항목>, 금액"),
                ("모달", "변경", "저장, 취소")]
        html = draw(rows)
        self.assertIn('class="sb-body"', html)
        self.assertIn('<span>번호</span><span>&lt;항목&gt;</span><span>금액</span>', html)
        self.assertEqual(re.findall('data-n="([0-9]+)"', html), list("12345"))
        fields = draw([("필터", "상태", "조회, `가, 나. 다.`, 등급 `<1,2>`")])
        self.assertIn("<span>조회</span><span><code>가, 나. 다.</code></span>"
                      "<span>등급 <code>&lt;1,2&gt;</code></span>", fields)
        self.assertNotIn("사이드바", draw([("본문", "바로 이동", "")]))
        self.assertIn('data-kind="브랜드"', draw([("입력", "메일", ""), ("브랜드", "로고", "")]))
        with self.assertRaises(ValueError):
            draw(rows, "d05-01")
        with self.assertRaises(ValueError):
            draw([("비밀번호", "비밀번호", "노출")])

    def test_screen(self):
        headers = ["화면 ID", "영역", "유형", "레이블", "값"]
        data = [["SCR-001", "검색", "입력", "이름", "<script>"], ["SCR-001", "검색", "버튼", "찾기", ""]]
        with self.assertRaisesRegex(ValueError, "04 전용"):
            render("screen", headers, data, "d05-01-1")
        numbered = render("screen", headers, data, "d04-01-1")
        self.assertIn("&lt;script&gt;", numbered)
        self.assertNotIn("<script", numbered)
        self.assertEqual(re.findall(r'data-n="(\d+)"', numbered), ["1", "2"])

    def test_reject_invalid(self):
        for kind, rows in (("flow", [["시작", "", ""]]), ("sequence", [["1", "A", "B", "X", "", "추정"]]),
                           ("erd", [["A", "id", "B", "N:1"]]), ("bad", [["A", "B", "C"]]),
                           ("screen", [["SCR-001", "검색", "버툰", "찾기", ""]])):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.svg(kind, rows)
        with self.assertRaises(ValueError):
            render("flow", ["출발", "도착", "조건"], [["A", "B"]], "uid")
        with self.assertRaises(ValueError):
            render("flow", ["출발", "도착", "조건"], [["A", "B", ""]], 'x" onload="run()')


if __name__ == "__main__":
    unittest.main()
