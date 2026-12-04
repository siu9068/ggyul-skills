# Domain Modeling & Extensibility Analysis

> **This lens is fundamentally different from 2A-2G.** Lenses 2A-2G find problems _within_ what the spec explicitly describes (e.g., "this flow has no error path"). Lens 2H evaluates whether the spec's _structural approach to the domain_ is adequate — whether the way features are modeled prevents capabilities that should exist, even if the spec never mentions them.

## Table of Contents

- [Domain Concept Collapsing](#domain-concept-collapsing)
- [History & Lineage Gaps](#history--lineage-gaps)
- [Future Requirement Blindspots](#future-requirement-blindspots)
- [Missing Domain Concepts](#missing-domain-concepts)
- [Domain Detection & Catalog Application](#domain-detection--catalog-application)

## Domain Concept Collapsing

When semantically distinct business operations are forced into a single mechanism, preventing proper differentiation, audit trails, or future capability.

**What to look for:**

- Multiple lifecycle operations (creation, extension, renewal, termination, suspension, transfer) modeled as a single "edit" or "update" action
- Distinct business events (approval, rejection, escalation, override) collapsed into a generic "status change"
- Different relationship types (ownership, delegation, inheritance, reference) treated as a single "link" or "association"
- Separate entity lifecycles merged into one entity with a type/status flag instead of proper separate flows

**Lifecycle red flags (always check explicitly for lifecycle-heavy domains):**

- Extension, renewal, re-contract, termination, restore, add-on sale, scope change, reassignment, approval, rejection, publish/unpublish, archive, reopen, refund, reversal, escalation, or transfer all appear to reuse the same generic update flow
- The spec mentions separate buttons/screens/events for lifecycle actions, but the persistence model is still described as simple field overwrite
- The spec says "history is in audit log" but does **not** say whether these lifecycle actions create separate immutable versions, amendments, revisions, successors, or event records
- The spec distinguishes lifecycle actions in UX copy but collapses them in data modeling language (e.g. "update item info" covering extension, approval, reassignment, add-on, or archival)

**Cross-domain collapsing patterns (check against the spec's domain):**

| Domain Group | Common Collapsing Pattern | What Gets Lost |
|---|---|---|
| Contract/Insurance/Subscription | Renewal, amendment, endorsement, rider all as "edit" | Each has different approval rules, pricing logic, effective dates |
| Banking/Fintech | Deposit, withdrawal, transfer, fee, interest all as "transaction" | Reversibility rules, regulatory reporting categories, settlement timing differ |
| E-Commerce/Marketplace | New order, exchange, return, refund, partial cancel all as "order update" | Each triggers different inventory, payment, and fulfillment flows |
| HR/Workforce | Hire, transfer, promotion, demotion, termination all as "employee update" | Each has different approval chains, compensation recalculation, benefits impact |
| Healthcare/Medical | Encounter, visit, admission, referral, consultation all as "appointment" | Clinical documentation requirements, billing codes, care continuity rules differ |
| Education/LMS | Enrollment, withdrawal, transfer, leave of absence all as "student status change" | Financial aid impact, transcript notation, readmission eligibility differ |
| Project/Agile | Task creation, reassignment, escalation, blocking, splitting all as "task update" | Workload redistribution, dependency recalculation, notification rules differ |
| Logistics/Supply Chain | Shipment creation, split, merge, reroute, return all as "shipment update" | Carrier assignment, customs documentation, cost recalculation differ |
| Legal/Case | Filing, amendment, motion, discovery, settlement all as "case update" | Deadline rules, opposing party notification, judge assignment rules differ |
| Booking/Reservation | New booking, modification, cancellation, no-show, waitlist promotion all as "booking update" | Cancellation policies, availability recalculation, penalty rules differ |
| CRM/Sales | Lead capture, qualification, proposal, negotiation, close all as "deal update" | Stage-specific required fields, automation triggers, forecasting rules differ |
| IoT/Device | Provisioning, firmware update, calibration, decommission, reactivation all as "device update" | Security certificate lifecycle, compliance re-certification, data retention rules differ |
| Content/Publishing | Draft, review, publish, revise, retract, archive all as "content update" | Editorial approval chains, SEO impact, legal notice requirements differ |

**How to detect it:** For every "modify" or "update" operation in the spec, ask: _"Are there semantically different reasons this modification happens? Would a business user describe these as the same action?"_ If a lifecycle "modification" can mean extension, renewal, reassignment, approval, archive, refund, reopen, or termination — these are collapsed concepts.

**Required drill-down for lifecycle-heavy domains:**
For every primary business entity with a lifecycle (especially contracts, agreements, subscriptions, policies, licenses, orders, approvals, user permissions, cases, content/documents, workflows), explicitly test whether the spec distinguishes all of the following:

1. Metadata edit to the current effective record
2. A lifecycle progression action (e.g. extend, renew, approve, reject, publish, archive, transfer, reopen)
3. A successor/replacement action after expiry, closure, supersession, or reassignment
4. Termination / cancellation / closure
5. Restore / reactivation / reopening after suspension, closure, archival, or rejection
6. Scope expansion / partial change / add-on that changes entitlements or behavior without replacing the whole record

If the spec does not clearly say which of these create **new immutable records** versus which simply update the current record, report it as a finding even if an audit log is mentioned.

**Severity: CRITICAL** when it prevents audit/history trails or regulatory compliance. **HIGH** when it blocks differentiation of business operations that have different rules, approval flows, or downstream effects.

## History & Lineage Gaps

When operations that should produce separate, immutable records are modeled as in-place updates, destroying the ability to trace what happened and when.

**What to look for:**

- Lifecycle state transitions modeled as field updates rather than separate event/history records
- No mention of audit trail, change log, or history table for entities that undergo state changes
- Versioning absent for entities that get modified over time (contracts, pricing, configurations, policies)
- "Before" state not preserved when updates occur — no way to answer "what was this last month?"
- Approval/decision history not captured as separate records
- Lifecycle events are recorded only as before/after audit entries, with no immutable version/revision/amendment/successor chain
- No way to answer lineage questions such as "which record was effective before this one?", "was this an edit or a replacement?", "who approved this version?", or "when did this scope change become effective?"

**Domain-specific history requirements (check what applies to the spec's domain):**

| Domain | What MUST Be Traceable | Why |
|---|---|---|
| Contract/Agreement | Amendment chain, version effective dates, signatory changes | Legal disputes, regulatory audit |
| Insurance/Policy | Endorsement history, premium calculation trail, claim adjudication decisions | Actuarial review, regulatory compliance, dispute resolution |
| Banking/Fintech | Every transaction with reversal linkage, interest rate change history, fee schedule versions | Regulatory reporting, reconciliation, customer dispute |
| E-Commerce | Order modification trail, price change history, refund/return linkage to original | Customer service, financial reconciliation, fraud detection |
| HR/Workforce | Position history, compensation history, performance review trail, disciplinary record | Labor law compliance, wrongful termination defense |
| Healthcare | Diagnosis revision history, medication change trail, treatment plan versions | Patient safety, malpractice defense, insurance audit |
| Education | Grade change audit, curriculum version at time of enrollment, credit transfer source | Accreditation, transcript accuracy, student appeals |
| Legal/Case | Filing amendment chain, court order revision, evidence submission log | Judicial review, appeal proceedings |
| Government/Regulatory | Policy version at time of decision, citizen interaction log, benefit calculation trail | FOIA requests, audit, appeal proceedings |
| Manufacturing/QC | Inspection result history, specification version at production time, defect trace-back | Product recall, warranty claims, regulatory compliance |
| IoT/Device | Firmware version history, calibration record, alert/incident chain | Safety compliance, warranty, root cause analysis |

**How to detect it:** For every entity that can be modified, ask: _"If a stakeholder asks 'show me the history of this entity', can the system answer? If they ask 'what changed between version N and N+1', is that data preserved?"_

**Additional lineage test for lifecycle-heavy domains:**
Ask all of these explicitly:

- Can the system distinguish **simple edit vs lifecycle transition vs replacement/successor vs restore/reopen vs partial scope change** from stored records alone?
- Can it reconstruct the full effective timeline of the entity without replaying ambiguous audit messages?
- Can it prove which state/terms/permissions/content were active on a specific date?
- Can it show parent/child, predecessor/successor, or revision relationships between records when needed?

If any answer is "no" or "unclear", raise a History & Lineage finding. Do not treat generic audit-log before/after entries as sufficient evidence of proper lifecycle history.

**Severity: HIGH** when business or regulatory requirements likely need history (contracts, financial records, user permissions, compliance-sensitive data). **MEDIUM** for general operational data.

## Future Requirement Blindspots

When the spec's current structural approach fundamentally prevents capabilities that are predictable future requirements for this domain.

**What to look for:**

- Single-tenant assumptions that prevent multi-tenancy
- Hardcoded workflow sequences that prevent customization or branching
- Monolithic entity designs that prevent partial operations (e.g., can't modify part of a contract independently)
- Absence of extensibility points (hooks, events, plugins) for entities that typically need customization
- Tight coupling between entities that should be independently evolvable
- Reporting/analytics requirements impossible to satisfy with the described data model

**Domain-specific future blindspot patterns:**

| Domain | Current Structure Risk | Predictable Future Need | Migration Cost |
|---|---|---|---|
| Contract/Agreement | Single approval chain | Multi-level, conditional approval per contract type/region | Breaking schema + logic migration |
| Insurance | Hardcoded product types | Parametric insurance, usage-based, micro-insurance | Product engine redesign |
| Banking/Fintech | Single currency/locale | Multi-currency, cross-border, regulatory per jurisdiction | Fundamental data model change |
| E-Commerce | Single-seller model | Marketplace with multi-vendor, split payments | Order/fulfillment architecture redesign |
| HR/Workforce | Single-entity payroll | Multi-entity, multi-country, contractor mixed payroll | Compensation engine rebuild |
| Healthcare | Single-facility model | Multi-facility, care network, telemedicine integration | Patient record architecture change |
| Education | Fixed semester model | Competency-based, self-paced, micro-credentials | Academic calendar + grading redesign |
| Logistics | Point-to-point routing | Multi-leg, intermodal, cross-dock optimization | Route planning engine rebuild |
| Manufacturing | Single-site production | Multi-site, outsourced, just-in-time across suppliers | BOM + production planning redesign |
| CRM/Sales | Linear pipeline stages | Multi-track deals, partner channels, ABM campaigns | Pipeline + forecasting model change |
| Booking/Reservation | Single-resource booking | Multi-resource packages, dynamic pricing, yield management | Availability engine redesign |
| IoT/Device | Individual device management | Fleet management, edge computing, predictive maintenance | Device topology + analytics redesign |
| Content/Publishing | Single-locale content | Multi-locale, A/B testing, personalization, syndication | Content model + delivery architecture change |
| Government/Regulatory | Single-program administration | Cross-program eligibility, federated identity, interagency | Eligibility engine + identity redesign |

**How to detect it:** Based on the domain (e.g., contract management, e-commerce, healthcare), identify 3-5 capabilities that are commonly needed within 1-2 years of launch. Check whether the spec's current structure would _prevent_ adding them without a fundamental redesign.

**Severity: HIGH** when the structural limitation would require a breaking migration or fundamental redesign to overcome. **MEDIUM** when workarounds exist but are suboptimal.

## Missing Domain Concepts

Industry-standard concepts for this domain that the spec does not mention at all, suggesting the planning may have gaps in domain understanding.

**What to look for — by domain:**

- For **contract/agreement domains**: versioning, amendment chains, renewal vs. new contract distinction, grace periods, SLA tracking, penalty/breach handling, force majeure, assignment/novation
- For **insurance domains**: underwriting rules, actuarial tables, reinsurance, subrogation, salvage, claims reserve, loss ratio, policy endorsement chain, deductible/copay structure, benefit schedule
- For **subscription/SaaS domains**: plan hierarchy, feature gating, usage metering, proration, trial-to-paid conversion, downgrade data retention, seat management, overage billing
- For **banking/fintech domains**: double-entry accounting, reconciliation, settlement, clearing, AML/KYC checks, interest accrual, loan amortization, collateral management, regulatory capital
- For **e-commerce/retail domains**: cart abandonment, partial fulfillment, split shipment, return/refund lifecycle, dispute resolution, dynamic pricing, inventory reservation, product variants/SKU
- For **user/permission domains**: role hierarchy, permission inheritance, delegation, temporary access, separation of duties, attribute-based access control, consent management
- For **order/transaction domains**: partial fulfillment, split shipment, return/refund lifecycle, dispute resolution, order splitting, backorder management
- For **content/document domains**: versioning, approval workflows, archival policy, retention schedules, content lifecycle, taxonomy/tagging, localization, rights management
- For **HR/workforce domains**: job requisition, offer management, onboarding/offboarding checklists, performance cycle, succession planning, competency framework, leave accrual, time tracking, payroll integration, benefits administration, disciplinary process
- For **healthcare/medical domains**: care plan, clinical pathway, order set, medication reconciliation, problem list, allergy list, immunization record, consent management, advance directive, referral management, clinical decision support, HIPAA compliance mechanisms
- For **education/LMS domains**: course catalog, prerequisite chain, learning outcomes/competencies, rubric, portfolio, transcript, degree audit, academic calendar, credit transfer, student information system integration, accreditation compliance
- For **logistics/supply chain domains**: bill of lading, customs documentation, carrier management, route optimization, warehouse slot allocation, cross-docking, reverse logistics, freight audit, shipment consolidation, proof of delivery
- For **manufacturing domains**: bill of materials (BOM), production order, quality inspection, work center/routing, material requirement planning (MRP), lot/batch tracing, non-conformance report, engineering change order, preventive maintenance schedule
- For **project management domains**: work breakdown structure, dependency graph, critical path, resource allocation, milestone tracking, risk register, change request process, earned value management, sprint/iteration planning
- For **legal/case management domains**: matter management, conflict check, statute of limitations tracking, document hold/preservation, billing (time entry + disbursement), court calendar integration, opposing party management, privilege log
- For **CRM/sales domains**: lead scoring, account hierarchy, opportunity pipeline stages, quote/proposal management, territory management, partner/channel management, customer segmentation, churn prediction signals
- For **booking/reservation domains**: availability calendar, overbooking policy, waitlist management, dynamic pricing/yield management, no-show policy, group booking, recurring reservation, resource dependency chain
- For **IoT/device management domains**: device provisioning, firmware OTA update, telemetry collection, alert/threshold management, device twin/shadow, edge processing rules, certificate lifecycle, fleet grouping
- For **government/public sector domains**: citizen identity management, benefit eligibility engine, case worker assignment, inter-agency data sharing, FOIA/transparency compliance, regulatory comment period, grant management, audit trail for decisions
- For **marketplace/platform domains**: seller onboarding/verification, commission structure, dispute/mediation, escrow, platform vs seller liability, review/rating integrity, category taxonomy, search ranking
- For **any domain with money**: reconciliation, audit trail, currency handling, rounding policy, refund vs. credit distinction, tax calculation, invoicing lifecycle, payment retry/dunning, revenue recognition
- For **any domain with scheduling**: timezone handling, recurring event rules, conflict detection, buffer time, multi-timezone coordination, cancellation/rescheduling policy, waitlist promotion
- For **any domain with notifications**: channel preference, delivery guarantee (at-least-once vs exactly-once), template versioning, opt-out/consent, digest/batching, priority escalation, delivery status tracking

**For lifecycle-heavy domains, always check these seven concepts explicitly:**

1. Immutable version / revision / amendment / event record where appropriate
2. Replacement/successor flow as distinct from simple in-place edit
3. Effective-from / effective-to dates or equivalent temporal model per version/state
4. Parent-child, predecessor-successor, or revision lineage between records where applicable
5. Partial scope change / add-on / reassignment / approval handling
6. Distinct lifecycle actions (e.g. terminate vs expire vs suspend vs restore vs archive vs reopen)
7. Ability to answer "what state/terms/permissions/content were active on date X?"

**How to detect it:** Identify the spec's primary domain. List 5-10 concepts that are standard in that domain. Check which ones are entirely absent from the spec. An absent concept is a finding only if it's genuinely expected for this type of system — don't flag concepts from unrelated domains.

**Severity: MEDIUM** for missing concepts that will likely be needed. **HIGH** if the missing concept relates to compliance, legal requirements, or financial accuracy. **INFO** if the concept is nice-to-have but not critical.

---

## Domain Detection & Catalog Application

> This section helps the analyzer identify which domain the spec belongs to and which domain-specific catalogs to consult. **Always apply this step before performing the 4 sub-lens analyses above.**

### Step 1: Identify the Primary Domain

Read the spec and classify it into one or more of the following domain groups based on core entities, business flows, and terminology:

| Group | Domain Keywords | Catalog File |
|---|---|---|
| **A. Lifecycle-Heavy** | contract, agreement, SLA, insurance, policy, claim, subscription, plan, license, lease, tenancy, rental | [group-a-lifecycle.md](domain-catalogs/group-a-lifecycle.md) |
| **B. Transaction/Money-Heavy** | bank, payment, billing, invoice, ledger, settlement, loan, deposit, withdrawal, e-commerce, order, cart, checkout, marketplace, accounting, ERP | [group-b-transaction.md](domain-catalogs/group-b-transaction.md) |
| **C. Process/Workflow-Heavy** | employee, HR, payroll, leave, attendance, project, task, sprint, agile, legal, case, court, filing, government, regulation, permit, approval, workflow, BPM | [group-c-process.md](domain-catalogs/group-c-process.md) |
| **D. Resource/Capacity-Heavy** | shipment, delivery, route, warehouse, logistics, production, manufacturing, BOM, QC, booking, reservation, calendar, inventory, asset, fleet | [group-d-resource.md](domain-catalogs/group-d-resource.md) |
| **E. Content/Knowledge-Heavy** | course, curriculum, student, grade, LMS, article, publish, CMS, editorial, media, document, knowledge base, wiki, content, library | [group-e-content.md](domain-catalogs/group-e-content.md) |
| **F. Relationship/Network-Heavy** | lead, opportunity, account, CRM, pipeline, seller, buyer, marketplace, platform, review, message, chat, notification, community, social, forum | [group-f-relationship.md](domain-catalogs/group-f-relationship.md) |
| **G. Physical/Device-Heavy** | device, sensor, IoT, telemetry, firmware, patient, diagnosis, treatment, clinical, EMR, EHR, farm, crop, livestock, agriculture | [group-g-physical.md](domain-catalogs/group-g-physical.md) |

### Step 2: Apply Domain-Specific Catalog

1. Read the relevant catalog file(s) for the identified domain group(s)
2. For each domain entry in the catalog, check:
   - **Concept collapsing patterns**: Are any of the listed distinct operations collapsed in the spec?
   - **History/lineage requirements**: Does the spec preserve what the domain requires?
   - **Future requirement blindspots**: Does the current structure block predictable needs?
   - **Essential domain concepts**: Which standard concepts are missing?
3. A spec may span multiple domain groups (e.g., an insurance platform with e-commerce features) — apply all relevant catalogs

### Step 3: Cross-Domain Concerns

Some concerns apply regardless of domain. Always check:

| Concern | Check | Applies When |
|---|---|---|
| **Money handling** | Reconciliation, rounding, currency, refund vs credit, tax, revenue recognition | Any domain involving payments |
| **Scheduling** | Timezone, recurrence, conflict, buffer, cancellation policy | Any domain with time-based events |
| **Notification** | Channel preference, opt-out, delivery guarantee, template versioning | Any domain sending notifications |
| **Multi-tenancy** | Data isolation, tenant-specific config, cross-tenant reporting | Any SaaS or platform product |
| **Internationalization** | Locale, currency, date format, right-to-left, legal jurisdiction | Any product targeting multiple countries |
| **Compliance/Audit** | Data retention, right to erasure, consent tracking, audit trail completeness | Any domain with PII or regulated data |
| **Data Migration** | Import/export, bulk operations, backward compatibility, version coexistence | Any domain replacing existing systems |
