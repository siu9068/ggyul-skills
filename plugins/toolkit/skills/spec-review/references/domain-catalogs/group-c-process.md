# Group C: Process/Workflow-Heavy Domains

> 인사, 프로젝트, 법률, 정부, 워크플로우 등 다단계 프로세스와 승인 흐름이 핵심인 도메인.

---

## C1. HR/인사/급여 관리 (HR / Workforce / Payroll)

### 핵심 엔티티 및 라이프사이클

- **직원(Employee)**: 채용 → 온보딩 → 수습 → 정규직 → 부서이동/승진/휴직 → 퇴직
- **채용(Recruitment)**: 채용 요청 → 공고 → 지원 → 서류심사 → 면접 → 합격/불합격 → 입사
- **근태(Attendance)**: 출근 → 근무 → 퇴근 → 정산 (초과근무, 야간, 휴일)
- **휴가(Leave)**: 신청 → 승인/반려 → 사용 → 취소/변경 → 연차 정산
- **급여(Payroll)**: 근태 집계 → 수당/공제 계산 → 확정 → 지급 → 원천징수 신고

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "인사 변경" 단일 API | 채용, 부서이동, 직무변경, 승진, 강등, 겸직, 파견, 휴직, 복직, 퇴직 | "각 변경 유형별 급여 재산정, 권한 변경, 보고라인 변경이 별도 정의되어 있는가?" |
| "휴가" 단일 엔티티 | 연차, 병가, 경조사, 출산/육아, 무급, 공가, 대체 휴무, 반차, 시간제 | "휴가 유형별 발생 규칙, 차감 단위, 소멸 정책, 급여 영향이 모두 다른데, 구분되는가?" |
| "급여 조정" 단일 처리 | 호봉 인상, 성과 인센티브, 직급 변경, 수당 변경, 소급 적용 | "소급 적용 시 이전 급여 차액 재계산 및 원천징수 재정산 규칙이 정의되어 있는가?" |

### 이력/계보 필수 요소

- 인사 발령 이력: 발령일, 유형, 이전/이후 조직/직급/직무, 발령자, 사유
- 급여 산정 이력: 월별 급여 계산 상세 (기본급, 수당, 공제 각 항목의 산정 근거)
- 근태 수정 이력: 원래 기록, 수정 내용, 수정자, 사유 (관리자 수정 추적)
- 휴가 잔여일수 변동 이력: 발생, 사용, 소멸, 조정 — 각각의 사유와 시점

### 예측 가능한 향후 요구사항

1. 다법인/다국가 급여 통합 (세법, 사회보험 차이)
2. 유연근무제 / 재택근무 / 하이브리드 근태 관리
3. 계약직/프리랜서 혼합 관리
4. 성과 평가 ↔ 보상 자동 연동
5. 승계 계획 / 역량 관리 / 교육 이력 통합

### 필수 도메인 개념 체크리스트

- [ ] Job requisition & offer management (채용 요청 및 오퍼 관리)
- [ ] Onboarding/offboarding checklist (입사/퇴사 체크리스트)
- [ ] Position vs person distinction (직위 vs 인물 구분)
- [ ] Leave accrual & carryover rules (휴가 발생 및 이월 규칙)
- [ ] Overtime calculation rules (초과근무 산정 규칙)
- [ ] Payroll period lock (급여 기간 마감)
- [ ] Benefits administration (복리후생 관리)
- [ ] Disciplinary process (징계 절차)
- [ ] Succession planning (승계 계획)
- [ ] Competency framework (역량 체계)
- [ ] Organization chart versioning (조직도 버전 관리)

---

## C2. 프로젝트/태스크/애자일 관리 (Project / Task / Agile Management)

### 핵심 엔티티 및 라이프사이클

