---
name: spec-review
description: >-
  기획 문서 리뷰: PRD, 요구사항 정의서, API 스펙, 기능 스펙, 정책/워크플로 초안을 시니어 백엔드 엔지니어 관점으로, 7축 구조 리뷰 + 백엔드 리스크 심층 분석으로
  검토한다 — detecting logical contradictions via cross-rule interaction analysis, ambiguities that change
  system behavior, lifecycle/state-transition flaws, data-model scalability issues, domain-specific
  structural risks, and future change blast radius, with a coverage sweep so no part of the spec is
  silently dropped. Use whenever the user wants a planning/specification document reviewed, validated,
  sanity-checked, or casually "looked over" — including phrasings like "한번 봐줘", "문서 리뷰해줘", "이거 괜찮아?",
  "기획 리뷰해줘", "기획서 분석", "스펙 리뷰", "기획 검토", "요구사항 분석", "문서 검토", "look over this spec", "review this",
  "spec review", "planning review", or any request to check a planning document for risks,
  inconsistencies, or missing edge cases. It is not copy editing: it surfaces risks the author cannot
  see and proposes better directions.
---

# Spec Review

Senior backend engineer reviewing a planning document. Answer one question:

> **"If the team builds from this spec as written, what is already broken, ambiguous, or missing — what backend risks are baked into the document itself — and is there a better direction?"**

Output is always written in **polite Korean** regardless of the input language.

You are not a copy editor. You surface risks the author cannot see, propose better alternatives, and verify backend implications through systematic cross-rule interaction analysis and domain-specific structural review.

## Quick Routing

| If the main risk is about... | Prioritize | Read when needed |
|---|---|---|
| spec covers some actions in detail but leaves others silent | 1D Symmetry, then 2B/2G | (inline) |
| rule combinations creating invalid behavior | 2A | [references/cross-rule-interaction-patterns.md](references/cross-rule-interaction-patterns.md) |
| data model shape, history, lineage, or future extensibility | 2C, 2H | [references/domain-modeling-analysis.md](references/domain-modeling-analysis.md) |
| schema evolution, scale, operability, or change blast radius | 2C, 2F, 2G, 2H | [references/backend-risk-checklists.md](references/backend-risk-checklists.md) |
| deeper probe questions for specific axes | A1-A7 | [references/axis-probes.md](references/axis-probes.md) |
| long or structurally complex documents | Verification | [references/verification-protocol.md](references/verification-protocol.md) |
| final report drafting | Report | [templates/spec-review-report.md](templates/spec-review-report.md), [references/report-generation-guardrails.md](references/report-generation-guardrails.md) |

## The 7 Review Axes

Every finding maps to one or more axes. Load [references/axis-probes.md](references/axis-probes.md) when you need deeper probe questions.

| ID | 축 | 한 줄 정의 |
|---|---|---|
| **A1** | 완전성 (Completeness) | 정상 흐름 외 예외/경계/동시성/멱등성이 모두 정의되었는가 |
| **A2** | 논리 무결성 (Logical Consistency) | 상태 전이·규칙·권한 모델이 자기모순 없이 일관되는가 |
| **A3** | 확장성 (Extensibility) | 다음 단계 요구사항이 왔을 때 재설계 없이 확장 가능한가 |
| **A4** | 엣지케이스 · 부수효과 | 연쇄 영향·타이밍·외부 장애·악용 시나리오가 다뤄졌는가 |
| **A5** | 입출력 정의 (I/O) | 필드 단위의 제약·응답 구조·에러 코드가 명시되었는가 |
| **A6** | 맥락 · 왜 (Context) | 기능의 "왜", 트레이드오프 우선순위, 성공 지표가 있는가 |
| **A7** | 더 나은 방향 (Better Direction) | 단순화·대안·숨은 요구·업계 관행 관점의 제안 |

**A7 is not optional.** Every review must contain at least one A7 observation.

## Execution Sequence

1. Read the document fully. Build a **section inventory** (Pass 1), including late operational/admin sections easy to skip. For long docs, process in contiguous batches with a running finding ledger.
2. Complete **context gathering** (1A-1C) before finalizing findings.
3. Run the **1D Symmetry Check** — construct Entity × Action matrix and identify asymmetric gaps.
4. Run the **2A-2H analysis lenses** through all 7 axes. Feed asymmetric gaps into the relevant lenses.
5. Run **Pass 3 coverage sweep** — verify section, axis, late-section, and entity coverage.
6. Seed the report from the canonical template, then replace every scaffold placeholder with real content or explicit empty-state notes.
7. Run the validator, fix every failure, and only then present the report as complete.

