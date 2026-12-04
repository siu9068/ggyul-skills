# Triple Cross-Verification Protocol

스킬의 핵심 안전장치. SKILL.md 요약본으로는 부족할 때 이 파일을 읽는다.

## 왜 3차 검증인가

강한 초반 발견(early strong finding)은 후반 섹션 누락의 1순위 원인이다. 리뷰어는 "이미 많이 찾았으니 됐다"고 착각한다. 3차 검증은 그 착각을 구조적으로 차단한다.

- **Pass 1**은 "내가 모든 섹션을 봤다"는 증거를 남긴다
- **Pass 2**는 "내가 모든 엔티티의 모든 차원을 봤다"는 증거를 남긴다
- **Pass 3**은 "내가 모든 축으로 생각했다"는 증거를 남긴다

세 증거가 모두 있을 때만 리포트는 완료 상태다.

## Pass 1 — Section Inventory (구조적 스윕)

### 실행 절차

1. 문서를 **끝까지 먼저 읽는다**. 첫 강한 섹션에서 멈추지 않는다.
2. 제목 레벨을 훑어 **major heading + 의미 있는 다음 레이어**까지 표로 만든다.
3. 긴 문서라면 인벤토리를 **연속된 배치**로 쪼개고, 배치별 running ledger를 유지한다.
4. 각 행을 최소 한 번은 방문한다. 방문 후에도 "검토 안 함" 상태가 남아 있으면 실패.

### 후기 섹션 트랩

다음 섹션은 "부록처럼 보여서" 누락되기 쉽다. **first-class** 로 취급한다.

- 관리자 / 백오피스 / 운영 페이지
- 공지사항 / 콘텐츠 관리 / 안내 문구 관리
- 초대 / 초대 재발송 / 초대 취소
- MFA / 로그인 정책 / 세션 관리
- 감사 로그 / 감사 정책 / 보존 기간
- "미해결 이슈" / "추후 논의" / 부록

이런 섹션이 "단순해 보인다"는 이유는 누락의 정당한 근거가 아니다. 각 섹션을 7개 축에 모두 비춰본다.

## Pass 2 — Symmetry Matrix (비대칭 스윕)

### 왜 이 매트릭스인가

기획서는 "말한 것"의 모순은 비교적 잘 찾지만, **"말하지 않은 것"** 은 거의 못 잡는다. 매트릭스는 바로 이 공백을 드러낸다.

### 실행 절차

1. 문서에 나오는/암시되는 모든 엔티티를 나열한다.
2. 각 엔티티 × 액션 카테고리 (Create / Read / Update / Delete / State Transition / Notification / Retention) 셀을 채운다.
3. 각 셀에 ✓ (다뤄짐) / △ (언급은 있으나 모호) / ? (완전 누락) 표시.
4. **비대칭**한 셀을 찾는다: 같은 엔티티의 다른 차원은 디테일하게 다뤄졌는데 한 차원만 공백인 경우.

### 어떤 공백이 Finding이 되는가

**대칭적 침묵**(엔티티 자체가 거의 언급 안 됨)은 완전성 문제로 간단히 기록한다.
**비대칭적 침묵**은 반드시 Finding 후보다:

- 권한 매트릭스에 CUD는 있는데 Read scope가 없음 → list API 인가 로직 설계 불가
- 가입/업그레이드 흐름은 상세한데 취소/재활성화 시 데이터 복원 규칙이 없음
- 주문 생성/결제/배송은 정교한데 환불/반품의 원장 역산 규칙이 없음
- 콘텐츠 게시/숨김은 있는데 삭제/아카이브/감사 추적이 없음
- 생성 시 알림은 있는데 상태 변경 시 알림은 없음 (혹은 그 역)

### 주의

- 매트릭스 자체는 리포트에 노출하지 않는다. **입력 도구**일 뿐.
- 모든 공백을 Finding으로 만들지 않는다. **비대칭인 것만** 올린다.
- 의도적 생략(V2, out of scope)은 Finding 아님. 단, 문서에 명시되어 있어야 한다.

## Pass 3 — Coverage Sweep (최종 게이트)

### 실행 절차

Finding 초안이 완성되면 리포트를 제출하기 **전에** 네 가지 체크를 수행한다.

#### 체크 1: 섹션 커버리지

Pass 1 인벤토리를 한 행씩 걸으면서:

- "검토됨" 상태인가?
- Finding이 없는 행에는 **한 줄 사유**가 있는가? (예: "순수 UI 문구, 백엔드 영향 없음")
- 공란이 있으면 실패 → Pass 1로 복귀

#### 체크 2: 축 커버리지

7개 축이 모두 **적극적으로** 검토되었는지 확인:

| 축 | 검토 완료 판정 기준 |
|----|-------------------|
| A1 완전성 | 예외/경계값/동시성/멱등성 중 최소 2개 범주를 실제로 훑었음 |
| A2 논리 무결성 | 상태 전이 또는 규칙 충돌을 실제로 검토했음 |
| A3 확장성 | 데이터 모델 유연성 또는 V2 여지를 실제로 검토했음 |
| A4 엣지케이스 | 연쇄 영향 / 타이밍 / 외부 장애 중 최소 1개 검토 |
| A5 입출력 | 필드 레벨 또는 응답 구조를 실제로 검토했음 (해당 문서 기준) |
| A6 맥락 | "왜"와 트레이드오프를 실제로 찾아봤음 |
| A7 더 나은 방향 | 최소 1개 제안이 나왔음 (긍정 제안 포함) |

축이 무소견이면 사유를 기록한다 ("A5: 해당 문서에 API 표면 없음"). 사유 없는 공란은 실패.

