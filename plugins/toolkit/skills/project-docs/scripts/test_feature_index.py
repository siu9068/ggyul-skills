"""02 기능 목록과 상세에서 원문의 순서, 인수 조건, 삭제 이력을 검증한다."""
from copy import deepcopy
import unittest

import document_index
import feature_index
import md_data


FEATURES = """
## 주문 관리

- 조회 범위

### 기능 목록

| 기능 ID | 기능명 | 기능 설명 |
|---|---|---|
| FN-002 | 주문 취소 | 주문을 취소한다 |
| FN-001 | 주문 조회 | 주문 내역을 조회한다 |
"""
CONDITIONS = """
### 인수 조건

| AC ID | 조건 | 기대 결과 |
|---|---|---|
| FN-001-AC01 | 주문 없음 | 빈 목록 |
| FN-002-AC01 | 발송 전 | 취소 가능 |
| FN-001-AC02 | 주문 있음 | 주문 목록 |

- 공통 설명
"""


def parse(body):
    return md_data.parse("02", "# 02 기능 정의서\n" + body)


class FeatureIndexTest(unittest.TestCase):
    def test_first_definition_wins_in_source_order(self):
        boards = parse(FEATURES + "| FN-003 | 주문 변경 | 삭제됨 |\n" + FEATURES)
        self.assertEqual(feature_index.entries(boards), [
            ("FN-002", "주문 취소", "주문을 취소한다", boards[0].name),
            ("FN-001", "주문 조회", "주문 내역을 조회한다", boards[0].name),
        ])

    def test_html_order_and_escaping(self):
        cards = ['<h2 id="feature-FN-002" data-summary="값 &lt; 1">FN-002 주문 &amp; 취소</h2>',
                 '<h2 id="feature-FN-001" data-summary="목록">FN-001 주문 조회</h2>']
        listing = document_index.render({"id": "d02"}, [], cards)
        self.assertIn('href="#feature-FN-002">주문 &amp; 취소</a></td><td>값 &lt; 1</td>', listing)
        self.assertLess(listing.index("주문 &amp; 취소"), listing.index("주문 조회"))

    def test_conflict(self):
        for value in ("주문 조회", "주문 내역을 조회한다"):
            with self.assertRaisesRegex(ValueError, "FN-001"):
                feature_index.entries(parse(FEATURES + FEATURES.replace(value, "변경")))

    def test_group_conditions_without_mutation(self):
        board, = parse(FEATURES + CONDITIONS)
        original = deepcopy(board)
        parts = feature_index.details(board)
        self.assertEqual(board, original)
        self.assertEqual([(kind, [r[0] for r in item.data] if kind == "table" else item)
                          for kind, item in parts], [
            ("item", "조회 범위"),
            ("feature", ("FN-002", "주문 취소")), ("table", ["FN-002"]),
            ("heading", "인수 조건"), ("table", ["FN-002-AC01"]),
            ("feature", ("FN-001", "주문 조회")), ("table", ["FN-001"]),
            ("heading", "인수 조건"), ("table", ["FN-001-AC01", "FN-001-AC02"]),
            ("item", "공통 설명"),
        ])

    def test_no_rows_lost(self):
        board, = parse(FEATURES + "| FN-003 | 주문 변경 | 삭제됨 |\n"
                       + CONDITIONS.replace("FN-002-AC01", "FN-004-AC01"))
        rendered = [(table.head, row) for kind, table in feature_index.details(board)
                    if kind == "table" for row in table.data]
        self.assertCountEqual(rendered, [(head, row) for head, row, _ in board.rows])

    def test_unrelated_parts_and_standalone_conditions(self):
        boards = parse(FEATURES.replace("기능 설명", "출처") + "\n## 별도 조건\n" + CONDITIONS)
        self.assertEqual(feature_index.entries(boards), [])
        for board in boards:
            self.assertEqual(feature_index.details(board), board.parts)


if __name__ == "__main__":
    unittest.main()