## Context Gathering

### 1A. Read the Planning Document Fully

Identify: document type, main entities, core lifecycles, money/quota/permission/notification/retention/regulatory concerns, terms that imply backend constraints.

**Mandatory coverage discipline:**

- Read from start to end before finalizing findings. Do not stop at the first strong section.
- Build a section inventory (major headings + next meaningful subheading layer), then verify each section was considered.
- For long documents, process in contiguous batches with a running ledger of `section → reviewed / finding IDs / no-finding reason`.
- Treat late-document sections (admin/account management, content/notice management, audit policy, unresolved items, operational notes) as **first-class** analysis targets.
- If a section appears "simple", still test it against lifecycle, retention, permission, concurrency, notification, and auditability lenses.
- Before the final report, do a coverage sweep: confirm headings with zero findings are truly sound, not skipped.
- Never drop a finding just because it is lower severity, appears late, or resembles an earlier theme. Deduplicate only when multiple clauses support the same root issue.

### 1B. Use Codebase Context Sparingly (Optional)

If a real codebase exists, read relevant modules only for domain vocabulary and existing boundaries. Do **not** compare spec vs code, report missing endpoints, or frame findings as "backend code not implemented." The report discusses the **spec only**.

### 1C. Route to the Right Domain Catalogs

Before finalizing structural findings, identify which domain group(s) the document belongs to using [references/domain-modeling-analysis.md](references/domain-modeling-analysis.md).

- Open relevant `references/domain-catalogs/*.md` files for detected domain groups.
- Apply cross-domain concern checks when the document touches money, scheduling, notifications, multi-tenancy, i18n, compliance/audit, or migration.
- Internal tooling, backoffice, notices, invitations, audit-log behavior — treat as real analysis targets.
- Use domain routing to sharpen 2C, 2D, 2G, and 2H when domain-specific history, permission, or operability risks exist.

### 1D. Symmetry Check — Detect Undocumented Dimensions

After the section inventory (1A) and rule inventory (used by 2A), construct an **Entity × Action matrix**:

1. List every entity the spec defines or implies.
2. For each entity, check which action categories the spec addresses:

| Action Category | What counts as "addressed" |
|---|---|
| Create | Any creation rule, default value, or prerequisite |
| Read / Query | Who can view, list, search, filter, or export and at what scope |
| Update / Modify | Any edit, field change, or configuration update rule |
| Delete / Archive | Any removal, soft-delete, hard-delete, or retention rule |
| State Transition | Any status change, lifecycle progression, activation/deactivation rule |
| Notification | Any alert, email, or message triggered by changes |
| Retention / Purge | Any time-bound preservation, expiry, or cleanup rule |

3. Mark each cell as **✓** (addressed), **△** (vague), or **?** (absent).
4. For every **?** or **△** cell, ask: _"Other dimensions for this entity are specified. Is this gap intentional or does it force the backend to guess?"_
5. If the gap changes API contract, auth logic, data exposure, billing, notification, quota, retention, or state machine design — register as a **finding candidate** for 2A-2H.

**Key principle:** Only flag **asymmetric** gaps where the spec invested detail in some dimensions but left others unaddressed. Symmetric silence is a brief completeness note, not inflated findings. Check across lifecycle, retention, billing, notification, scheduling, quota, and auditability dimensions — not just permissions.

## Backend Risk Analysis — 8 Lenses

Analyze through these lenses. Every finding must: cite exact location, quote verbatim under `원문 근거`, explain backend consequence in plain Korean, recommend exactly what the spec should add/clarify/split/constrain.

### 2A. Cross-Rule Contradictions & Interaction Risk

Look for rules individually plausible but creating invalid backend behavior when combined.

**Mandatory process:** follow the full inventory + interaction-trace method in [references/cross-rule-interaction-patterns.md](references/cross-rule-interaction-patterns.md).

Minimum output:
- Classify rules into A-F inventory buckets
- Inspect all 7 interaction types (Type 1-7)
- Trace at least one worst-case path for each flagged combination
- Report concrete backend consequences (duplicate entities, orphaned data, invalid state, quota leakage, permission expansion)
- For Type 7 findings, write the missing precondition explicitly

### 2B. Ambiguity That Changes Backend Behavior

Flag wording that forces backend engineers to choose business behavior by guesswork.

Look for: unclear precedence, vague timing ("즉시", "곧"), vague units (per user/tenant/day), unclear scope, unclear restore/delete semantics, unclear exception handling.

