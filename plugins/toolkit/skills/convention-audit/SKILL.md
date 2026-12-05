---
name: convention-audit
description: >-
  Audits code against convention files (AGENTS.md, CLAUDE.md, .cursorrules) and auto-fixes
  violations with approval: 'convention audit'. Audits codebase against project convention files
  (AGENTS.md, CLAUDE.md, .cursorrules, copilot-instructions.md, .windsurfrules, .clinerules) and
  auto-fixes violations with user approval. Detects convention files automatically or accepts
  manual paths. Supports changed-files-only or full-directory scan. Use when user says 'convention
  audit', 'convention check', 'convention fix', '컨벤션 감사', '컨벤션 검사', '규칙 준수 확인', 'code convention',
  'coding standards check'.
---

Convention file detection. Claude Code executes the three `!ls` lines below at load time and
the results land here; other runtimes leave them as literal text, which means nothing has been
detected yet and Step 1 has to run them.
!ls AGENTS.md CLAUDE.md .cursorrules .windsurfrules .clinerules 2>/dev/null
!ls .github/copilot-instructions.md 2>/dev/null
!ls .github/instructions/*.instructions.md 2>/dev/null

# Convention Audit

Audit codebase against AI convention files, report violations, and fix with user approval.

## Overview

1. Detect convention files (auto or manual)
2. Determine scan scope (changed files or full directory)
3. Extract rules from convention files
4. Validate code against rules
5. Report violations with severity
6. User approval → auto-fix → re-verify

## Step 1: Detect Convention Files

Ask the user with the host's question tool (`question` in OpenCode, AskUserQuestion in Claude Code;
a plain numbered question if the runtime has neither). Interactive means a human is there to answer,
not that a particular tool exists.

**Question 1 — Detection Mode:**
- **자동 감지**: Scan project root for known convention files
- **수동 지정**: User provides file path(s)

### Auto-Detection

Search project root (and common subdirectories) for these files in order. For full file format details, see [convention-files.md](references/convention-files.md).

| Priority | File | Platform |
|----------|------|----------|
| 1 | `AGENTS.md` | OpenCode, Codex CLI |
| 2 | `CLAUDE.md` | Claude Code |
| 3 | `.cursorrules` | Cursor |
| 4 | `.github/copilot-instructions.md` | GitHub Copilot |
| 5 | `.github/instructions/*.instructions.md` | GitHub Copilot (distributed) |
| 6 | `.windsurfrules` | Windsurf |
| 7 | `.clinerules` | Cline/Roo Code |

If the block at the top of this file shows real `ls` output, use it. If it shows the `!ls` lines
themselves, or the output is empty, nothing was injected: run the detection yourself.

```bash
ls AGENTS.md CLAUDE.md .cursorrules .windsurfrules .clinerules 2>/dev/null
ls .github/copilot-instructions.md 2>/dev/null
ls .github/instructions/*.instructions.md 2>/dev/null
```

Display found files to user. If none found, ask for manual path.

### Manual Mode

Accept one or more file paths from the user. Validate each file exists before proceeding.

## Step 2: Determine Scan Scope

Ask the user with `question` tool:

**Question 2 — Scan Scope:**
- **변경된 파일만 (git diff)**: Audit only files changed since base branch
- **특정 디렉토리 전체 스캔**: Audit all files in a given directory
- **둘 다**: Changed files first, then full scan

### Changed Files Mode

```bash
# 기본: main 브랜치 대비 변경 파일
git diff --name-only main...HEAD -- '*.ts' '*.tsx' '*.js' '*.jsx' '*.py' '*.go' '*.rs'

# 스테이징된 파일 포함
git diff --name-only --cached -- '*.ts' '*.tsx' '*.js' '*.jsx' '*.py' '*.go' '*.rs'

# Uncommitted 변경 포함
git diff --name-only -- '*.ts' '*.tsx' '*.js' '*.jsx' '*.py' '*.go' '*.rs'
```

If no base branch found, fall back to `git diff --name-only HEAD` or ask user.

### Full Directory Mode

Ask user for target directory (default: `src/` or `apps/`). Exclude: `node_modules/`, `dist/`, `build/`, `.git/`, `*.spec.ts`, `*.test.ts`.

## Step 3: Extract Rules

Read each convention file and extract auditable rules into 4 categories:

### 3A. Pattern Rules (Automated — Grep/AST-grep)

Extract rules that contain explicit code patterns:

**Forbidden Patterns** — Code blocks preceded by keywords:
- "금지", "사용 금지", "사용하지 않", "Never", "Do not", "Forbidden", "❌", "WRONG"

**Required Patterns** — Code blocks preceded by keywords:
- "필수", "반드시", "항상", "Must", "Always", "Required", "✅", "CORRECT"

For each pattern rule, extract:
1. The code pattern (from code block)
2. The rule description (from surrounding text)
3. The section it belongs to (from nearest header)

### 3B. Structural Rules (Automated — Glob/Read)

Rules about file/directory organization:
- Directory structure requirements
- File naming conventions
- Module organization patterns

### 3C. Semantic Rules (LLM Analysis)

Rules expressed in natural language that require code comprehension:
- Architecture constraints ("Service는 DTO 변환을 직접 하지 말고...")
- Design principles ("Domain → Infrastructure 의존 금지")
- Behavioral requirements ("삭제는 204 No Content")

### 3D. Unchecked Rules (Skip)

Rules too abstract or subjective to verify:
- "명확한 변수/함수명 사용"
- "완전하고 동작하는 코드 제공"

Log skipped rules in report for transparency.

## Step 4: Validate Code

Execute validation in order of automation reliability:

### 4A. Automated Pattern Validation

For each forbidden pattern:

```bash
# Grep으로 금지 패턴 탐색
grep -rn "PATTERN" TARGET_FILES
```

```bash
# AST-grep으로 구조적 패턴 탐색 (더 정확)
sg --pattern "PATTERN" --lang typescript TARGET_DIR
```

For each required pattern, verify presence in relevant files.

### 4B. Structural Validation

```bash
# 디렉토리 구조 확인
ls -d EXPECTED_DIR 2>/dev/null || echo "MISSING: EXPECTED_DIR"
```

Verify file naming, barrel exports (`index.ts`), and module organization.

### 4C. Semantic Validation

For each semantic rule:
1. Read target files relevant to the rule's section
2. Analyze code against the natural language rule
3. Record violations with specific file:line references

**Limit**: Analyze max 20 files per semantic rule to avoid token explosion. Prioritize changed files.

## Step 5: Generate Report

Generate a report following [templates/audit-report.md](templates/audit-report.md).

**Required variables:** project name, date, convention source files, scan scope, total files scanned, violations by severity (with found/expected code pairs), skipped rules with reasons, convention coverage stats by category.

Deduplicate: Same pattern across files = 1 violation with file list.

## Step 6: Fix Violations

Present report to user, then ask with `question` tool:

**Question 3 — Fix Option:**
- **전체 수정**: Apply all auto-fixable violations
- **개별 수정**: Review each fix one by one
- **건너뛰기**: No changes, report only

### Fix Execution

For each auto-fixable violation:
1. Read the target file
2. Apply the fix (Edit tool)
3. Run `lsp_diagnostics` on changed file
4. Log result

**Non-auto-fixable violations**: Provide detailed guidance for manual fix.

### Post-Fix Re-verification

After fixes applied, re-run validation ONLY on fixed files. Use the re-verification template in [templates/audit-report.md](templates/audit-report.md).

If residual violations remain, list them with manual fix guidance.

## Rules

1. **Read convention files completely** before extracting rules — do not skim
2. **Never invent rules** not present in the convention file
3. **Mask secrets** found during scan as `***REDACTED***`
4. **Prioritize precision over recall** — false positives erode trust. When uncertain, classify as LOW
5. **Respect file scope** — only audit files matching the convention's target language/framework
6. **Pattern rules override semantic rules** — if a code block explicitly shows the pattern, use that over surrounding text interpretation
7. **Convention file encoding**: Always read as UTF-8
8. **Deduplication**: Same violation type across N files = 1 entry with N file paths
9. **Fix safety**: Run `lsp_diagnostics` after every fix. Revert if new errors introduced
10. **Never modify convention files** (AGENTS.md, CLAUDE.md, etc.) — audit target code only

## Error Recovery

| Failure | Action |
|---------|--------|
| No convention files found (auto-detect) | Ask user for manual path |
| Convention file is empty or unparseable | Report "0 rules extracted" and stop |
| Git not available (changed files mode) | Fall back to full directory scan |
| Too many violations (100+) | Show top 30 by severity, note total count |
| Fix introduces new LSP errors | Revert fix, mark as "manual fix needed" |
| Target files are binary/minified | Skip with note in report |
| Convention file references external files | Follow 1 level deep (e.g., CLAUDE.md → @COMMANDS.md) |
