# Group E: Content/Knowledge-Heavy Domains

> 교육, 미디어, 문서관리 등 콘텐츠의 생성·버전관리·배포·소비가 핵심인 도메인.

---

## E1. 교육/LMS/에듀테크 (Education / LMS / EdTech)

### 핵심 엔티티 및 라이프사이클

- **과정(Course)**: 설계 → 검토 → 개설 → 운영 → 폐강/아카이브
- **수강(Enrollment)**: 신청 → 승인/결제 → 수강 중 → 이수/미이수/중도 포기
- **학습자(Learner)**: 가입 → 활성 → 휴학/정학/퇴학 → 졸업/수료
- **평가(Assessment)**: 출제 → 응시 → 채점 → 이의신청 → 확정
- **인증서(Certificate)**: 요건 충족 → 발급 → 유효 → 만료/갱신/취소

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "수강 상태 변경" 단일 | 등록, 철회(환불), 휴학, 복학, 과목 변경, 학기 이월, 수료, 미이수 | "각 상태 변경별 학비 처리, 성적 기록, 수료 요건 영향이 다른데, 구분되는가?" |
| "성적 수정" 단일 API | 초기 채점, 재채점, 이의신청 결과, 관리자 오버라이드, 성적 정정 | "수정 사유별 이전 성적 보존, 수정 이력, 성적표 반영 시점이 다른데, 구분되는가?" |
| "과정 수정" 단일 | 커리큘럼 변경, 일정 변경, 강사 변경, 교재 변경, 평가 방식 변경 | "이미 수강 중인 학습자에게 소급 적용되는 항목과 아닌 항목이 구분되는가?" |

### 이력/계보 필수 요소

- 커리큘럼 버전: 학습자가 등록 시점에 어떤 커리큘럼 버전을 따르는지
- 성적 변경 이력: 모든 채점/수정은 채점자, 사유, 이전/이후 점수와 함께 불변 기록
- 수강 이력: 등록, 이수, 미이수, 철회 — 전체 학습 경로 추적
- 인증서 유효성: 발급 시점의 요건 충족 근거, 갱신 기록, 취소 사유

### 예측 가능한 향후 요구사항

1. 역량 기반 교육 (competency-based) — 시간이 아닌 역량 달성으로 이수
2. 마이크로 자격증 / 디지털 배지 (Open Badges)
3. 학점 이전 / 학점 은행제
4. 적응형 학습 (adaptive learning) — 학습자 수준별 콘텐츠 분기
5. 다캠퍼스 / 온라인-오프라인 하이브리드

### 필수 도메인 개념 체크리스트

- [ ] Course catalog & prerequisite chain (과정 목록 및 선수과목)
- [ ] Learning outcomes / competencies (학습 성과/역량)
- [ ] Rubric / grading criteria (채점 기준)
- [ ] Transcript (성적표)
- [ ] Degree audit / completion requirements (졸업/이수 심사)
- [ ] Academic calendar (학사 일정)
- [ ] Credit transfer (학점 이전)
- [ ] Portfolio / learning evidence (포트폴리오/학습 증거)
- [ ] Accreditation compliance (인증 평가 준수)
- [ ] Proctoring / academic integrity (감독/학술 무결성)
- [ ] Financial aid / scholarship lifecycle (장학금/학자금 라이프사이클)

---

## E2. 미디어/퍼블리싱/CMS (Media / Publishing / Content Management)

### 핵심 엔티티 및 라이프사이클

