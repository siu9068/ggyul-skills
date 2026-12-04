# Report Generation Guardrails

Use this file during the `## Report Generation` phase of `SKILL.md`, together with the still-mandatory workflow and report rules that remain inline in `SKILL.md`.

It preserves the extracted report-contract details, invalid-output examples, pre-save self-check, post-save validation rules, and mandatory depth gate that must be enforced before a spec-analysis report is considered complete.

## Report Contract

Before drafting, read the template file itself and keep the **exact heading names and section order**.

Do not replace them with ad-hoc sections such as `개요 (Executive Summary)`, `상세 분석 결과`, `결론 및 권고 사항`, or numbered custom chapters that bypass the template structure.

The final document must literally start from the template structure, including the top title/table shape and these exact top-level headings where applicable:

- `## 요약`
- `## 발견된 문제 요약`
- `## 규칙 간 충돌 검사 결과`
- `## Critical — 반드시 고쳐야 하는 문제`
- `## High — 해당 기능 개발 전에 고쳐야 하는 문제`
- `## Medium — 이번 기획 사이클에서 다루면 좋은 문제`
- `## Low — 시간 될 때 개선하면 좋은 문제`
- `## 참고 사항`
- `## 축별 커버리지`
- `## 구조 설계 분석 — 기획서가 미래 변화에 대응할 수 있는가`
- `## 백엔드 위험 분석`
- `## 더 나은 방향 제안`
- `## 다음에 할 일`

If your draft uses different headings, rewrite it before saving.

Do not invent alternative top matter such as custom report titles, custom metadata bullets, or bespoke numbering. Start from the template file contents and replace placeholders only.

**Finding format is also mandatory:**

- Critical/High findings must use IDs like `C-1`, `H-1`
- contradiction findings must quote multiple clauses as `[A]`, `[B]`, etc.
- each finding must include `원문 근거`, backend consequence, and a concrete document-fix recommendation
- line numbers are helpful when available, but section references are mandatory
- the `## 요약` section must fill `한 줄 결론`, top-priority bullets, and decision-needed bullets instead of leaving them generic
- Critical/High/Medium findings must keep the `한눈에 보기` block and fill its short impact summary with concrete wording

**Invalid output examples (must rewrite before save):**

- custom sections like `## 1. 개요`, `## 상세 분석 결과`, `## 결론`
- severity summaries written only as bullets when the template expects the template table/sections
- reports that discuss late sections in summary text but contain no concrete 8.x / 9.x / 11.x evidence in findings or explicit empty-state notes
- reports that skip the summary quick-scan fields (`한 줄 결론`, top-priority bullets, decision-needed bullets)
- reports that replace the `한눈에 보기` block with long prose before the reader can identify the finding impact

The report must:

- stay focused on the planning document
- explain backend consequences in easy Korean
- explicitly cover database scalability, lifecycle integrity, and change-risk when relevant
- separate defects from optional improvements while keeping empty sections explicit with `0건`, `해당 없음`, or equivalent
- keep **all severities**, including LOW and INFO, within backend/system-risk scope rather than UX polish or generic writing feedback
- keep every distinct backend-relevant finding in the final report, even for very long documents; brevity may shorten wording, but it must not drop issues

Even when the document is short or findings are few, preserve the template's top-level sections rather than collapsing them into a shorter custom format.

For long documents, do not solve length pressure by reporting only a subset such as "top N findings". Instead, keep the full finding set and control verbosity inside sections: full prose for Critical/High, concise prose or tables for Medium/Low/Info, while preserving all distinct issues.

Always keep the `규칙 간 충돌 검사 결과` section: if relevant rules exist, include the inventory and interaction-type summary; if not, explicitly write `해당 없음` or an equivalent empty-state note.

## Pre-save self-check (mandatory)

1. Did I preserve the template heading names exactly?
2. Did I keep empty sections explicit instead of silently dropping them?
3. Did I check the full source document, including late sections and unresolved-items sections?
4. If the source doc includes admin/account/invitation/notice/audit sections, did I explicitly analyze them or consciously record that they produced no findings?
5. Does every finding include verbatim `원문 근거`?
6. Did I produce at least one concrete citation from late sections (e.g. 8.x/9.x/11.x) when such sections exist and are relevant?
7. If I found no issue in notice/content or audit/internal-account sections, did I explicitly say they were reviewed and why no backend-risk finding was raised?
8. Did I fill the `### 섹션별 검토 메모` table so that late-section coverage is visible in the report itself?
9. Did I fill the `### 분석 깊이 체크` table with actual pass results and finding references rather than leaving seed TODOs?
10. If this was a long document, did I keep a section-by-section ledger while reviewing and confirm that no backend-relevant findings were dropped for brevity?
11. Did I fill the `### 엔티티 × 동작 대칭 매트릭스` with all identified entities and mark each cell as ✓/△/?, and feed asymmetric gaps into findings?
12. Did I fill every row in the `### 완료 게이트 체크리스트` with ✅ or ❌ status?
13. Did I fill the `## 더 나은 방향 제안` section with concrete macro-level proposals, or explicitly state that no macro-level proposals are needed?
14. Did I fill the `축별 커버리지` table with all 7 axes (A1-A7) and finding references or explicit no-finding reasons?

## Post-save validation (mandatory)

After writing the report file, run:

```bash
SR=$(for d in "${CLAUDE_PLUGIN_ROOT:-}/skills/spec-review" .claude/skills/spec-review .codex/skills/spec-review; do [ -d "$d/scripts" ] && echo "$d" && break; done)
python3.13 "$SR/scripts/validate_report.py" <report-path> --source-doc "<document-path>"
```

`$SR` is this skill's own directory: the plugin cache when installed as a plugin, `.claude/skills/spec-review` when copied into the project, `.codex/skills/spec-review` under Codex.

Rules:

- If validation fails, rewrite the report and run the validator again.
- Do not present the report as complete until the validator passes.
- This validator checks the template skeleton only; you must still manually verify that late-section evidence and finding quality are adequate.
- The validator also fails unresolved placeholders and unfilled section-review notes. Do not leave template or TODO markers behind.
- When `--source-doc` is provided, the validator also checks section coverage rows against the real source-document headings and verifies quoted evidence verbatim where possible.
