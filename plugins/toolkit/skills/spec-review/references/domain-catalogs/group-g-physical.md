# Group G: Physical/Device/Environment Domains

> IoT, 의료, 농업 등 물리적 세계와 직접 상호작용하는 도메인.

---

## G1. IoT/디바이스/플릿 관리 (IoT / Device Management / Fleet)

### 핵심 엔티티 및 라이프사이클

- **디바이스(Device)**: 등록(provisioning) → 인증(authentication) → 활성(active) → 유지보수(maintenance) → 비활성(inactive) → 폐기(decommission)
- **펌웨어(Firmware)**: 개발 → 테스트 → 스테이징 → 배포(rollout) → 롤백 / 완료
- **텔레메트리(Telemetry)**: 수집 → 수신 → 저장 → 분석 → 알림 / 아카이브
- **인증서(Certificate/Credential)**: 발급 → 활성 → 갱신 → 만료 → 폐기(revocation)
- **플릿 그룹(Fleet Group)**: 생성 → 디바이스 할당 → 정책 적용 → 모니터링 → 해산

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "디바이스 업데이트" 단일 API | 펌웨어 업데이트, 설정 변경, 보안 인증서 교체, 캘리브레이션, 위치 재할당, 소유권 이전 | "각 업데이트 유형별 롤백 가능 여부, 다운타임 요구, 인증서 재발급 필요성이 다른데, 구분되는가?" |
| "디바이스 비활성화" 단일 | 일시 정지(유지보수), 네트워크 격리(보안 위협), 사용자 요청 비활성, 인증서 만료 자동 비활성, 영구 폐기 | "각 비활성 유형별 데이터 수집 중단 시점, 저장 데이터 보존 정책, 재활성화 절차가 다른데, 구분되는가?" |
| "원격 명령" 단일 처리 | 재부팅, 공장 초기화, 진단 실행, 설정 동기화, 긴급 차단, 데이터 와이프 | "각 명령의 실행 우선순위, 오프라인 디바이스 대기열 처리, 실행 확인/실패 시 재시도 정책이 정의되어 있는가?" |

### 이력/계보 필수 요소

- 펌웨어 배포 이력: 디바이스별 펌웨어 버전 변경 시계열 (어떤 버전에서 어떤 버전으로, 롤백 여부)
- 인증서 라이프사이클 이력: 발급, 갱신, 폐기 시점 및 사유 (보안 감사 필수)
- 텔레메트리 수집 상태 이력: 수집 시작/중단/재개 시점, 데이터 누락 구간 기록
- 디바이스 소유권/할당 이력: 어느 플릿 그룹에 언제 할당되었고, 어떤 정책이 적용되었는지
- 원격 명령 실행 이력: 명령 발행자, 명령 유형, 전송 시점, 실행 결과, 실패 시 재시도 내역

### 예측 가능한 향후 요구사항

1. OTA(Over-The-Air) 대규모 배포 — 단계적 롤아웃, A/B 펌웨어 테스트
2. 디지털 트윈(Digital Twin) — 물리 디바이스의 가상 모델링 및 시뮬레이션
3. 엣지 컴퓨팅 — 디바이스 로컬 처리 규칙, 클라우드 동기화 충돌 해소
4. 멀티 프로토콜 지원 — MQTT, CoAP, HTTP, BLE, LoRa 등 혼합 환경
5. 규제 준수 자동화 — 디바이스 보안 인증(CE, FCC, UL) 갱신 추적

### 필수 도메인 개념 체크리스트

- [ ] Device provisioning & identity (디바이스 프로비저닝 및 식별)
- [ ] Firmware lifecycle management (펌웨어 라이프사이클 관리)
- [ ] Certificate / credential rotation (인증서/자격증명 순환)
- [ ] Telemetry ingestion & retention policy (텔레메트리 수집 및 보존 정책)
- [ ] Fleet grouping & policy inheritance (플릿 그룹화 및 정책 상속)
- [ ] Remote command execution & confirmation (원격 명령 실행 및 확인)
- [ ] Offline / intermittent connectivity handling (오프라인/간헐적 연결 처리)
- [ ] Device health scoring & anomaly detection (디바이스 건강 점수 및 이상 탐지)
- [ ] Decommission & secure data wipe (폐기 및 안전한 데이터 삭제)
- [ ] Edge-cloud synchronization (엣지-클라우드 동기화)
- [ ] Regulatory compliance tracking (규제 준수 추적)

