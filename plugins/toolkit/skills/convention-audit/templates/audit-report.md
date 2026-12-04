# Convention Audit Report Template

Use this template to generate the audit report in Step 5 and re-verification results in Step 6.

---

## Main Report

```markdown
# Convention Audit Report

**Project:** [name]
**Date:** [YYYY-MM-DD]
**Convention Source:** [file names]
**Scan Scope:** [changed files / full directory / both]
**Total Files Scanned:** [N]

## Summary

| Severity | Count | Auto-fixable |
|----------|-------|-------------|
| CRITICAL | N     | N           |
| HIGH     | N     | N           |
| MEDIUM   | N     | N           |
| LOW      | N     | N           |

## Violations

### [V-1] [Rule Title] — CRITICAL
- **Rule:** [convention section] > [rule description]
- **File(s):** `path/to/file.ts:42`
- **Found:**
  ```typescript
  // 위반 코드
  ```
- **Expected:**
  ```typescript
  // 올바른 코드
  ```
- **Auto-fixable:** Yes/No

### [V-2] ...

## Skipped Rules
| Rule | Reason |
|------|--------|
| [rule text] | Too abstract to verify automatically |

## Convention Coverage
| Category | Total Rules | Checked | Violations | Pass Rate |
|----------|------------|---------|-----------|-----------|
| Pattern  | N          | N       | N         | N%        |
| Structural | N        | N       | N         | N%        |
| Semantic | N          | N       | N         | N%        |
| Skipped  | N          | -       | -         | -         |
```

---

## Severity Classification

| Severity | Criteria |
|----------|----------|
| **CRITICAL** | Forbidden pattern found in code (explicit ❌ or "금지" rule violated) |
| **HIGH** | Required pattern missing where mandatory (explicit ✅ or "필수" rule) |
| **MEDIUM** | Structural convention mismatch (directory, naming, organization) |
| **LOW** | Semantic rule potential violation (LLM-assessed, may be false positive) |

Deduplicate: Same pattern across files = 1 violation with file list.

---

## Re-verification Results (Step 6)

After fixes applied, re-run validation ONLY on fixed files:

```markdown
## Re-verification Results

| Violation | Before | After |
|-----------|--------|-------|
| [V-1]     | FAIL   | PASS  |
| [V-3]     | FAIL   | PASS  |
| [V-5]     | FAIL   | FAIL (manual fix needed) |

**Fixed:** X/Y violations resolved.
```

If residual violations remain, list them with manual fix guidance.
