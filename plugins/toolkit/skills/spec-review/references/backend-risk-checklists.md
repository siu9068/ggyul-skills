# Backend Risk Checklists for Planning Documents

Use this file to evaluate a planning document as backend design input.

Do **not** use it as a generic implementation TODO list. The purpose is to detect whether the **spec itself** creates backend risk, especially in the database model, lifecycle behavior, operability, and future change cost.

## 1. Schema Evolution & Data Integrity

Check whether the spec implies risky persistence decisions:

- Does the feature change the source of truth for an existing field or entity?
- Would this likely require a zero-downtime expand/contract migration?
- Are optional fields likely to become dangerous `NULL` semantics later?
- Does the spec need immutable history, versioning, or effective-date tracking?
- Are relationship cardinalities actually clear enough for the database model?
- If requirements change later, will current field meanings or table boundaries break?

Raise a finding when the spec would make future schema change, backfill, or historical reconstruction expensive or ambiguous.

## 2. Database Scalability & Storage Growth

Check whether growth assumptions are bounded:

- Are list/search/report requirements paginated and scoped?
- Are attachments, logs, events, or notifications bounded by retention or archival rules?
- Does a single tenant, customer, campaign, or record become a likely hot spot?
- Does the spec imply expensive joins, full scans, or frequent historical lookups?
- Does retention create long-lived high-volume tables without partitioning/archive thinking?

Raise a finding when the spec quietly assumes the database can scale forever without any structural consequence.

## 3. Lifecycle, Versioning & Lineage

Check whether lifecycle-heavy entities can be reconstructed safely:

- Are create, update, cancel, suspend, restore, expire, delete, and archive clearly distinct?
- Is there enough information to know whether a change overwrites the current row or creates a new version/event?
- Can the system answer "what state was active on date X?"
- Are parent-child cascade effects defined during lifecycle transitions?
- Does restore/reactivation preserve lineage, create a successor, or do something unclear?

Raise a finding when lifecycle history or regulatory traceability would be unreliable.

Do not limit this check to headline business entities only. Also inspect:

- invitation lifecycle (sent, accepted, expired, resent, cancelled)
- internal/backoffice account lifecycle (invitation, active, inactive, locked)
- content/notice lifecycle (draft, visible, hidden, deleted, archived)
- configuration toggles that still create historical or audit significance (MFA on/off, publish on/off)

**Deactivation → reactivation path (mandatory for features/apps/modules that can be toggled):**

When the spec allows deactivating and reactivating a feature, app, module, or sub-entity within a larger container (e.g., deactivating an App within a Workspace), explicitly check:

- Are permission records (role assignments, access grants) for the deactivated feature **preserved**, **soft-deleted**, or **hard-deleted** during deactivation?
- If permissions are deleted on deactivation, are they **automatically restored** on reactivation, or must the administrator manually reconfigure them?
- Does user-generated data associated with the deactivated feature survive deactivation and become accessible again on reactivation?
- If the feature has its own multi-tier permission model (e.g., App Admin / App Operator / App User), does reactivation restore the entire permission hierarchy or only the top-level toggle?
- Is there an audit record of the deactivation-reactivation cycle that captures the pre-deactivation state?

Raise a finding when the deactivation-reactivation lifecycle path is described in the spec but the data/permission handling during and after deactivation is left undefined.

## 4. Transactions, Concurrency & Idempotency

Check whether backend correctness depends on missing coordination rules:

- Does one user action update multiple entities or systems?
- What happens if one step succeeds and the next fails?
- Could retries or double-clicks duplicate money movement, quota usage, or state changes?
- Could concurrent edits create lost updates or invalid final states?
- Is eventual consistency acceptable, or would delay violate business meaning?

Raise a finding when the spec leaves data integrity vulnerable under retry, duplication, or concurrent activity.

**Concrete scenario patterns to test explicitly:**

When the spec defines creation or mutation operations that involve multiple entities or external side-effects, construct and test the following scenario patterns against the spec's rules:

