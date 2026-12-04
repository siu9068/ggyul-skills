# Group D: Resource/Capacity-Heavy Domains

> 물류, 제조, 예약, 재고 등 유한 자원의 할당/이동/변환이 핵심인 도메인.

---

## D1. 물류/공급망/배송 (Logistics / Supply Chain / Shipping)

### 핵심 엔티티 및 라이프사이클

- **배송(Shipment)**: 생성 → 집하 → 운송 중 → 중간 거점 → 배달 → 완료/반송
- **운송장(Waybill/BOL)**: 생성 → 발행 → 운송 중 갱신 → 인수 → 보관
- **경로(Route)**: 계획 → 배정 → 진행 → 완료/변경/취소
- **재고(Inventory)**: 입고 → 보관 → 출고 → 반품입고 → 폐기

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "배송 수정" 단일 API | 배송지 변경, 분할(split), 합배송(consolidation), 경로 변경, 반송 | "각 변경 유형별 비용 재계산, 통관 서류 재발행, 운송사 변경 규칙이 별도인가?" |
| "재고 이동" 단일 | 입고, 출고, 이동(창고 간), 반품 입고, 재고 조정, 폐기, 품질 보류 | "각 이동 유형별 원가 계산 방식, 승인 필요 여부, 추적 단위가 다른데, 구분되는가?" |

### 이력/계보 필수 요소

- 배송 추적 이력: 각 이동 지점의 타임스탬프, GPS, 상태, 처리자
- 재고 이동 원장: 모든 수량 변동은 사유(입고/출고/조정/폐기)와 함께 불변 기록
- 운송장 버전: 분할/합배송 시 원본 운송장과의 연결 관계
- 통관 서류 이력: 제출, 보정, 승인, 반려 — 각 시점의 서류 버전

### 예측 가능한 향후 요구사항

1. 멀티모달 운송 (해운+육운+항공 결합)
2. 크로스도킹 / 풀필먼트 센터 연동
3. 역물류(reverse logistics) 체계화
4. 실시간 추적 / 예상 도착 시간 최적화
5. 운임 감사(freight audit) 자동화

### 필수 도메인 개념 체크리스트

- [ ] Bill of lading / waybill (선하증권/운송장)
- [ ] Customs documentation (통관 서류)
- [ ] Carrier management (운송사 관리)
- [ ] Route optimization (경로 최적화)
- [ ] Warehouse slot allocation (창고 적치 관리)
- [ ] Cross-docking (크로스도킹)
- [ ] Reverse logistics (역물류)
- [ ] Freight audit (운임 감사)
- [ ] Shipment consolidation / split (합배송/분할)
- [ ] Proof of delivery (배달 증명)
- [ ] Lot / batch traceability (로트/배치 추적)

---

## D2. 제조/생산/품질 관리 (Manufacturing / Production / Quality Control)

### 핵심 엔티티 및 라이프사이클

- **생산 주문(Production Order)**: 계획 → 자재 확보 → 착수 → 진행 → 검사 → 완료/폐기
- **BOM(Bill of Materials)**: 설계 → 검토 → 승인 → 활성 → 개정 → 폐기
- **품질 검사(Inspection)**: 샘플링 → 검사 → 합격/불합격/조건부 합격
- **설비(Equipment)**: 설치 → 운영 → 예방정비 → 고장수리 → 폐기

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "BOM 변경" 단일 | 설계 변경(ECO), 대체 자재, 수량 조정, 공정 순서 변경, 버전 업그레이드 | "설계 변경과 단순 수량 조정의 승인 수준이 다른데, 구분되는가?" |
| "품질 판정" 단일 | 합격, 조건부 합격(허용 편차 내), 재검사, 불합격(수리 가능), 불합격(폐기), 고객 반품 | "각 판정별 후속 조치(재작업, 폐기, 원인 분석)가 별도 정의되어 있는가?" |

### 이력/계보 필수 요소

- BOM 버전 이력: 생산 시점에 어떤 BOM 버전을 사용했는지 역추적 가능
- 로트/배치 추적: 원자재 로트 → 생산 배치 → 완성품 → 출하처 (전방위 추적)
- 검사 결과 이력: 검사 항목별 측정값, 판정, 검사자, 장비 교정 상태
- 설비 정비 이력: 정비 유형(예방/교정/긴급), 부품 교체, 가동 중단 시간

### 예측 가능한 향후 요구사항

1. 다공장(multi-site) 생산 계획 최적화
2. 외주 생산(outsourcing) 관리
3. JIT/칸반(Kanban) 시스템 연동
4. 예지 정비(predictive maintenance) — IoT 센서 연동
5. 제품 리콜 추적 시스템

### 필수 도메인 개념 체크리스트

- [ ] Bill of materials (BOM) versioning (자재명세서 버전 관리)
- [ ] Engineering change order (ECO) (설계 변경 오더)
- [ ] Work center / routing (작업장/공정 경로)
- [ ] Material requirement planning (MRP) (자재 소요 계획)
- [ ] Lot / batch traceability (로트/배치 추적)
- [ ] Non-conformance report (NCR) (부적합 보고서)
- [ ] Preventive maintenance schedule (예방 정비 일정)
- [ ] Quality inspection criteria (품질 검사 기준)
- [ ] Scrap / rework tracking (폐기/재작업 추적)
- [ ] Capacity planning (생산 능력 계획)