- **프로젝트(Project)**: 제안 → 승인 → 계획 → 실행 → 모니터링 → 완료/중단
- **태스크(Task)**: 생성 → 배정 → 진행 중 → 리뷰 → 완료/보류/취소
- **스프린트(Sprint)**: 계획 → 진행 → 리뷰 → 회고 → 완료
- **변경요청(Change Request)**: 제출 → 영향 분석 → 승인/거절 → 적용

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "태스크 수정" 단일 API | 내용 수정, 담당자 변경, 우선순위 변경, 스프린트 이동, 분할, 병합, 차단/해제 | "담당자 변경 시 워크로드 재분배, 스프린트 이동 시 속도 재계산이 별도인데, 구분되는가?" |
| "프로젝트 종료" 단일 | 정상 완료, 조기 종료, 중단(일시), 폐기(영구), 아카이브 | "각 종료 유형별 리소스 해제, 산출물 보존, 레슨런 기록 규칙이 다른데, 구분되는가?" |

### 이력/계보 필수 요소

- 태스크 상태 변경 이력: 누가, 언제, 어떤 사유로 상태를 변경했는지
- 담당자 변경 이력: 인수인계 사유, 이전 담당자의 작업 시간 기록 보존
- 스코프 변경 이력: 변경요청 ID, 영향 분석 결과, 승인자, 일정/예산 조정 내역
- 예산/일정 변경 이력: 원래 계획 대비 실적 추적 (Earned Value)

### 필수 도메인 개념 체크리스트

- [ ] Work breakdown structure (WBS) (작업 분류 체계)
- [ ] Dependency graph / critical path (의존성/주경로)
- [ ] Resource allocation & leveling (자원 배분 및 평준화)
- [ ] Milestone tracking (마일스톤 추적)
- [ ] Risk register (리스크 관리대장)
- [ ] Change request process (변경요청 프로세스)
- [ ] Earned value management (획득가치 관리)
- [ ] Sprint velocity tracking (스프린트 속도 추적)
- [ ] Backlog prioritization framework (백로그 우선순위 체계)
- [ ] Time tracking & effort estimation (시간 추적 및 공수 산정)

---

## C3. 법률/사건 관리 (Legal / Case Management)

### 핵심 엔티티 및 라이프사이클

- **사건(Case/Matter)**: 접수 → 이해충돌 검토 → 수임 → 진행 → 결과(판결/합의/취하) → 종결
- **소송(Litigation)**: 소장 제출 → 답변서 → 증거개시(Discovery) → 공판 → 판결 → 항소
- **문서(Legal Document)**: 작성 → 검토 → 서명 → 제출 → 보존/파기
- **시간기록(Time Entry)**: 기록 → 검토 → 청구서 포함 → 수납

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "사건 업데이트" 단일 | 상태 변경, 담당 변경, 관련 당사자 추가, 비용 기록, 일정 변경 | "각 변경 유형별 법적 의무(상대방 통지, 법원 신고 등)가 다른데, 구분되는가?" |
| "문서 수정" 단일 | 초안 수정, 협상 후 조정, 법원 요청 보정, 최종 확정 | "각 수정 사유별 이전 버전 보존과 변경 추적이 법적으로 필요한데, 보장되는가?" |

### 이력/계보 필수 요소

- 사건 진행 이력: 모든 법적 조치(filing, motion, discovery)의 시계열 기록
- 문서 버전 이력: 법적 특권(privilege) 표시 포함, 완전한 수정 추적
- 시간기록 이력: 수정 불가 원칙, 수정 시 사유 필수 (청구 분쟁 대비)
- 이해충돌 검토 기록: 검토 시점, 결과, 관련자

### 필수 도메인 개념 체크리스트

- [ ] Matter management (사건/수임 관리)
- [ ] Conflict of interest check (이해충돌 검토)
- [ ] Statute of limitations tracking (소멸시효 추적)
- [ ] Document hold / litigation hold (문서 보존 명령)
- [ ] Privilege log (법적 특권 기록)
- [ ] Court calendar integration (법원 일정 연동)
- [ ] Opposing party management (상대방 관리)
- [ ] Time & billing (시간 기록 및 청구)
- [ ] Trust/escrow account management (예치금 계좌 관리)
- [ ] Regulatory filing deadlines (규제 신고 기한)

---

## C4. 정부/공공/규제 (Government / Public Sector / Regulatory)

### 핵심 엔티티 및 라이프사이클

