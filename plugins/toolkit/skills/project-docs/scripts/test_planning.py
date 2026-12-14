"""서비스 기획과 PRD의 내용, 근거 구분, 기능 연결 검사."""
import unittest

import md_data


PLAN = """# 01 서비스 기획서

## 서비스 제안

### 서비스 개요

| 서비스명 | 주요 고객 | 제공 가치 | 근거 구분 |
|---|---|---|---|
| 주문함 | 판매자 | 배송 전 주문을 모아 본다 | 구현 기준 |

### 대상과 문제 해결

| 대상 고객 | 하려는 일 | 겪는 문제 | 해결 방식 | 기대 효과 | 근거 구분 |
|---|---|---|---|---|---|
| 판매자 | 발송할 주문 파악 | 누락 위험 | 미발송 목록 제공 | 누락 감소 | 가설 |

## 부록 사용자와 업무

### 사용자와 역할

| 역할 ID | 역할명 | 주요 업무 |
|---|---|---|
| ROLE-001 | 판매자 | 주문 관리 |

### 업무 흐름

| 업무 흐름 ID | 업무 흐름 | 시작 역할 |
|---|---|---|
| FLOW-001 | 주문 확인 | 판매자 |

### 업무 흐름도 [flow]

| 출발 | 도착 | 조건 |
|---|---|---|
| 로그인 | 주문 목록 | 성공 |

### 단계별 처리

| 단계 | 역할 | 화면 | 기능 | 하는 일 |
|---|---|---|---|---|
| 1 | 판매자 | 주문 목록 | 주문 조회 | 주문을 확인한다 |
"""
PRD = """# 15 PRD

## 제품 범위

### 제품 목표와 범위

| 목표 ID | 제품 목표 | 적용 범위 | 근거 구분 |
|---|---|---|---|
| GOAL-001 | 발송 대상 식별 | 판매자 주문 조회 | 구현 기준 |

### 사용자 스토리

| 목표 ID | 기능 ID | 역할 ID | 하려는 일 | 필요한 이유 | 근거 구분 |
|---|---|---|---|---|---|
| GOAL-001 | FN-001 | ROLE-001 | 미발송 주문 조회 | 발송 준비 | 구현 기준 |

### 동작과 인수 조건

| 기능 ID | 흐름 구분 | 선행 조건 | 동작 | 기대 결과 | AC ID |
|---|---|---|---|---|---|
| FN-001 | 정상 | 판매자 로그인 | 미발송 선택 | 미발송 목록 | FN-001-AC01 |
| FN-001 | 예외 | 권한 없음 | 주문 접근 | 접근 거절 | FN-001-AC02 |
"""
FUNCTION = """# 02 기능 정의서

## 주문

### 기능 목록

| 기능 ID | 기능명 | 기능 설명 |
|---|---|---|
| FN-001 | 주문 조회 | 발송 대상 조회 |

### 인수 조건

| AC ID | 조건 | 기대 결과 |
|---|---|---|
| FN-001-AC01 | 판매자 로그인 | 미발송 목록 |
| FN-001-AC02 | 권한 없음 | 접근 거절 |
"""


class PlanningTest(unittest.TestCase):
    def check(self, plan=PLAN, prd=PRD, function=FUNCTION):
        docs = {"01": plan, "15": prd, "02": function}
        md_data.validate({k: md_data.parse(k, v) for k, v in docs.items()}, {"02": ["주문 조회"]})

    def test_optional_business_material(self):
        self.check()
        self.check(prd=PRD.replace("구현 기준", "요구 후보"))

    def test_missing_purpose(self):
        for invalid in [PLAN.replace("누락 위험", "기록 없음"), PLAN.replace("가설", "예상"),
                        PLAN.replace("### 대상과 문제 해결", "### 기능 목록"), PLAN.replace("발송할 주문 파악", "")]:
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "01"):
                self.check(plan=invalid)

    def test_missing_requirements(self):
        for invalid in [PRD.split("### 동작과 인수 조건")[0], PRD.replace("발송 준비", "미정"),
                        PRD.replace("정상", "예외"), PRD.replace("FN-001-AC02", "FN-002-AC02"),
                        PRD.replace("FN-001-AC02", "FN-001-AC99"), PRD.replace("구현 기준", "가설"),
                        PRD.replace("GOAL-001 | FN", "GOAL-002 | FN"),
                        PRD.replace("FN-001 | ROLE", "FN-002 | ROLE"), PRD.replace("ROLE-001", "ROLE-002")]:
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "15"):
                self.check(prd=invalid)

    def test_missing_feature(self):
        function = FUNCTION.replace("\n\n### 인수 조건", "\n| FN-002 | 주문 변경 | 옵션 변경 |\n\n### 인수 조건")
        with self.assertRaisesRegex(ValueError, "15.*FN-002"):
            self.check(function=function)


if __name__ == "__main__":
    unittest.main()