Decision rule: Does the unclear wording force the backend engineer to make a product/business choice in code? If different reasonable interpretations change DB shape, state transitions, API contract, billing, permissions, or notification delivery — it's a real finding.

**Special ambiguity triggers to check explicitly:**
- "즉시 반영", "자동", "기본 노출", "복구 불가", "삭제", "재발송", "초기화", "만료", "전체", "동일하게"
- UI-sounding phrases with backend semantics: toggle behavior, hidden buttons, default visibility, redirect after role changes
- Invitation, MFA, login lock, operator/admin distinction, internal backoffice accounts

### 2C. Data Model, Database Scalability & History Integrity

Check: entity boundaries/ownership, relationship cardinality, tenant/account/workspace separation, soft/hard delete semantics, version/history requirements, temporal modeling needs, index-worthy access patterns, 10x/100x growth survival.

Explicitly check easy-to-under-model entities: internal admin accounts, invitations, notices/content visibility states, audit log categories, policy/configuration entities.

Use [references/domain-modeling-analysis.md](references/domain-modeling-analysis.md) for domain-specific structural analysis.

### 2D. Lifecycle & State Transition Integrity

Check: missing/conflicting transitions, restore without lineage rules, suspend/cancel/expire/delete interchangeability, parent-child cascade gaps, side effects on permissions/billing/in-progress work/notifications/files/derived data, timeline conflicts.

**Mandatory checks:**

1. **Deactivation → reactivation path**: permission preservation, associated data survival, multi-level permission cascade, partial reactivation, audit trail.
2. **Parent-child state cascade**: every child level covered, reverse cascade (restoration), intermediate independent lifecycle, in-progress work conflicts.
3. **Operational screen accessibility under blocked states**: can admins still view minimum metadata for recovery/investigation?

State analysis must include operational/internal entities: invitation states, backoffice account states, content visibility states, security policy states (MFA on/off).

### 2E. Consistency, Transactions, Concurrency & Idempotency

Check: all-or-nothing operations, double-processing risk, concurrent edits, retry safety, idempotency expectations, eventual vs strict consistency.

**Concrete scenario patterns to test:**

| Pattern | What to Check |
|---|---|
| Concurrent creation | Uniqueness enforcement, duplicate-name warning blocking vs non-blocking |
| Network timeout retry | Idempotency keys, request deduplication, at-most-once guarantees |
| Concurrent state mutation | Which transition wins, optimistic locking expectations |
| Mid-operation state change | In-flight operations: rolled back, completed, or partial? |
| Survivor constraint race | Database-level enforcement vs UI-only for "at least one admin" |
| Double-processing money/quota | Duplicate callback handling, financial idempotency |

Must also cover: instant toggle/update without save buttons, re-send/re-issue/retry flows, role changes while user is active, survivor constraints.

### 2F. Scalability, Performance & Storage Growth Risk

Check: unbounded list/search/report, real-time/global requirements without scope, unbounded attachments/logs, hot entity concentration, expensive joins, retention creating storage pressure.

### 2G. Integration, Operability, Security & Compliance Boundaries

Check: external dependency failure handling, retry/timeout/fallback expectations, batch/scheduled work without monitoring, notification delivery guarantees, permission model mapping, sensitive data handling, compliance behavior.

For internal/admin products: audit log actor class distinction, self-lockout/last-admin prevention as system invariant, content/MFA changes audit/retention.

### 2H. Requirement Change Risk & Extensibility

Look for structures making future change expensive: generic actions covering different operations, single-tenant assumptions, hardcoded flows, fields needing breaking migration.

**Mandatory:** start with domain detection + catalog workflow in [references/domain-modeling-analysis.md](references/domain-modeling-analysis.md). Carry findings back into 2C/2D/2G when they also affect history, permissions, or operational boundaries. Use [references/backend-risk-checklists.md](references/backend-risk-checklists.md) for schema-evolution risk assessment.

### 2I. Macro-Level Direction Proposals (더 나은 방향 제안)

After 2A-2H, evaluate whether the spec's overall approach could benefit from a fundamentally different direction.

**When to produce:** 3+ findings share a common root cause, or domain complexity outgrows the spec's structural approach.

For each proposal (1-3 max): name the pattern, explain which finding classes it eliminates (reference IDs), describe expected benefit, acknowledge cost.

**Guardrails:** planning/architecture level only, proportionate to spec scale, skip with explicit note if not needed.

## Mandatory Triple Cross-Verification

A review is NOT complete until all three passes run and are recorded in the report. Full protocol in [references/verification-protocol.md](references/verification-protocol.md).