- **콘텐츠(Content)**: 초안 → 편집 → 검토 → 승인 → 게시 → 수정/아카이브/삭제
- **에디토리얼 캘린더**: 기획 → 배정 → 작성 → 리뷰 → 스케줄링 → 게시
- **미디어 자산(Media Asset)**: 업로드 → 메타데이터 태깅 → 승인 → 배포 → 만료/아카이브
- **구독/구독자(Subscription)**: 가입 → 활성 → 갱신/해지 → 아카이브 접근

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "콘텐츠 수정" 단일 | 오탈자 수정, 팩트 정정, 법적 수정(정정 보도), 업데이트(정보 갱신), 전면 재작성 | "수정 유형별 독자 고지 의무, 이전 버전 보존, SEO 영향 처리가 다른데, 구분되는가?" |
| "게시" 단일 처리 | 즉시 게시, 예약 게시, A/B 테스트 게시, 지역별 차등 게시, 임시 게시 | "각 게시 방식별 편집 권한, 승인 흐름, 롤백 정책이 다른데, 정의되어 있는가?" |
| "아카이브" 단일 | 만료 아카이브, 법적 삭제 요청, 자발적 비공개, 시즌 종료, 저작권 만료 | "각 아카이브 사유별 URL 처리(리다이렉트/404/유지), 검색 포함 여부가 다른데, 구분되는가?" |

### 이력/계보 필수 요소

- 콘텐츠 버전 이력: 전체 수정 이력, 수정 유형(editorial/factual/legal), diff 가능
- 게시/비공개 이력: 게시/철회 시점, 사유, 결정자
- 저작권/라이선스 이력: 사용 허가 기간, 갱신, 만료
- 편집 워크플로우 이력: 각 단계의 담당자, 코멘트, 승인/반려

### 예측 가능한 향후 요구사항

1. 다국어/다지역 콘텐츠 현지화
2. A/B 테스트 / 개인화 콘텐츠 제공
3. 콘텐츠 신디케이션 (다른 플랫폼 배포)
4. AI 생성 콘텐츠 관리 (출처 표기, 검수)
5. 저작권 자동 추적 / DRM

### 필수 도메인 개념 체크리스트

- [ ] Content versioning (콘텐츠 버전 관리)
- [ ] Editorial workflow (편집 워크플로우)
- [ ] Taxonomy / tagging (분류 체계/태깅)
- [ ] SEO metadata management (SEO 메타데이터)
- [ ] Content scheduling (게시 예약)
- [ ] Rights / license management (권리/라이선스 관리)
- [ ] Localization (현지화)
- [ ] Content archival & retention policy (아카이브 및 보존 정책)
- [ ] Content syndication (콘텐츠 배급)
- [ ] Paywall / access control (유료 접근 제한)
- [ ] URL redirect management (URL 리다이렉트 관리)

---

## E3. 문서관리/지식베이스 (Document Management / Knowledge Base)

### 핵심 엔티티 및 라이프사이클

- **문서(Document)**: 생성 → 편집 → 검토 → 승인 → 게시 → 개정 → 폐기
- **버전(Version)**: 작업 사본(draft) → 리뷰 사본 → 승인 버전 → 현행 버전
- **보존 정책(Retention Policy)**: 적용 → 보존 기간 → 만료 → 파기/영구 보존
- **접근 권한(Access Control)**: 생성자 → 편집자 → 검토자 → 열람자

### 개념 합쳐짐 경고 패턴

| 위험 패턴 | 합쳐지기 쉬운 개별 운영 | 검출 질문 |
|---|---|---|
| "문서 수정" 단일 | 내용 수정, 메타데이터 수정, 분류 변경, 보안 등급 변경, 승인 상태 변경 | "내용 수정은 새 버전을 만들고 메타데이터 수정은 안 만드는 등의 구분이 있는가?" |
| "삭제" 단일 | 소프트 삭제(비공개), 보존 기간 만료 파기, 법적 보존 명령(hold), 즉시 삭제 | "각 삭제 유형별 복구 가능 여부, 관련 문서 링크 처리가 다른데, 구분되는가?" |

### 필수 도메인 개념 체크리스트

- [ ] Document versioning with diff (차이 비교 가능한 문서 버전)
- [ ] Check-in / check-out (체크인/체크아웃 — 동시 편집 방지)
- [ ] Retention schedule (보존 일정)
- [ ] Legal hold / litigation hold (법적 보존 명령)
- [ ] Classification / security labeling (분류/보안 등급)
- [ ] Full-text search (전문 검색)
- [ ] Cross-reference / linked documents (문서 간 상호 참조)
- [ ] Template management (서식 관리)
- [ ] Approval workflow per document type (문서 유형별 승인 워크플로우)
- [ ] Audit trail (감사 추적)