---

## G2. 의료/진료/환자 관리 (Healthcare / Medical / Patient)

### 핵심 엔티티 및 라이프사이클

- **환자(Patient)**: 등록 → 내원(encounter) → 진료 → 치료/처방 → 퇴원/추적관찰 → 비활성
- **진료 기록(Clinical Record)**: 작성 → 서명(attestation) → 확정 → 수정(amendment) → 보관(archival)
- **처방(Order/Prescription)**: 작성 → 검증(약물 상호작용 등) → 승인 → 조제/실행 → 투약 확인 → 완료/취소
- **예약(Appointment)**: 요청 → 확인 → 리마인더 → 체크인 → 진료 → 노쇼/취소
- **보험 청구(Claim)**: 생성 → 코딩(ICD/CPT) → 제출 → 심사 → 승인/부분 승인/거부 → 이의신청 → 수금

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "진료 기록 수정" 단일 | 오류 정정(correction), 추가 기록(addendum), 철회(retraction), 지연 기록(late entry), 공동 서명(co-signature) | "각 수정 유형별 원본 보존 규칙, 서명 요구사항, 법적 효력이 다른데, 구분되는가? (의료법상 원본 삭제 불가)" |
| "처방 변경" 단일 | 용량 조정, 약물 교체, 처방 중단, 처방 갱신, 사전 승인(prior authorization) 요청 | "각 변경 유형별 의사 재서명 필요 여부, 보험 사전 승인 재요청 여부, 약국 알림 규칙이 다른데, 구분되는가?" |
| "환자 동의" 단일 | 일반 진료 동의, 수술/시술 동의, 연구 참여 동의, 정보 공유 동의, 사전 의료 지시서(advance directive) | "각 동의 유형별 법적 요구사항, 철회 절차, 미성년자/대리인 서명 규칙이 다른데, 구분되는가?" |

### 이력/계보 필수 요소

- 진료 기록 변경 이력: 모든 수정은 원본 보존 + 수정 사유 + 수정자 기록 (법적 의무)
- 처방/투약 이력: 처방 → 조제 → 투약 전체 체인 추적 (약물 이상 반응 역추적)
- 동의서 버전 이력: 동의 시점, 동의 범위, 철회 시점, 대리인 정보
- 보험 청구 이력: 코딩 변경, 제출/재제출, 심사 결과, 이의신청 내역
- 접근 로그: 누가 어떤 환자 기록에 언제 접근했는지 (HIPAA/개인정보보호법 필수)

### 예측 가능한 향후 요구사항

1. 원격 진료(Telemedicine) — 화상 진료 워크플로우, 원격 처방 규제
2. 상호운용성(Interoperability) — HL7 FHIR 기반 의료 데이터 교환
3. 임상 의사결정 지원(CDS) — 처방 시 약물 상호작용/알러지 자동 경고
4. 다기관 환자 공유 — 전원(transfer) 시 기록 전달, 동의 범위 관리
5. 연구/임상 시험 연동 — 환자 코호트 추출, 연구 프로토콜 준수 추적

### 필수 도메인 개념 체크리스트

- [ ] Patient identity & matching (환자 식별 및 매칭 — MPI)
- [ ] Clinical document immutability (진료 기록 불변성 — 수정 시 원본 보존)
- [ ] Order entry & CPOE (처방 입력 시스템)
- [ ] Medication reconciliation (투약 조정)
- [ ] Insurance coding (ICD, CPT, DRG) (보험 코딩)
- [ ] Consent management (동의 관리 — 일반/수술/연구/정보공유)
- [ ] Access control & audit trail (접근 제어 및 감사 추적 — HIPAA)
- [ ] Referral & transfer workflow (의뢰/전원 워크플로우)
- [ ] Allergy & adverse reaction tracking (알러지 및 이상 반응 추적)
- [ ] Care plan & treatment protocol (치료 계획 및 프로토콜)
- [ ] Regulatory compliance (HIPAA, 의료법, 개인정보보호법)