---

## D3. 예약/부킹/스케줄링 (Booking / Reservation / Scheduling)

### 핵심 엔티티 및 라이프사이클

- **예약(Reservation)**: 조회 → 예약 → 확정 → 체크인 → 이용 → 체크아웃/완료/노쇼
- **자원(Resource)**: 등록 → 가용 → 점유 → 정비/비가용 → 가용 복귀
- **가격(Pricing)**: 기본가 → 시즌/요일 가격 → 동적 가격 → 프로모션 가격
- **대기(Waitlist)**: 등록 → 알림 → 확정 전환/포기/만료

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "예약 변경" 단일 API | 일정 변경, 자원 변경, 인원 변경, 부분 취소, 업그레이드, 대기 전환 | "각 변경 유형별 가용성 재검증, 가격 재계산, 취소 수수료 적용이 다른데, 구분되는가?" |
| "취소" 단일 처리 | 고객 자발적 취소, 노쇼 취소, 관리자 취소, 천재지변 취소, 중복 취소 | "취소 사유별 환불 정책(전액/부분/불가)이 다른데, 정의되어 있는가?" |

### 이력/계보 필수 요소

- 예약 변경 이력: 원래 예약 → 변경1 → 변경2 (각 시점의 예약 조건 스냅샷)
- 가격 변동 이력: 예약 시점 가격, 변경 시점 가격, 적용된 프로모션
- 가용성 변동 로그: 누가/무엇이 자원 가용성을 변경했는지 추적
- 대기자 전환 이력: 대기 등록, 알림 발송, 확정/포기 시점

### 예측 가능한 향후 요구사항

1. 동적 가격/수익 관리(yield management)
2. 복합 자원 패키지 예약 (호텔+항공+렌터카)
3. 반복 예약 / 정기 예약
4. 초과 예약(overbooking) 관리
5. 외부 예약 채널 연동 (OTA, API)

### 필수 도메인 개념 체크리스트

- [ ] Availability calendar (가용성 캘린더)
- [ ] Overbooking policy (초과 예약 정책)
- [ ] Waitlist management (대기자 관리)
- [ ] Dynamic pricing / yield management (동적 가격/수익 관리)
- [ ] No-show policy (노쇼 정책)
- [ ] Group booking (단체 예약)
- [ ] Recurring reservation (반복 예약)
- [ ] Resource dependency chain (자원 의존 체인)
- [ ] Cancellation policy tiers (취소 정책 단계)
- [ ] Buffer time / turnaround time (전환 시간)
- [ ] Timezone handling (시간대 처리)

---

## D4. 재고/자산/창고 관리 (Inventory / Asset / Warehouse Management)

### 핵심 엔티티 및 라이프사이클

- **재고 항목(Stock Item)**: 입고 → 보관(위치 지정) → 피킹 → 출고 → 소진/폐기
- **자산(Asset)**: 취득 → 배치 → 운용 → 감가상각 → 이동/처분/폐기
- **발주(Purchase Order)**: 요청 → 승인 → 발주 → 입고 → 검수 → 지급
- **창고 위치(Location)**: 구역 → 열 → 층 → 빈(bin)

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "재고 조정" 단일 | 실사 차이, 파손, 도난, 만료, 샘플 출고, 내부 사용, 기부 | "각 조정 사유별 회계 처리(비용/손실/기부)가 다른데, 구분 가능한가?" |
| "자산 변경" 단일 | 위치 이동, 부서 배정, 업그레이드, 수리, 감가상각 방법 변경, 재평가 | "각 변경 유형별 회계 영향(자본적 지출 vs 수익적 지출)이 다른데, 명확한가?" |

### 이력/계보 필수 요소

- 재고 수량 변동 원장: 모든 입출고/조정은 사유, 수량, 원가, 담당자와 함께 불변 기록
- 자산 이동/변경 이력: 위치, 사용 부서, 상태, 감가상각 정보 변동 추적
- 발주-입고 매칭: 발주 수량 vs 입고 수량 vs 검수 합격 수량 추적
- 로트/시리얼 추적: 원재료 → 중간재 → 완제품 → 출하처까지의 전체 추적

### 필수 도메인 개념 체크리스트

- [ ] FIFO/LIFO/weighted average costing (재고 원가 평가)
- [ ] Safety stock / reorder point (안전재고/재주문점)
- [ ] Cycle counting (순환 실사)
- [ ] Lot / serial number tracking (로트/시리얼 추적)
- [ ] Multi-warehouse allocation (다창고 배분)
- [ ] Asset depreciation methods (자산 감가상각)
- [ ] Inventory reservation vs allocation (재고 예약 vs 배분)
- [ ] Damaged / quarantine stock (불량/격리 재고)
- [ ] Consignment stock (위탁 재고)
- [ ] ABC classification (ABC 분류)