| Pattern | Scenario Template | What to Check |
|---|---|---|
| **Concurrent creation** | Two admins simultaneously create the same logical entity (e.g., same customer name, same tenant) | Does the spec define uniqueness enforcement? Is the duplicate-name warning blocking or non-blocking? If non-blocking, does the automatic side-effect (e.g., Tenant auto-creation) produce duplicates? |
| **Network timeout retry** | A creation request times out; the client retries; both requests succeed on the server | Does the spec mention idempotency keys, request deduplication, or "at-most-once" guarantees for entity creation? Would retry create 2 contracts, 2 tenants, 2 orders? |
| **Concurrent state mutation** | Two operators simultaneously change the same entity's state (e.g., one suspends while another approves) | Does the spec define which state transition wins? Is there an optimistic locking or versioning expectation? |
| **Mid-operation state change** | An admin deactivates a user/role while that user is actively submitting work or in a multi-step flow | Does the spec define what happens to in-flight operations? Are they rolled back, completed, or left in a partial state? |
| **Survivor constraint race** | Two requests simultaneously try to remove the last entity that satisfies a minimum constraint (e.g., "at least one admin must remain") | Is the constraint enforced at the database level, or only in the UI? Can concurrent requests both pass the check before either commits? |
| **Double-processing of money/quota** | A payment callback arrives twice, or a quota allocation is retried after partial success | Does the spec acknowledge duplicate-processing risk? Are financial/quota operations idempotent by design? |

For each applicable pattern, ask: "Does the spec define enough rules for the backend to guarantee correctness under this scenario, or must the backend engineer invent the coordination rules?"

High-signal trigger phrases:

- "즉시 반영", "즉시 적용", "별도 저장 버튼 없음"
- "재발송", "다시 발송", "이전 링크 파기"
- "모든 활성 세션 강제 종료", "홈으로 이동 처리"
- "최소 1명 이상 유지", "전원 비활성화 불가"

## 5. Integration & Operability

Check how the system behaves when dependencies fail:

- Are timeout, retry, fallback, or manual recovery expectations defined?
- Are asynchronous or scheduled jobs bounded and observable?
- Is there any graceful-degradation rule when an external dependency is down?
- Are notification delivery guarantees and duplicate-send behavior clear?
- Would operators know when the process is stuck, delayed, or partially failed?

Raise a finding when the spec creates operational burden without defining safe failure behavior.

## 6. Security, Privacy & Compliance Boundaries

Check whether the backend enforcement boundary is clear:

- Do role/permission exceptions create ambiguity about actual access scope?
- Does the spec involve PII, sensitive business data, financial records, or regulated retention?
- Are deletion, masking, audit, consent, and retention requirements mutually consistent?
- Could notification, export, or reporting behavior expose more data than intended?

Raise a finding when the spec would leave backend authorization or compliance behavior open to interpretation.

For internal admin tools, also ask:

- can the audit log distinguish privileged actor classes such as admin/operator/system?
- are internal content-management actions (visibility toggle, delete, publish) auditable and retention-aware?
- is a survivor invariant such as "last admin cannot disappear" enforced across every path, not just the obvious button flow?
- do blocked/disabled UI paths still need backend-side precedence rules when concurrent state changes occur?

## 7. Requirement Change Blast Radius

Check how painful ordinary product evolution would become:

- adding new statuses or lifecycle branches
- adding new pricing plans or billing rules
- supporting more tenants, regions, roles, or workspaces
- enabling partial operations instead of whole-record changes
- keeping old and new rules alive during migration

Raise a finding when a foreseeable requirement change would force broad schema rewrites, destructive migrations, or widespread API contract changes.

## Severity Guidance

- **CRITICAL**: the spec permits unsafe data states, unrecoverable ambiguity, or redesign-before-launch risk
- **HIGH**: core lifecycle, data integrity, billing, permission, or compliance behavior is structurally weak
- **MEDIUM**: the feature is buildable now, but growth or change cost is becoming meaningfully expensive
- **LOW**: bounded secondary risk or clarifying improvement
- **INFO**: useful backend observation, not a defect

## Reporting Reminder

The report should say:

- what backend risk exists
- why the wording in the spec creates that risk
- what concrete rule or structure the spec should add

The report should **not** say:

- what code file is missing
- what table/controller/service has not been implemented
- that the team must simply "define the API" without explaining the backend consequence