- **민원/신청(Application)**: 접수 → 검토 → 보완요청 → 심사 → 결정(승인/거절) → 이의신청
- **허가/인허가(Permit/License)**: 신청 → 심사 → 발급 → 유효 → 갱신/변경/취소/정지
- **정책/규정(Policy/Regulation)**: 입안 → 의견수렴 → 심의 → 공포 → 시행 → 개정/폐지
- **급여/보조금(Benefit/Grant)**: 신청 → 자격심사 → 결정 → 지급 → 정산/환수

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "신청 처리" 단일 | 신규 신청, 갱신 신청, 변경 신청, 정정 신청, 이의 신청, 재심사 요청 | "신청 유형별 심사 기준, 처리 기한(법정), 담당 부서가 다른데, 구분되는가?" |
| "결정" 단일 상태 | 승인, 조건부 승인, 반려, 보류, 직권 취소, 기간 만료 | "각 결정 유형별 이의신청 가능 여부, 기한, 근거 법령이 다른데, 명확한가?" |

### 이력/계보 필수 요소

- 심사/결정 이력: 결정 사유, 근거 법령/조항, 결정자, 결정일 — 불변 기록
- 정책 버전 이력: 특정 시점에 어떤 버전의 정책이 적용되었는지 (결정 소급 방지)
- 민원 상호작용 로그: 민원인과의 모든 소통 기록 (정보공개, 감사 대비)
- 자격 심사 근거: 자격 판정에 사용된 데이터와 규칙 버전

### 필수 도메인 개념 체크리스트

- [ ] Citizen identity management (주민 신원 관리)
- [ ] Benefit eligibility engine (자격 심사 엔진)
- [ ] Case worker assignment (담당자 배정)
- [ ] Inter-agency data sharing (기관 간 데이터 공유)
- [ ] FOIA / transparency compliance (정보공개 준수)
- [ ] Regulatory comment period (규제 의견수렴 기간)
- [ ] Grant management lifecycle (보조금 관리 라이프사이클)
- [ ] Audit trail for decisions (의사결정 감사 추적)
- [ ] Appeal/grievance process (이의신청/불복 절차)
- [ ] Policy version at decision time (결정 시점 정책 버전)
- [ ] Statutory deadline tracking (법정 기한 추적)

---

## C5. 워크플로우/BPM/승인 엔진 (Workflow / BPM / Approval Engine)

### 핵심 엔티티 및 라이프사이클

- **프로세스 정의(Process Definition)**: 설계 → 배포 → 활성 → 비활성/폐기
- **프로세스 인스턴스(Process Instance)**: 시작 → 진행(단계별) → 완료/중단/오류
- **태스크(Human Task)**: 생성 → 할당 → 수행 → 완료/위임/반려
- **승인(Approval)**: 요청 → 검토 → 승인/반려/조건부승인 → 에스컬레이션

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "승인" 단일 처리 | 단일 승인, 순차 승인, 병렬 합의, 전결, 위임, 에스컬레이션, 재기, 반려 후 재제출 | "승인 유형별 권한 검증, 기한, 자동 에스컬레이션 규칙이 별도 정의되어 있는가?" |
| "프로세스 종료" 단일 | 정상 완료, 관리자 강제 종료, 타임아웃 종료, 오류 종료, 보상(rollback) 종료 | "각 종료 유형별 이미 완료된 단계의 보상/롤백 규칙이 다른데, 구분되는가?" |

### 필수 도메인 개념 체크리스트

- [ ] Process versioning (프로세스 버전 관리)
- [ ] In-flight instance migration (진행 중 인스턴스 마이그레이션)
- [ ] Delegation & escalation rules (위임 및 에스컬레이션 규칙)
- [ ] Conditional branching / gateway (조건 분기)
- [ ] Parallel execution & synchronization (병렬 실행 및 동기화)
- [ ] Timer / deadline events (타이머/기한 이벤트)
- [ ] Compensation / rollback handling (보상/롤백 처리)
- [ ] Audit trail per step (단계별 감사 추적)
- [ ] SLA monitoring per process (프로세스별 SLA 모니터링)
- [ ] Dynamic routing / ad-hoc tasks (동적 라우팅/임시 태스크)
