"""전체 메뉴 트리의 계층과 상세 보드 링크를 검사한다."""
import unittest

import ia_tree
import md_data


SAMPLE = """# 16 IA 정보구조도

## 전체 메뉴 트리

- 자동 생성

## 탐색

### 메뉴 트리 [flow]

| 출발 | 도착 | 조건 |
|---|---|---|
| 상점 | 주문 | 영역 |
| 주문 | 주문 조회 | |
| 주문 조회 | 상세 | |

### 메뉴 노드

| 메뉴 ID | 메뉴 | 상위 | 화면 | 보이는 역할 |
|---|---|---|---|---|
| NAV-001 | 주문 조회 | 주문 | /orders | 회원 |
| NAV-002 | 상세 | 주문 조회 | /orders/1 | 회원 |

## 지원

### 메뉴 트리 [flow]

| 출발 | 도착 | 조건 |
|---|---|---|
| 상점 | 문의 | 영역 |
| 문의 | Q&A | |

### 메뉴 노드

| 메뉴 ID | 메뉴 | 상위 | 화면 | 보이는 역할 |
|---|---|---|---|---|
| NAV-003 | Q&A | 문의 | /help?x=<값> | 비회원 |
"""


class IaTreeTest(unittest.TestCase):
    def tree(self, source):
        return ia_tree.render(md_data.parse("16", source))

    def test_nested_and_escaped(self):
        html = self.tree(SAMPLE)
        self.assertEqual(html.count('href="#artboard-d16-02"'), 2)
        self.assertEqual(html.count('href="#artboard-d16-03"'), 1)
        self.assertRegex(html, r'주문 조회.*?</a><ul>.*?상세')
        self.assertIn("Q&amp;A", html)
        self.assertIn("/help?x=&lt;값&gt;", html)
        self.assertNotIn('id="NAV-', html)

    def test_invalid_menu(self):
        for bad in (SAMPLE.replace("NAV-003", "NAV-001"), SAMPLE.replace("NAV-002", "NAV-2"),
                    SAMPLE.replace("주문 조회 | /orders/1", "주문 | /orders/1"),
                    SAMPLE.replace("| 주문 | 주문 조회 | |", "| 주문 | 잘못된 항목 | |"),
                    SAMPLE.replace("상점 | 문의", "다른 루트 | 문의"),
                    SAMPLE.replace("상점 | 문의", "Q&A | 문의"),
                    SAMPLE.replace("| 문의 | Q&A | |", "| 문의 | Q&A | |\n| 상점 | Q&A | |"),
                    SAMPLE.split("| NAV-003")[0].rsplit("### 메뉴 노드", 1)[0]):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "16"):
                self.tree(bad)


if __name__ == "__main__":
    unittest.main()
