"""07 전체 ERD의 테이블 목록, FK 대응과 배치 검증."""
import unittest
import re
from xml.etree import ElementTree

import md_data
from erd_overview import overview


SAMPLE = """# 07 테이블 정의서와 ERD

## 업무

### 테이블 목록

| 테이블 ID | 테이블 | 용도 |
|---|---|---|
| TBL-001 | accounts | 계정 |
| TBL-002 | orders | 주문 |
| TBL-003 | logs | A & B |
| TBL-004 | storage | 보관 |

## 주문

### 관계 [erd]

| 이름 | 필드 | 참조 대상 | 관계 |
|---|---|---|---|
| orders | FK owner, FK seller | accounts | owner N:1 |
| orders | FK owner, FK seller | accounts | seller N:1 |
| accounts | PK id | | |

## 계정

### 관계 [erd]

| 이름 | 필드 | 참조 대상 | 관계 |
|---|---|---|---|
| orders | FK owner | accounts | owner N:1 |
| accounts | FK manager | accounts | manager N:1 |
| logs | FK order_id | orders | order_id 1:1 |
"""


class OverviewTest(unittest.TestCase):
    def test_union(self):
        boards = md_data.parse("07", SAMPLE)
        html = overview(boards)
        self.assertEqual(html, overview(boards))
        svg = ElementTree.fromstring(html)
        self.assertEqual(sorted(n.get("data-node") for n in svg.findall(".//*[@data-node]")),
                         ["accounts", "logs", "orders", "storage"])
        edges = svg.findall(".//*[@data-relation]")
        self.assertCountEqual([(e.get("data-source"), e.get("data-target"), e.get("data-relation")) for e in edges],
                              [("orders", "accounts", "owner N:1"), ("orders", "accounts", "seller N:1"),
                               ("accounts", "accounts", "manager N:1"), ("logs", "orders", "order_id 1:1")])
        self.assertEqual(len({e.get("d") for e in edges}), 4)
        for e in edges:
            self.assertIn(e.get("data-relation"), e.find("{*}title").text)
            self.assertTrue(e.get("marker-end"))
        self.assertIn("A &amp; B", html)

    def test_reject_unknown_or_conflicting_rows(self):
        for before, after in [("TBL-003", "TBL-002"), ("logs | A", "orders | A"),
                              ("| accounts | seller", "| broken | seller"),
                              ("| logs | FK", "| missing | FK"), ("| seller N:1 |", "| |"),
                              ("| accounts | seller N:1", "| logs | owner N:1")]:
            with self.subTest(after=after), self.assertRaises(ValueError):
                overview(md_data.parse("07", SAMPLE.replace(before, after)))

    def test_missing_column_reference(self):
        columns = """
## TBL-002 주문
### 컬럼
| 컬럼 | 키 |
|---|---|
| owner | FK accounts.id |
"""
        overview(md_data.parse("07", SAMPLE + columns))
        with self.assertRaisesRegex(ValueError, "전체 ERD 관계 누락"):
            overview(md_data.parse("07", SAMPLE + columns.replace("owner", "reviewer")))

    def test_no_edges(self):
        only_catalog = SAMPLE.partition("## 주문")[0]
        svg = ElementTree.fromstring(overview(md_data.parse("07", only_catalog)))
        self.assertEqual(len(svg.findall(".//*[@data-node]")), 4)
        self.assertFalse(svg.findall(".//*[@data-relation]"))

    def test_many_foreign_keys(self):
        # 참조가 집중된 테이블에서 포트가 겹치거나 연결선이 다른 상자를 통과하는지 검사한다.
        rows = [f"| TBL-{i:03} | entity_{i} | 항목 |" for i in range(5, 60)]
        links = [f"| entity_{i} | FK account_id | accounts | account_id N:1 |" for i in range(5, 60)]
        md = SAMPLE.replace("\n\n## 주문", "\n" + "\n".join(rows) + "\n\n## 주문")
        svg = ElementTree.fromstring(overview(md_data.parse("07", md + "\n".join(links))))
        boxes = [tuple(int(n.get(attr)) for attr in ("x", "y", "width", "height"))
                 for n in svg.findall(".//*[@data-node]")]
        self.assertEqual(len(boxes), 59)
        ports = set()
        for e in svg.findall(".//*[@data-relation]"):
            x, y, a, b, c, d, u, v = map(int, re.findall(r"-?\d+", e.get("d")))
            self.assertNotIn((u, v), ports)
            ports.add((u, v))
            for i in range(1, 32):
                t, s = i / 32, 1 - i / 32
                px = x*s**3 + 3*a*s*s*t + 3*c*s*t*t + u*t**3
                py = y*s**3 + 3*b*s*s*t + 3*d*s*t*t + v*t**3
                self.assertFalse(any(l < px < l+w and top < py < top+h for l, top, w, h in boxes))


if __name__ == "__main__":
    unittest.main()
