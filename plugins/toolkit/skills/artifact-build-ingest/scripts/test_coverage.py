#!/usr/bin/env python3
"""Self-check for coverage.py: python3 test_coverage.py"""
from coverage import check, check_report

MANIFEST = {"pages": [
    {"id": "F01_Home", "kind": "screen"},
    {"id": "F02_List", "kind": "screen"},
    {"id": "V3_Log", "kind": "superseded"},
    {"id": "TL01", "kind": "task-list"},
]}

SPEC = """# X 스펙
## 요구사항
### 요구사항: 홈
- R1 홈에 "시작" 버튼이 보인다 (출처: F01_Home)
### 기능 요구사항
- **R2** 목록이 보인다 (출처: F02_List)
- [폐기] R3 옛 기능 (출처: F02_List)
## 작업
| # | 작업 | 분류 | 충족 요구사항 | 선행 | 완료 판정 |
| --- | --- | --- | --- | --- | --- |
| T1 | 홈 (출처: TL01) | android | R1 | 없음 | 보인다 |
| T2 | 목록 | android | R2, R3 | T1 | 보인다 |
### 웨이브
- 1차: T1
- 2차: T2
## 출처
### 제외 페이지
- V3_Log: 구버전
"""

assert check(MANIFEST, SPEC) == [], check(MANIFEST, SPEC)

bad = (SPEC.replace("(출처: TL01)", "(출처: NOPE)").replace("| R2, R3 |", "| R3, R9 |")
       .replace("- V3_Log: 구버전", "- GHOST: 없음").replace("- 2차: T2", "- 1차: T2"))
gaps = check(MANIFEST, bad)
for want in ["page-uncovered TL01", "requirement-without-task R2", "task-unknown-requirement T2 R9",
             "source-unknown NOPE", "excluded-unknown GHOST", "dropped-page-not-excluded V3_Log",
             "wave-order T2 not after T1"]:
    assert want in gaps, (want, gaps)
assert "task-not-in-wave T2" in check(MANIFEST, SPEC.replace("- 2차: T2\n", ""))
assert check(MANIFEST, "# 빈 스펙") == [
    "page-uncovered F01_Home", "page-uncovered F02_List", "dropped-page-not-excluded V3_Log",
    "page-uncovered TL01", "no-requirements", "no-task-table", "no-waves"], check(MANIFEST, "# 빈 스펙")

REPORT = """# r1
## 판정
| R | 플랫폼 | 판정 | 근거 | 갭 |
|---|---|---|---|---|
| R1 | android | PASS | shot.png | - |
| R2 | android | FAIL | shot.png | 없음 |
| R2 | ios | UNVERIFIABLE | - | - |
## 갭 태스크
| # | 작업 | 분류 | 충족 요구사항 | 선행 | 완료 판정 |
|---|---|---|---|---|---|
| G1 | 목록 | android | R2 | 없음 | 보인다 |
"""
gaps, c = check_report(SPEC, REPORT)
assert gaps == [] and c == {"PASS": 1, "FAIL": 1, "UNVERIFIABLE": 1}, (gaps, c)
gaps, _ = check_report(SPEC, REPORT.replace("| G1 | 목록 | android | R2 |", "| G1 | 목록 | android | - |")
                       .replace("| R1 | android | PASS", "| R1 | android | MAYBE"))
assert "fail-without-gap-task R2" in gaps and "requirement-without-verdict R1" in gaps, gaps
print("ok")
