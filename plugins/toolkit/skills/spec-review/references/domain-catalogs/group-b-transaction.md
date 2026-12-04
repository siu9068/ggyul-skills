# Group B: Transaction/Money-Heavy Domains

> 금융 거래, 결제, 정산이 핵심인 도메인. 이중 처리 방지, 정합성, 규제 준수가 핵심.

---

## B1. 은행/핀테크/대출 (Banking / Fintech / Lending)

### 핵심 엔티티 및 라이프사이클

- **계좌(Account)**: 개설 → 활성 → 동결/정지 → 해지/휴면
- **거래(Transaction)**: 생성 → 승인/검증 → 정산 → 완료/취소/환불
- **대출(Loan)**: 신청 → 심사 → 승인/거절 → 실행 → 상환(원리금) → 완제/연체/부도
- **이체(Transfer)**: 요청 → 검증(한도/사기탐지) → 처리 → 확인/실패

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "거래" 단일 엔티티 | 입금, 출금, 이체, 수수료, 이자, 환전, 투자, 배당 | "거래 유형별 원장 분개 규칙, 규제 보고 분류, 취소/환불 규칙이 별도 정의되어 있는가?" |
| "계좌 상태 변경" 단일 | 동결(법원), 동결(사기의심), 정지(미납), 정지(KYC 미비), 해지(고객), 해지(은행) | "각 동결/정지 사유별 해제 조건과 잔액 처리 규칙이 다른데, 구분되는가?" |
| "대출 변경" 단일 API | 금리 변경, 만기 연장, 중도 상환, 연체 관리, 채무 재조정, 대위변제 | "각 변경이 상환 스케줄과 이자 계산에 미치는 영향이 별도 정의되어 있는가?" |

### 이력/계보 필수 요소

- **복식부기(Double-entry)**: 모든 거래는 차변/대변 쌍으로 기록, 삭제 불가
- **거래 역전(Reversal) 연결**: 원래 거래 ID와 역전 거래 ID 간 명시적 링크
- **이자율 변경 이력**: 어떤 이율이 언제부터 언제까지 적용되었는지
- **대출 상환 스케줄 버전**: 조건 변경 시 이전/이후 스케줄 모두 보존
- **KYC/AML 심사 기록**: 심사 시점, 결과, 사용된 문서, 심사자

### 예측 가능한 향후 요구사항

1. 다중 통화 / 환전 / 크로스보더 이체
2. 오픈뱅킹 API 연동
3. 실시간 사기탐지 / AML 스크리닝
4. 규제 보고 자동화 (바젤, IFRS 등)
5. 디지털 자산 / 토큰 관리

### 필수 도메인 개념 체크리스트

- [ ] Double-entry accounting (복식부기)
- [ ] Reconciliation (대사/정산)
- [ ] Settlement & clearing (결제/청산)
- [ ] AML/KYC checks (자금세탁방지/고객확인)
- [ ] Interest accrual (이자 발생)
- [ ] Loan amortization schedule (대출 상환 스케줄)
- [ ] Collateral management (담보 관리)
- [ ] Regulatory capital (자기자본 규제)
- [ ] Transaction reversal linkage (거래 취소 연결)
- [ ] Overdraft/credit limit management (당좌대월/한도 관리)
- [ ] Dormancy/escheatment rules (휴면/국고 귀속 규칙)

---

## B2. 이커머스/마켓플레이스/리테일 (E-Commerce / Marketplace / Retail)

### 핵심 엔티티 및 라이프사이클

- **주문(Order)**: 장바구니 → 주문 생성 → 결제 → 이행 → 배송 → 완료/취소/반품
- **상품(Product)**: 등록 → 판매 중 → 품절/재입고 → 단종/숨김
- **결제(Payment)**: 시도 → 승인/거절 → 매입 → 정산/환불
- **반품/교환(Return/Exchange)**: 요청 → 승인 → 수거 → 검수 → 환불/교환 완료

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "주문 수정" 단일 API | 수량 변경, 상품 추가/제거, 배송지 변경, 부분 취소, 전체 취소, 교환 | "각 수정 유형별 결제 조정(추가 청구/부분 환불) 규칙이 별도인데, 구분되는가?" |
| "환불" 단일 처리 | 전액 환불, 부분 환불, 스토어 크레딧, 포인트 환급, 쿠폰 재발급, 교환 차액 | "환불 수단별 회계 처리(매출 차감, 비용 처리)가 다른데, 명확한가?" |
| "재고" 단일 숫자 | 가용 재고, 예약 재고(장바구니), 출고 중 재고, 반품 입고 대기, 불량 재고 | "각 재고 상태 간 전이 규칙과 가용 재고 계산 공식이 정의되어 있는가?" |

### 이력/계보 필수 요소

- 주문 수정 이력: 원래 주문 → 수정1 → 수정2 (각 시점의 주문 스냅샷)
- 가격 변경 이력: 상품 가격, 프로모션 적용, 쿠폰 할인 내역
- 결제-환불 연결: 원래 결제 ID와 환불 거래 ID 간 명시적 링크
- 재고 이동 이력: 입고, 출고, 반품, 폐기, 재고 조정 — 각각 사유 기록