#### 체크 3: 후기 섹션 명시적 확인

리포트에 admin/audit/backoffice/invitation/unresolved 섹션이 **이름으로** 언급되었는가? Finding에 걸렸거나, 인벤토리에서 명시적으로 "검토 후 무소견" 처리되었는가? 둘 다 아니면 실패.

#### 체크 4: 엔티티 완성도

Pass 2 매트릭스의 모든 엔티티가 최소 한 번 이상 어떤 축에 의해 검토되었는가? 완전히 방치된 엔티티가 있으면 실패.

### 실패 시 행동

어떤 체크라도 실패하면 **리포트를 제출하지 않는다**. 해당 Pass로 복귀해서 보강한 뒤 Pass 3 전체를 다시 돈다. 강한 Finding을 이미 많이 찾았다는 건 조기 종료의 근거가 아니다.

## Depth Gate (multi-pass analysis)

구조적 안전망인 3차 검증을 통과했더라도, 분석 깊이가 얕으면 리포트는 완료가 아니다. 아래 11개 패스를 순서대로 수행해 분석적 엄밀성을 확인한다.

1. **Signal pass** — inspect the auto-generated `분석 깊이 체크` signals and confirm each analysis pass was actually reviewed.
2. **Symmetry pass** — construct the Entity × Action matrix (see SKILL.md §1D). For every asymmetric gap (entity has detailed rules for some action categories but silence on others), register the gap as a finding candidate and route it to the appropriate 2A-2H lens. Permission/read-scope gaps are only one pattern; also check uneven lifecycle, billing/refund, notification, retention/purge, quota/resource, publication, scheduling, and audit coverage for the same entity. **Include the completed matrix in the report** under `### 엔티티 × 동작 대칭 매트릭스`.
3. **Inventory pass** — fill A-F rule buckets with concrete rule summaries or explicit `0건` judgment.
4. **Interaction pass** — review all Type 1-7 interactions and record why each is `문제 발견` or `해당 없음`.
5. **Cascade pass** — for every parent-child entity hierarchy identified, verify that cascade rules (forward deactivation and reverse restoration) are explicitly defined at every level, not just the immediate parent-child pair. Check deactivation→reactivation data/permission handling for togglable features.
6. **Concurrency pass** — for every creation or mutation operation involving multiple entities, test the six concrete scenario patterns (concurrent creation, network timeout retry, concurrent state mutation, mid-operation state change, survivor constraint race, double-processing) from the backend-risk-checklists and record applicable findings.
7. **Structure pass** — complete at least one of the `구조 설계 분석` subsections with concrete reasoning, or explicitly document why all subsections are not applicable.
8. **Risk pass** — complete at least one row in `백엔드 위험 분석` for each relevant risk family, or state `해당 없음` with a reason.
9. **Question pass** — populate `이해관계자분들께 확인이 필요한 사항` with real business questions whenever the document leaves product decisions open.
10. **Direction pass** — after completing all findings, evaluate whether 3+ findings share a common root cause that a macro-level architectural change would eliminate. If so, write 1-3 proposals in `## 더 나은 방향 제안`. If not, explicitly state that no macro-level proposals are needed.
11. **Gate pass** — fill the `### 완료 게이트 체크리스트` and confirm all items are ✅ before declaring the report complete.

긴 문서라면 이 패스들을 섹션 배치별로 먼저 수행한 뒤, 배치 결과를 최종 리포트로 합친다. 초반에 충분한 Finding을 얻었다는 이유로 후반 배치를 건너뛰지 않는다.

리포트 구조만 맞고 이 패스들이 실제 내용으로 채워지지 않았다면, 분석은 여전히 미완료다.

## Combined Completion Gate

아래 체크리스트가 모두 충족되어야 리뷰를 완료할 수 있다.

- [ ] 템플릿 heading 이름과 섹션 순서를 정확히 유지했다
- [ ] Pass 1 인벤토리 모든 행에 검토 상태 또는 무소견 사유를 기재했다
- [ ] Pass 2 매트릭스의 모든 비대칭 셀을 finding 후보로 검토했고, `### 엔티티 × 동작 대칭 매트릭스`를 실제 값으로 채웠다
- [ ] Pass 3에서 7개 축(A1-A7) 모두를 기재했고, 무소견 축에는 명시적 사유를 남겼다
- [ ] 후기 섹션(admin/account/invitation/notice/audit/backoffice/unresolved)을 이름으로 명시해 검토하거나 무소견 처리했다
- [ ] `원문 근거`는 모두 축자 인용으로 채웠고, 가능하면 후기 섹션의 구체 인용도 최소 1건 포함했다
- [ ] A-F 규칙 인벤토리, Type 1-7 상호작용, relevant risk family 검토 결과를 실제 내용 또는 `0건`/`해당 없음`으로 모두 채웠다
- [ ] 문서 전체를 끝까지 검토했고, 긴 문서라면 섹션별 ledger / `### 섹션별 검토 메모` / `### 분석 깊이 체크`를 실제 결과와 finding reference로 채웠다
- [ ] 빈 섹션을 묵살하지 않고 `0건`, `해당 없음` 등으로 명시했다
- [ ] `## 더 나은 방향 제안`에 거시적 제안을 최소 1개 작성했거나, 불필요한 이유를 명시했다
- [ ] `이해관계자분들께 확인이 필요한 사항`과 `### 완료 게이트 체크리스트`를 실제 상태(✅/❌)로 채웠다
- [ ] validator를 실행해 구조/체크리스트 검증을 통과했다

`scripts/validate_report.py` 와 report structure validator는 이 체크리스트와 구조를 자동 검증하는 보조 장치다.