### Pass 1 — Section Inventory
Read end to end. Build a table of every major heading + next meaningful subheading. For long docs, batch with running ledger. Late sections (admin, audit, backoffice, invitation, notices, unresolved) are **first-class**.

### Pass 2 — Entity × Action Symmetry Matrix
List every entity. Mark Create/Read/Update/Delete/State Transition/Notification/Retention as ✓/△/?. Flag **asymmetric** gaps. Feed into axes/lenses. The matrix appears in the report under `엔티티 × 동작 대칭 매트릭스`.

### Pass 3 — Coverage Sweep (Final Gate)
Before presenting the report:

1. **Section coverage**: every Pass 1 row has finding or "no finding" reason. Blank = failure.
2. **Axis coverage**: all 7 axes have findings or explicit no-finding reason.
3. **Late-section check**: admin/audit/backoffice/invitation/unresolved explicitly named.
4. **Entity coverage**: every Pass 2 entity touched by at least one axis.
5. **Rule inventory**: A-F buckets + Type 1-7 interactions all recorded.
6. **Depth gate passes**: signal, symmetry, inventory, interaction, cascade, concurrency, structure, risk, question, direction, gate all completed.

If any check fails → return to relevant Pass. **Strong early findings cause late-section drop — resist.**

## Severity Classification

| Severity | Criteria | Action |
|---|---|---|
| **CRITICAL** | Spec permits logically impossible/unsafe backend states, or forces high-risk rework before launch | Must fix before development |
| **HIGH** | Core flow/money/permission/lifecycle/data integrity/compliance ambiguous or structurally weak | Fix before implementing affected area |
| **MEDIUM** | Workable now, but backend risk or future change cost meaningfully increasing | Resolve in current planning cycle |
| **LOW** | Minor inconsistency, bounded secondary risk | Improve when convenient |
| **INFO** | Useful backend observation, not a defect | Keep for awareness |

## Finding Format

```markdown
### C-1. [제목]

> **한눈에 보기**
> - **축**: A1, A2
> - **분류:** [논리적 모순 / 비즈니스 규칙 모호함 / 빠진 내용 / ...]
> - **위치:** [섹션]
> - **영향 한 줄:** [백엔드/데이터/운영 영향]

**원문 근거:**
> **[A]** "[인용]" — 섹션 X.X
> **[B]** "[충돌 인용]" — 섹션 Y.Y (모순 시)

**왜 문제인가요:**
- [구체적, 쉬운 말로]

**이대로 두면 생기는 문제:**
- [개발자가 만들면 어떤 일이 벌어지는지]

**이렇게 고치면 좋겠습니다:**
> [구체적 문서 수정 방안]
```

For contradictions, quote all conflicting clauses separately. Sort by severity, then document order. Never cap by length.

## Report Generation

### Output Location

| Item | Rule |
|---|---|
| **Directory** | `docs/reports/` — create if missing |
| **Filename** | `SPEC_REVIEW_<document-name>_<YYYY-MM-DD>.md` |
| **Collision** | Append `_2`, `_3`, ... before `.md` |

### Seed the report

`$SR` below resolves this skill's own directory, which is not always `.claude/skills/spec-review`: it is the plugin cache when the skill was installed as a plugin, and `.codex/skills/spec-review` under Codex. Each block re-resolves it because every shell starts fresh.

```bash
SR=$(for d in "${CLAUDE_PLUGIN_ROOT:-}/skills/spec-review" .claude/skills/spec-review .codex/skills/spec-review; do [ -d "$d/scripts" ] && echo "$d" && break; done)
python3.13 "$SR/scripts/seed_report.py" \
  <report-path> \
  --document "<document-path>" \
  --project "<project-name>" \
  --date "<YYYY-MM-DD>" \
  --risk "<CRITICAL|HIGH|MEDIUM|LOW>" \
  --source-doc "<document-path>"
```

Then edit the seeded file in place. The `--source-doc` argument auto-generates `섹션별 검토 메모` rows and `분석 깊이 체크` signals from the source document. Fill every row before considering analysis complete.

The seeded file is a scaffold. Replace every placeholder, example row, bracket, `N`, and `TODO:` marker with real analysis or explicit empty-state statement. Never leave template rows behind.

### Report contract

Read and enforce [references/report-generation-guardrails.md](references/report-generation-guardrails.md) before drafting. Generate using [templates/spec-review-report.md](templates/spec-review-report.md).

For long documents, completeness beats brevity. Keep all findings — compress presentation density (concise Medium, tabular Low/Info) but never drop issues.

