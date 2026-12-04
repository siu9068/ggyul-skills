# Convention File Reference

Detailed guide for each AI SaaS convention file format. SKILL.md references this file when convention files are detected.

## Table of Contents

1. [AGENTS.md (OpenCode)](#agentsmd-opencode)
2. [CLAUDE.md (Claude Code)](#claudemd-claude-code)
3. [.cursorrules (Cursor)](#cursorrules-cursor)
4. [copilot-instructions.md (GitHub Copilot)](#copilot-instructionsmd-github-copilot)
5. [.windsurfrules (Windsurf)](#windsurfrules-windsurf)
6. [.clinerules (Cline/Roo Code)](#clinerules-cline-roo-code)
7. [Rule Extraction Strategy](#rule-extraction-strategy)

---

## AGENTS.md (OpenCode)

**Platform:** OpenCode (oh-my-opencode), Codex CLI
**Location:** Project root `AGENTS.md`, or nested `{dir}/AGENTS.md` for directory-scoped rules
**Format:** Standard Markdown

### Structure

```
# Section Title

## Sub-section
- Bullet rules
- Code examples in fenced blocks

### Sub-sub-section
| Table | Format | Rules |
```

### Characteristics
- Typically monolithic (single file, 200-600 lines)
- Korean + English mixed content common
- Heavy use of code blocks for pattern examples
- `#` hierarchy maps to rule categories
- Explicit forbidden patterns marked with "금지", "❌", "WRONG"
- Required patterns marked with "필수", "✅", "CORRECT"

### Rule Extraction

Parse top-to-bottom. For each `##` or `###` section:
1. Extract section title as rule category
2. Scan for code blocks — classify as forbidden/required by surrounding keywords
3. Extract table rows as structured rules
4. Extract bullet points with imperative verbs as semantic rules

---

## CLAUDE.md (Claude Code)

**Platform:** Claude Code (Anthropic)
**Location:** Project root `CLAUDE.md`, or `~/.claude/CLAUDE.md` for global
**Format:** Markdown with `@reference` directives

### Structure

Two forms:

**Form A — Monolithic:**
```markdown
# Project Guidelines
Rules written directly in file...
```

**Form B — Entry Point (References):**
```markdown
# Entry Point
@COMMANDS.md
@FLAGS.md
@RULES.md
```

### Characteristics
- May use `@filename` to reference sibling files — follow 1 level deep
- Supports `!command` dynamic context injection (ignore these during audit)
- Global (`~/.claude/CLAUDE.md`) + project-local rules merge
- Generally shorter than AGENTS.md when using references

### Rule Extraction

1. Read CLAUDE.md
2. If `@filename` references found, read each referenced file
3. Combine all content, then extract rules same as AGENTS.md

---

## .cursorrules (Cursor)

**Platform:** Cursor IDE
**Location:** Project root `.cursorrules`
**Format:** Plain text or Markdown (no strict schema)

### Structure

```
You are an expert in TypeScript, React...

Key Principles:
- Write concise code
- Use functional patterns

Naming Conventions:
- camelCase for variables
- PascalCase for components
```

### Characteristics
- Freeform text — no required structure
- Often starts with persona/role definition ("You are an expert in...")
- Sections separated by headers or blank lines
- No code block conventions — rules are inline text
- Typically English-only

### Rule Extraction

1. Skip persona/role preamble (first paragraph if starts with "You are")
2. Find sections by capitalized headers or `##` markers
3. Extract bullet points as rules
4. Code blocks (if any) follow same forbidden/required classification

---

## copilot-instructions.md (GitHub Copilot)

**Platform:** GitHub Copilot
**Location:** `.github/copilot-instructions.md` (main), `.github/instructions/*.instructions.md` (distributed)
**Format:** Markdown with optional YAML frontmatter

### Structure

**Main file:**
```markdown
# Project Instructions
General coding guidelines...
```

**Distributed files (`.github/instructions/`):**
```markdown
---
applyTo: "**/*.ts"
---
# TypeScript-specific rules
```

### Characteristics
- Supports `applyTo` frontmatter glob for file-scoped rules
- Distributed model: multiple small files per concern
- Each `.instructions.md` file is self-contained
- Designed for file-type-specific rules

### Rule Extraction

1. Read main `copilot-instructions.md`
2. Glob `.github/instructions/*.instructions.md`
3. For each distributed file:
   - Parse `applyTo` frontmatter to determine target file scope
   - Extract rules (apply only to matching files during audit)
4. Merge all rules, respecting file scope

---

## .windsurfrules (Windsurf)

**Platform:** Windsurf (Codeium)
**Location:** Project root `.windsurfrules`
**Format:** Plain text or Markdown

### Structure

Similar to `.cursorrules`:
```
Project conventions:
- Use TypeScript strict mode
- Follow REST naming conventions

File structure:
src/
  components/
  utils/
```

### Characteristics
- Very similar format to `.cursorrules`
- No formal schema
- Typically shorter
- May include directory structure diagrams

### Rule Extraction

Same strategy as `.cursorrules`.

---

## .clinerules (Cline/Roo Code)

**Platform:** Cline / Roo Code (VS Code extension)
**Location:** Project root `.clinerules` or `.clinerules/` directory
**Format:** Markdown or plain text

### Structure

**Single file:**
```
# Project Rules
- TypeScript strict mode
- Test coverage > 80%
```

**Directory mode (`.clinerules/`):**
```
.clinerules/
├── general.md
├── typescript.md
└── testing.md
```

### Characteristics
- Supports both single file and directory-based rules
- Directory mode splits rules by concern
- No special syntax — standard markdown

### Rule Extraction

1. Check if `.clinerules` is file or directory
2. If directory, read all `.md` files inside
3. Extract rules same as AGENTS.md

---

## Rule Extraction Strategy

### Keyword Detection (All Formats)

**Forbidden indicators:**
```
금지, 사용 금지, 사용하지 않, 하지 말, 하지 않
Never, Do not, Don't, Forbidden, Prohibited, Avoid
NOT, WRONG, BAD, ❌, 🚫
```

**Required indicators:**
```
필수, 반드시, 항상, 사용한다, 해야 한다
Must, Always, Required, Mandatory, Should
CORRECT, RIGHT, GOOD, ✅, ✓
```

### Code Block Classification

When a code block appears near indicator keywords (within 3 lines above):

```
[indicator keyword line]      ← Look for keyword here
[optional blank line]
```[language]                  ← This block inherits the classification
code...
```
```

### Pattern to Grep/AST-grep Conversion

| Convention Pattern | Grep Command | AST-grep Pattern |
|---|---|---|
| `Object.assign(new X(), ...)` | `grep -rn 'Object.assign'` | `Object.assign(new $CLASS(), $ARGS)` |
| `as any` | `grep -rn 'as any'` | `$EXPR as any` |
| `@ts-ignore` | `grep -rn '@ts-ignore'` | N/A (comment-based) |
| `catch(e) {}` | `grep -rn 'catch.*{}'` | `try { $$$ } catch($E) { }` |
| `plainToInstance` in service | `grep -rn 'plainToInstance' apps/*/services/` | `plainToInstance($ARGS)` (scoped to service files) |

### Priority Order

When multiple convention files exist in the same project:

1. **Most specific wins**: File-scoped rules (Copilot `applyTo`) override general rules
2. **Project-local over global**: `./CLAUDE.md` overrides `~/.claude/CLAUDE.md`
3. **No cross-platform merging**: If both AGENTS.md and CLAUDE.md exist, audit against each separately and label violations by source