---

## G3. 농업/영농 관리 (Agriculture / Farming)

### 핵심 엔티티 및 라이프사이클

- **필지/농장(Field/Farm)**: 등록 → 토양 분석 → 작물 배정 → 경작 → 수확 → 휴경 → 다음 시즌
- **작물(Crop)**: 품종 선택 → 파종 → 생육 관리 → 병해충 대응 → 수확 → 출하
- **투입재(Input)**: 종자, 비료, 농약, 관수 — 조달 → 저장 → 투입 계획 → 시행 → 잔량 관리
- **수확물(Harvest)**: 수확 → 품질 검사 → 등급 분류 → 저장 → 출하/가공 → 판매
- **농기계(Equipment)**: 등록 → 배정 → 가동 → 정비(예방/교정) → 폐기

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "영농 활동 기록" 단일 | 경운, 파종, 시비, 방제, 관수, 수확, 전지, 접목 | "각 활동별 투입재 소모 추적, 기상 조건 연결, 규제 보고(농약 사용 일지) 요건이 다른데, 구분되는가?" |
| "농약 사용" 단일 처리 | 예방 살포, 치료 살포, 긴급 방제, 항공 방제, 생물학적 방제 | "각 방제 유형별 안전 사용 기준(PHI), 잔류 농약 검사 요건, 인접 필지 영향 범위가 다른데, 구분되는가?" |
| "수확물 관리" 단일 | 1차 수확, 2차 수확(후작), 선별 등급별 분리, 유기농/일반 분리, 계약 재배분/일반분 분리 | "각 구분별 이력 추적(GAP 인증), 저장 조건, 출하 경로가 다른데, 구분되는가?" |

### 이력/계보 필수 요소

- 필지별 경작 이력: 연도별 작물, 투입재 사용량, 수확량, 토양 상태 변화
- 농약/비료 사용 이력: 투입 일시, 품목, 용량, 희석 비율, 살포 면적, 살포자 (GAP/유기농 인증 필수)
- 수확물 이력추적: 필지 → 수확 → 선별 → 저장 → 출하 전체 체인 (식품 안전 역추적)
- 농기계 가동/정비 이력: 가동 시간, 연료 소모, 정비 내역, 부품 교체
- 기상/환경 데이터 연결: 각 영농 활동 시점의 기온, 강수, 습도, 토양 수분

### 예측 가능한 향후 요구사항

1. 정밀 농업(Precision Agriculture) — GPS 기반 가변율 시비/방제, 드론 모니터링
2. 스마트팜/시설 원예 — 센서 기반 환경 자동 제어(온도, 습도, CO₂, 관수)
3. 탄소 크레딧/ESG — 탄소 배출량 산정, 탄소 흡수량 인증, ESG 보고
4. 농산물 이력추적 블록체인 — 생산~소비 전 과정 추적 (소비자 신뢰)
5. 농업 보험 연동 — 기상 데이터 기반 자동 보상 (parametric insurance)

### 필수 도메인 개념 체크리스트

- [ ] Field/parcel management (필지 관리 — 면적, 토양 유형, 좌표)
- [ ] Crop rotation planning (윤작 계획)
- [ ] Input application tracking (투입재 사용 추적 — 농약/비료/종자)
- [ ] Pre-harvest interval (PHI) compliance (수확 전 안전 사용 기간 준수)
- [ ] Harvest lot traceability (수확 로트 이력추적)
- [ ] GAP / organic certification (GAP/유기농 인증 관리)
- [ ] Equipment fleet management (농기계 관리)
- [ ] Weather integration (기상 데이터 연동)
- [ ] Yield forecasting (수확량 예측)
- [ ] Market price & contract farming (시세/계약 재배 관리)
- [ ] Regulatory reporting (규제 보고 — 농약 사용 일지, 친환경 인증)