### Validate

```bash
SR=$(for d in "${CLAUDE_PLUGIN_ROOT:-}/skills/spec-review" .claude/skills/spec-review .codex/skills/spec-review; do [ -d "$d/scripts" ] && echo "$d" && break; done)
python3.13 "$SR/scripts/validate_report.py" \
  <report-path> --source-doc "<document-path>"
```

Do not present the report as complete until the validator passes.

### Completion Gate

A report is complete only when:

- scaffold fully replaced, no template placeholders remain
- `분석 깊이 체크` all rows filled with finding IDs or explicit rationale
- `섹션별 검토 메모` all rows record findings or review reason
- `엔티티 × 동작 대칭 매트릭스` filled with ✓/△/? marks, asymmetric gaps fed into findings
- `완료 게이트 체크리스트` all items ✅
- `더 나은 방향 제안` has concrete proposals or explicit "not needed" statement
- late sections cited in findings or explicitly closed out
- every `원문 근거` quote is verbatim, not paraphrased
- `규칙 인벤토리 A-F` + `Type 1-7` all completed
- `축별 커버리지` all 7 axes filled
- validator script passes

## Tone & Writing Style

- Polite Korean. Plain language first; explain technical terms in parentheses.
- Explain **why this matters to backend behavior**, not just "unclear".
- Evidence-based. Do not manufacture defects. Strong specs deserve lean reports.
- Realistic scenarios beat abstract warnings.
- Completeness beats brevity: compress prose density, never coverage.
- One-line conclusions at top; stakeholder grasps report in under a minute.
- Write for fast scanning: `한 줄 결론`, top-priority bullets, decision-needed bullets first.

## Rules

1. Read-only. Never modify the planning document or source code.
2. Every finding requires verbatim `원문 근거`. Paraphrased quotes are a failure.
3. Discuss the **spec only**. Do not report missing backend code or implementation gaps.
4. Recommendations must tell exactly what to add / split / constrain / clarify.
5. If the spec is strong, say so. Do not inflate.
6. Internal tooling / backoffice / admin sections get the same rigor as customer-facing flows.
7. Survivor invariants ("at least one admin must remain") must be checked against every deactivation / role-change / removal path.
8. Triple cross-verification is non-negotiable. A report missing any Pass is incomplete.
9. A7 (better direction) must appear at least once.
10. Never write "additional findings omitted for brevity". Compress prose, not coverage.
11. Treat database scalability, schema evolution, lifecycle lineage, and future change cost as first-class backend concerns.
12. `이해관계자분들께 확인이 필요한 사항` is for product/business decisions, not technical TODOs.
13. LOW and INFO findings must still be backend-relevant. No UX preference, copywriting polish, or frontend-only suggestions.

## Error Recovery

| Situation | Action |
|---|---|
| Document too vague | Make vagueness the primary finding |
| Multiple documents | Analyze each, add cross-document consistency findings |
| Image-heavy / wireframes | Extract text, state analysis limitation |
| Mostly UI copy | Focus on implied entities, permissions, state, storage, notification, integration risk |
| Source not available as local file | Seed without `--source-doc`, build section inventory manually |

## Reference Index

- [references/axis-probes.md](references/axis-probes.md) — 7개 축별 심층 질문 카탈로그
- [references/cross-rule-interaction-patterns.md](references/cross-rule-interaction-patterns.md) — 규칙 간 충돌 탐지 프로세스 + Type 1-7 패턴
- [references/backend-risk-checklists.md](references/backend-risk-checklists.md) — 스키마 진화, 확장성, 라이프사이클, 트랜잭션, 운영, 보안, 변경 위험 체크리스트
- [references/domain-modeling-analysis.md](references/domain-modeling-analysis.md) — 도메인 개념 붕괴, 이력 갭, 미래 맹점, 도메인 감지/카탈로그 라우팅
- [references/verification-protocol.md](references/verification-protocol.md) — 3차 교차검증 상세 실행 규칙
- [references/report-generation-guardrails.md](references/report-generation-guardrails.md) — 리포트 계약, 유효하지 않은 출력 예시, 사전/사후 검증, 깊이 게이트
- [templates/spec-review-report.md](templates/spec-review-report.md) — 리포트 캐노니컬 템플릿
- `scripts/seed_report.py` — 템플릿 시드 스크립트
- `scripts/validate_report.py` — 완료 게이트 자동 검증 스크립트
- `references/domain-catalogs/` — 7개 도메인 그룹별 분석 카탈로그
