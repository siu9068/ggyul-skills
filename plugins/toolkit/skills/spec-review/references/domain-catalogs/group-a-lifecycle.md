# Group A: Lifecycle-Heavy Domains

> 계약, 보험, 구독, 부동산 등 엔티티의 다단계 라이프사이클 전환이 핵심인 도메인.

---

## A1. 계약/협약 관리 (Contract / Agreement Management)

### 핵심 엔티티 및 라이프사이클

- **계약(Contract)**: 초안 → 협상 → 서명 → 활성 → 연장/갱신 → 만료/해지
- **수정(Amendment)**: 범위 변경, 가격 조정, 기간 연장 — 각각 별도 승인 플로우
- **당사자(Party)**: 계약 주체, 서명자, 보증인, 수혜자 — 역할별 권한 상이
- **부속서(Addendum/Exhibit)**: 본 계약에 종속되나 독자적 유효기간 가능

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "계약 수정" 단일 API | 메타데이터 수정, 범위 변경, 가격 조정, 기간 연장, 당사자 변경 | "계약 수정의 사유를 저장된 레코드만으로 구분할 수 있는가?" |
| "상태 변경" 단일 필드 | 서명, 활성화, 정지, 해지, 만료, 갱신, 복원 | "각 전이에 필요한 전제조건과 부수효과가 별도로 정의되어 있는가?" |
| "갱신 = 새 계약" 혼동 | 기존 계약 연장(동일 조건), 갱신(조건 재협상), 재계약(완전 신규) | "이전 계약과의 계보(predecessor/successor)가 보존되는가?" |

### 이력/계보 필수 요소

- 수정(amendment) 체인: 원본 → 1차 수정 → 2차 수정 → ... (불변 버전 체인)
- 조건 변경 이력: effective_from/to로 특정 날짜의 유효 조건을 복원 가능해야 함
- 서명/승인 기록: 누가, 언제, 어떤 버전을 서명/승인했는지 추적
- 해지/복원 사유: 해지 사유, 복원 조건, 위약금 계산 근거 보존

### 예측 가능한 향후 요구사항

1. 계약 유형별 다른 승인 체인 (금액, 지역, 부서별)
2. 전자서명(e-Signature) 통합
3. 자동 갱신 vs 수동 갱신 로직 분기
4. 다국적/다법역(multi-jurisdiction) 계약 조건 분기
5. 계약서 템플릿 엔진 (조건부 조항 포함/제외)

### 필수 도메인 개념 체크리스트

- [ ] Amendment/addendum chain (수정/부속 체인)
- [ ] Effective date model (유효 시작일/종료일)
- [ ] Renewal vs extension vs re-contract distinction (갱신/연장/재계약 구분)
- [ ] Grace period (유예 기간)
- [ ] SLA tracking (서비스 수준 추적)
- [ ] Penalty/breach handling (위약금/위반 처리)
- [ ] Force majeure clause (불가항력)
- [ ] Assignment/novation (양도/계약 이전)
- [ ] Signatory management (서명자 관리)
- [ ] Version comparison (버전 비교)

---

## A2. 보험/정책 관리 (Insurance / Policy Management)

### 핵심 엔티티 및 라이프사이클

- **보험증권(Policy)**: 인수심사 → 발행 → 활성 → 갱신/변경 → 만료/해지/실효
- **보험금 청구(Claim)**: 접수 → 조사 → 심사 → 결정(승인/거절/부분승인) → 지급 → 종결
- **배서(Endorsement)**: 보장 범위, 피보험자, 보험금액 등 기존 증권의 부분 변경
- **인수심사(Underwriting)**: 위험 평가 → 조건 제시 → 수락/거절/재협상

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "증권 수정" 단일 API | 배서(endorsement), 라이더(rider) 추가, 피보험자 변경, 보장한도 조정, 면책 변경 | "변경 유형별로 보험료 재산정 규칙이 다른데, 구분 가능한가?" |
| "청구 처리" 단일 상태 | 접수, 서류 보완 요청, 조사, 1차 심사, 재심사, 이의 신청, 소송, 지급, 환수 | "각 단계의 SLA와 담당자 할당 규칙이 별도로 정의되어 있는가?" |
| "갱신" 단일 처리 | 자동 갱신(동일 조건), 조건 변경 갱신, 갱신 거절, 실효 후 재가입 | "갱신 시 위험 재평가 여부와 보험료 변경 규칙이 명확한가?" |

### 이력/계보 필수 요소

- 배서 체인: 원본 증권 → 배서1 → 배서2 → ... (각 시점의 보장 조건 복원 가능)
- 보험료 산정 이력: 어떤 위험 요소가 어떤 요율로 반영되었는지 추적
- 청구 심사 결정 기록: 심사관, 판단 근거, 지급액 산정 근거 불변 기록
- 인수심사 기록: 승인/거절 사유, 조건부 승인의 조건 내용

### 예측 가능한 향후 요구사항

1. 재보험(reinsurance) 연계 — 대형 청구 시 재보험사 할당
2. 텔레매틱스/IoT 기반 동적 보험료 (usage-based insurance)
3. 마이크로 보험 / 이벤트 기반 보험 (parametric insurance)
4. 다중 보장 조합 상품 (bundled products)
5. 보험사기 탐지 모델 연동

### 필수 도메인 개념 체크리스트

