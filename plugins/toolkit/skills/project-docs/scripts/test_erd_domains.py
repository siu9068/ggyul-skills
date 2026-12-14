"""07 도메인별 관계도의 테이블, 키, 연결과 탐색을 검증한다."""
import unittest
from xml.etree import ElementTree

import md_data
from erd_domains import Domains
from erd_overview import overview


COLUMNS = """### 컬럼
| 컬럼 | 타입 | 필수 | 키 | 설명 | 정보 분류 |
|---|---|---|---|---|---|"""

SAMPLE = f"""# 07 테이블 정의서와 ERD
## 전체 ERD
- 자동 생성
## 계정 & 권한
### 테이블 목록
| 테이블 ID | 테이블 | 용도 |
|---|---|---|
| TBL-001 | users | 계정 |
| TBL-002 | grants | 권한 |
## 조직
### 테이블 목록
| 테이블 ID | 테이블 | 용도 |
|---|---|---|
| TBL-003 | teams | 부서 |
| TBL-004 | holidays | 공휴일 |
## TBL-001 계정
{COLUMNS}
| id | integer | 예 | PK | 번호 | 업무 |
| manager | integer | 아니오 | FK users.id | 관리자 | 업무 |
## TBL-001 계정 속성
{COLUMNS}
| name | varchar | 예 | 없음 | 이름 | 업무 |
## TBL-002 권한
{COLUMNS}
| owner | integer | 예 | PK owner + team, FK users.id | 계정 | 업무 |
| team | integer | 예 | PK owner + team, FK teams.id | 부서 | 업무 |
| issuer | integer | 예 | FK users.id | 부여자 | 업무 |
## TBL-003 부서
{COLUMNS}
| id | integer | 예 | PK | 번호 | 업무 |
## TBL-004 공휴일
{COLUMNS}
| day | date | 예 | PK | 날짜 | 업무 |
## 관계
### 관계 [erd]
| 이름 | 필드 | 참조 대상 | 관계 |
|---|---|---|---|
| users | PK id, FK manager | users | manager N:1 |
| grants | FK owner, FK team, FK issuer | users | owner N:1 |
| grants | FK owner, FK team, FK issuer | users | issuer N:1 |
| grants | FK owner, FK team, FK issuer | teams | team N:1 |
| teams | PK id | | |
"""


class DomainTest(unittest.TestCase):
    def setUp(self):
        self.boards = md_data.parse("07", SAMPLE)
        self.domains = Domains(self.boards)

    def test_navigation_and_isolated_table(self):
        index = self.domains.index()
        self.assertIn("계정 &amp; 권한", index)
        root = ElementTree.fromstring(f"<root>{index}</root>")
        self.assertTrue(root.findall(".//table/thead/tr/th"))
        for i, title in ((2, "계정 & 권한"), (3, "조직")):
            link = root.find(f'.//table/tbody/tr/td//a[@href="#artboard-d07-{i:02}"]')
            self.assertIsNotNone(link)
            self.assertIn(title, "".join(link.itertext()))
        counts = ["".join(td.itertext()).strip() for td in root.findall(".//table/tbody/tr/td")]
        self.assertEqual(sum(value in ("2", "2개") for value in counts), 2)
        self.assertIn('data-table="holidays"', self.domains.diagram(self.boards[2]))

    def test_neutral_diagrams_keep_key_labels_and_relations(self):
        overall = overview(self.boards, self.domains)
        domain = self.domains.diagram(self.boards[1])
        for raw in (overall, domain, self.domains.index()):
            for color in ("#22558b", "#12675f", "#fff6df", "#eef5fc", "#885000", "#245288"):
                self.assertNotIn(color, raw.lower())
        self.assertEqual(len(ElementTree.fromstring(overall).findall(".//*[@data-relation]")), 4)
        svg = ElementTree.fromstring(domain)
        for field, label in (("id", "PK"), ("manager", "FK")):
            row = svg.find(f'.//*[@data-table="users"]//*[@data-field="{field}"]')
            self.assertIn(label, "".join(row.itertext()))

    def test_fourth_attribute_fits_in_place_of_more_link(self):
        fields = "".join(f"| field_{i} | text | 아니오 | 없음 | 설명 | 업무 |\n" for i in range(4))
        boards = md_data.parse("07", SAMPLE.replace("## 관계", fields + "## 관계", 1))
        svg = Domains(boards).diagram(boards[2])
        self.assertIn('data-field="field_3"', svg)
        self.assertNotIn("나머지 컬럼", svg)

    def test_shared_target_when_all_references_are_external(self):
        sample = SAMPLE.replace("## 조직", """## 권한
### 테이블 목록
| 테이블 ID | 테이블 | 용도 |
|---|---|---|
| TBL-005 | roles | 업무 권한 |
## 조직""")
        sample += f"""
## TBL-005 업무 권한
{COLUMNS}
| maker | integer | 예 | FK users.id | 생성자 | 업무 |
| editor | integer | 예 | FK users.id | 편집자 | 업무 |
## 권한 참조
### 관계 [erd]
| 이름 | 필드 | 참조 대상 | 관계 |
|---|---|---|---|
| roles | FK maker, FK editor | users | maker N:1 |
| roles | FK maker, FK editor | users | editor N:1 |
| users | PK id | | |
"""
        boards = md_data.parse("07", sample)
        svg = Domains(boards).diagram(boards[2])
        self.assertIn('data-table="users"', svg)
        self.assertIn('data-fk="roles.editor"', svg)
        self.assertNotIn('data-field="manager"', svg)

    def test_split_columns_and_edges(self):
        raw = self.domains.diagram(self.boards[1])
        self.assertEqual(raw, self.domains.diagram(self.boards[1]))
        svg = ElementTree.fromstring(raw)
        name = svg.find('.//*[@data-table="users"]//*[@data-field="name"]')
        self.assertIn("varchar", "".join(name.itertext()))
        for field in ("owner", "team"):
            row = svg.find(f'.//*[@data-table="grants"]//*[@data-field="{field}"]')
            for key in ("PK", "FK"):
                self.assertIn(key, "".join(row.itertext()))
        paths = [svg.find(f'.//{{*}}path[@data-fk="{field}"]').attrib["d"]
                 for field in ("grants.owner", "grants.issuer", "users.manager")]
        self.assertEqual(len(set(paths)), 3)
        links = [a.get("href") for a in svg.findall(".//{*}a") if "teams.id" in "".join(a.itertext())]
        self.assertTrue(set(links) & {"#artboard-d07-03", "#artboard-d07-07"})


if __name__ == "__main__":
    unittest.main()