### 예측 가능한 향후 요구사항

1. 멀티 벤더 / 마켓플레이스 전환 (분할 결제, 수수료)
2. 해외 직배송 / 관세 / 다중 통화
3. 구독형 주문 (정기배송)
4. 옴니채널 (온라인+오프라인 재고 통합)
5. 동적 가격 / A/B 테스트 가격

### 필수 도메인 개념 체크리스트

- [ ] Cart abandonment handling (장바구니 이탈 처리)
- [ ] Partial fulfillment (부분 이행)
- [ ] Split shipment (분할 배송)
- [ ] Return/refund lifecycle (반품/환불 라이프사이클)
- [ ] Dispute resolution (분쟁 해결)
- [ ] Inventory reservation vs deduction (재고 예약 vs 차감)
- [ ] Product variant / SKU management (상품 변형/SKU 관리)
- [ ] Promotion / coupon stacking rules (프로모션/쿠폰 중복 적용 규칙)
- [ ] Tax calculation per jurisdiction (관할별 세금 계산)
- [ ] Revenue recognition timing (수익 인식 시점)

---

## B3. 결제/빌링/정산 (Payment / Billing / Settlement)

### 핵심 엔티티 및 라이프사이클

- **청구서(Invoice)**: 생성 → 발송 → 수납/미납 → 연체 → 완납/대손처리
- **결제(Payment)**: 시도 → PG 요청 → 승인/거절 → 매입 → 정산
- **정산(Settlement)**: 거래 집계 → 수수료 차감 → 정산금 확정 → 지급
- **크레딧(Credit)**: 발행 → 사용 가능 → 사용/만료/회수

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "결제" 단일 처리 | 카드 결제, 계좌이체, 포인트, 크레딧, 복합결제, 후결제 | "결제 수단별 취소/환불 규칙과 정산 시점이 다른데, 각각 정의되어 있는가?" |
| "환불" 단일 처리 | 원결제 수단 환불, 크레딧 전환, 부분 환불, 취소 환불, 클레임 환불 | "환불 경로별 회계 분개와 PG 연동이 다른데, 구분되는가?" |

### 이력/계보 필수 요소

- 결제 시도 전체 로그: 성공뿐 아니라 실패 시도도 보존 (사기 탐지, CS 대응)
- 청구서-결제 연결: 하나의 청구서에 복수 결제, 하나의 결제에 복수 청구서 매핑
- 정산 내역: 거래별 수수료 산정 근거, 정산 주기별 집계 스냅샷
- 크레딧 사용 이력: 발행 사유, 사용처, 잔액 변동 추적

### 필수 도메인 개념 체크리스트

- [ ] Idempotency for payment operations (결제 멱등성)
- [ ] Payment retry / dunning (재청구)
- [ ] Refund vs credit distinction (환불 vs 크레딧 구분)
- [ ] Multi-method payment (복합결제)
- [ ] Settlement cycle & reconciliation (정산 주기 및 대사)
- [ ] Chargeback handling (차지백 처리)
- [ ] Invoice lifecycle (청구서 라이프사이클)
- [ ] Tax withholding (원천징수)
- [ ] Currency conversion & rounding (환전 및 반올림)
- [ ] PCI-DSS compliance (카드정보 보안)

---

## B4. 회계/ERP/재무 (Accounting / ERP / Financial)

### 핵심 엔티티 및 라이프사이클

- **분개(Journal Entry)**: 생성 → 검토 → 승인 → 전기(posting) → 마감 (불변)
- **원장(Ledger)**: 계정과목 체계 → 분개 집계 → 시산표 → 재무제표
- **회계 기간(Period)**: 개시 → 거래 기록 → 마감 조정 → 확정 마감 → 잠금
- **예산(Budget)**: 편성 → 승인 → 집행 → 실적 대비 → 조정

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "전표 수정" | 수정 분개, 역분개, 재분류, 오류 정정 | "각 수정 유형별 이전 분개와의 연결 관계가 보존되는가?" |
| "마감" 단일 처리 | 임시 마감(soft close), 확정 마감(hard close), 재개(reopen) | "확정 마감 후 수정이 필요한 경우(감사 조정 등) 절차가 정의되어 있는가?" |

### 필수 도메인 개념 체크리스트

- [ ] Chart of accounts (계정과목 체계)
- [ ] Double-entry bookkeeping (복식부기)
- [ ] Accrual vs cash basis (발생주의 vs 현금주의)
- [ ] Period close & lock (기간 마감 및 잠금)
- [ ] Adjusting entries (결산 조정 분개)
- [ ] Intercompany transactions (계열사 간 거래)
- [ ] Multi-currency translation (다중 통화 환산)
- [ ] Revenue recognition rules (수익 인식 규칙 — ASC 606 / IFRS 15)
- [ ] Audit trail immutability (감사 추적 불변성)
- [ ] Budget vs actual tracking (예산 대 실적 추적)