- [ ] Underwriting rules & decision trail (인수심사 규칙 및 결정 이력)
- [ ] Endorsement chain (배서 체인)
- [ ] Claims reserve (지급 준비금)
- [ ] Loss ratio tracking (손해율 추적)
- [ ] Subrogation (구상권)
- [ ] Salvage (잔존물 처리)
- [ ] Deductible/copay structure (자기부담금/공동부담 구조)
- [ ] Benefit schedule (급여 일정)
- [ ] Policy lapse & reinstatement (실효 및 부활)
- [ ] Waiting period (대기 기간)
- [ ] Exclusion/limitation clauses (면책/제한 조항)

---

## A3. 구독/SaaS/라이선스 관리 (Subscription / SaaS / License Management)

### 핵심 엔티티 및 라이프사이클

- **구독(Subscription)**: 체험 → 활성 → 업그레이드/다운그레이드 → 정지 → 해지/만료
- **플랜(Plan)**: 기능 정의, 가격 정책, 사용량 한도
- **라이선스/시트(License/Seat)**: 할당 → 활성 → 회수/재할당
- **청구 주기(Billing Cycle)**: 월별/연별, 선결제/후결제, 비례배분(proration)

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "플랜 변경" 단일 API | 업그레이드, 다운그레이드, 시트 추가, 시트 제거, add-on 추가/제거 | "각 변경 유형의 과금 규칙(비례배분, 즉시/차기)이 별도 정의되어 있는가?" |
| "구독 취소" 단일 처리 | 즉시 해지, 기간 만료 해지, 환불 동반 해지, 정지(일시 중단), 비자발적 해지(미납) | "해지 유형별 데이터 보존 기간과 재가입 조건이 다른데, 구분되는가?" |
| "사용량 초과" 단일 처리 | 소프트 리밋(경고만), 하드 리밋(차단), 자동 업그레이드, 초과 과금 | "초과 시 대응 정책이 플랜/기능별로 다를 수 있는데, 분기되는가?" |

### 이력/계보 필수 요소

- 플랜 변경 이력: 언제 어떤 플랜에서 어떤 플랜으로, 사유, 비례배분 계산 근거
- 가격 정책 버전: 기존 가입자 가격 보호(grandfathering) 시 어떤 버전 적용 중인지
- 사용량 스냅샷: 청구 시점의 사용량 증빙
- 기능 접근 이력: 다운그레이드 시 프리미엄 데이터 접근 차단 시점과 보존 기간

### 예측 가능한 향후 요구사항

1. 사용량 기반 과금 (usage-based pricing)
2. 기업 고객 커스텀 플랜 / 볼륨 디스카운트
3. 리셀러/파트너 채널 과금
4. 다중 통화 / 다중 세금 관할
5. 자동 다운그레이드 (미납 시) 및 자동 복원

### 필수 도메인 개념 체크리스트

- [ ] Plan hierarchy & feature gating (플랜 계층 및 기능 제한)
- [ ] Usage metering & overage billing (사용량 측정 및 초과 과금)
- [ ] Proration (비례배분)
- [ ] Trial-to-paid conversion (체험→유료 전환)
- [ ] Downgrade data retention (다운그레이드 시 데이터 보존)
- [ ] Seat management (시트 관리)
- [ ] Grandfathering (기존 가입자 가격 보호)
- [ ] Dunning / payment retry (미납 시 재청구)
- [ ] Cancellation grace period (해지 유예 기간)
- [ ] Add-on / module management (부가 기능 관리)

---

## A4. 부동산/임대 관리 (Real Estate / Lease / Property Management)

### 핵심 엔티티 및 라이프사이클

- **임대차 계약(Lease)**: 문의 → 심사 → 계약 → 입주 → 갱신/변경 → 퇴거/만료
- **부동산(Property)**: 매물 등록 → 공실/임대 중/수리 중 → 매각/철거
- **임차인(Tenant)**: 신청 → 심사 → 입주 → 불만/유지보수 요청 → 퇴거
- **유지보수(Maintenance)**: 요청 → 배정 → 진행 → 완료 → 검수

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "계약 변경" 단일 API | 임대료 조정, 기간 연장, 면적 변경, 임차인 추가/제거, 용도 변경 | "각 변경 유형별 승인 절차와 법적 고지 요건이 다른데, 구분 가능한가?" |
| "퇴거" 단일 처리 | 만기 퇴거, 중도 해지, 강제 퇴거, 상호 합의 퇴거, 임대인 사유 퇴거 | "퇴거 유형별 보증금 반환 규칙, 원상복구 기준이 별도 정의되어 있는가?" |

### 이력/계보 필수 요소

- 임대료 변경 이력: 인상률, 사유, 법적 근거, 임차인 통지 기록
- 유지보수 이력: 수리 비용, 임대인/임차인 부담 구분, 시공업체 기록
- 보증금 이동 이력: 납부, 부분 사용(원상복구 비용), 반환

### 예측 가능한 향후 요구사항

1. 복수 부동산 포트폴리오 관리
2. 상업용/주거용 혼합 운영
3. 공용 공간 예약 시스템 연동
4. 자동 임대료 인상 (CPI 연동)
5. 에너지/유틸리티 비용 배분

### 필수 도메인 개념 체크리스트

- [ ] Lease amendment chain (임대차 수정 체인)
- [ ] Security deposit lifecycle (보증금 라이프사이클)
- [ ] Rent escalation rules (임대료 인상 규칙)
- [ ] Move-in/move-out inspection (입퇴거 점검)
- [ ] Common area maintenance (CAM) charges (공용 관리비)
- [ ] Sublease/assignment rules (전대/양도 규칙)
- [ ] Vacancy management (공실 관리)
- [ ] Late payment/eviction process (연체/퇴거 절차)
- [ ] Lease renewal vs new lease distinction (갱신 vs 신규 계약 구분)
- [ ] Property condition history (시설 상태 이력)
