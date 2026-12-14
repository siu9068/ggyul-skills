"""08 API 목록은 요청 대상의 정의를 복제하지 않고 상세 보드로 연결한다."""
import unittest

import api_index
import docs_state
import md_data


def detail(ident, path, method="GET", description="상세 조회"):
    return f"""
## {ident} 상세

### 요청 대상

| API ID | 메서드 | 경로 | 설명 | 필요 권한 |
|---|---|---|---|---|
| {ident} | {method} | {path} | {description} | 관리자 |
"""


def boards(*parts):
    return md_data.parse("08", "# 08 API 명세서\n\n## API 목록\n\n- 자동 생성\n" + "".join(parts))


class IndexTest(unittest.TestCase):
    def test_detail_links_and_no_extra_ids(self):
        source = boards(detail("API-002", "/list", "POST"), "\n## API-002 응답\n\n- 201\n",
                        detail("API-001", "/list"), detail("API-001", "/list"))
        doc = api_index.render(source)
        parser = docs_state.Scan()
        parser.feed(doc)
        self.assertEqual(parser.ids, [])
        self.assertEqual(parser.links, [("#artboard-d08-04", "API-001"), ("#artboard-d08-04", "/list"),
                                        ("#artboard-d08-02", "API-002"), ("#artboard-d08-02", "/list")])
        self.assertEqual(source[1].ids, ["API-002"])
        self.assertEqual(source[3].ids, ["API-001"])
        self.assertIn("<thead>", doc)
        self.assertIn("관리자", doc)
        self.assertIn("상세 조회", doc)
        self.assertIn("POST", doc)

    def test_cross_reference_before_detail(self):
        source = boards("\n## 접근 범위\n\n- API-001 공개\n", detail("API-001", "/health"))
        self.assertNotIn("API-001", source[1].ids)
        self.assertIn("API-001", source[2].ids)
        self.assertIn('href="#artboard-d08-03">API-001', api_index.render(source))

    def test_only_request_details(self):
        other = detail("API-002", "/example").replace("요청 대상", "응답 예시")
        removed = detail("API-003", "/removed", description="삭제됨")
        source = boards(detail("API-001", "/orders"), other, removed)
        self.assertEqual(list(api_index.entries(source)), ["API-001"])

    def test_conflicting_details(self):
        for revised in [detail("API-001", "/new"), detail("API-001", "/a", description="다른 설명")]:
            with self.assertRaisesRegex(ValueError, "API-001"):
                api_index.render(boards(detail("API-001", "/a"), revised))

    def test_escape(self):
        doc = api_index.render(boards(detail("API-010", "/a?b=4&d=5", description="<img>")))
        self.assertIn("/a?b=4&amp;d=5", doc)
        self.assertIn("&lt;img&gt;", doc)
        self.assertNotIn("<img>", doc)


if __name__ == "__main__":
    unittest.main()
