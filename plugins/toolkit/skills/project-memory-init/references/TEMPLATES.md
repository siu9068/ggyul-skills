# File templates

Fill the `<...>` placeholders from the Step 2 survey. Everything not in angle
brackets is the contract every future agent reads — keep it intact so the
convention means the same thing across repositories.

Two exceptions to "keep it intact", both from SKILL.md's three-kinds rule:

- **Area names are placeholders too.** `docs/spec/`, `docs/arch/`, `docs/test/`
  are defaults. If the repo already calls them `docs/specs/` or
  `docs/architecture/`, use the repo's names throughout. The rule text around
  them is what stays fixed.
- **Lines that assert a fact about the repo get verified first.** "Ignored by
  git" and the `Committed` column are claims, not prose. Probe them (see
  SKILL.md Step 3) and correct the line if the probe disagrees.
- **Prose goes in the language the target repo's docs are written in** — every
  file here, not just the human-facing ones. Judge it from the repo's own README
  and `docs/`, never from the language the request happened to arrive in. The
  structure, headings, and the fixed tokens agents parse (`## Impact`, the five
  item names, `[DONE:n]`, path names) stay exactly as written regardless.
  Measured: on a Korean-docs repo asked in English, the templates carrying this
  instruction came out Korean and the ones without it came out English, leaving
  one repo with Korean commands and an English rules file. Half a scaffold in the
  reader's language is worse than either whole.

Contents:

- [AGENTS.md](#agentsmd) — the canonical rules file
- [CLAUDE.md and CODEX.md](#claudemd-and-codexmd) — thin entrypoints
- [.gitignore entries](#gitignore-entries)
- [docs/README.md](#docsreadmemd) — the routing table
- [docs area indexes](#docs-area-indexes) — spec, arch, test
- [docs/arch/IMPACT_MAP.md](#docsarchimpact_mapmd) — change-impact routing table
- [docs/plan/README.md](#docsplanreadmemd)
- [docs/archive/README.md](#docsarchivereadmemd)

The Claude Code layer's templates — `/task`, `/task-done`, and the human-facing
guide — live in [CLAUDE_CODE_TEMPLATES.md](CLAUDE_CODE_TEMPLATES.md). The preamble
rules above, the language rule included, apply there too.

---

## AGENTS.md

```markdown
# AGENTS.md

Canonical instructions for AI coding agents working in this repository.

## Project

- Name: <project name>
- Purpose: <one or two sentences: what this project is and what it is for>
- Primary stack: <languages, frameworks, runtimes>

## Working Rules

- Read existing code and docs before changing behavior.
- Keep changes scoped to the user's request.
- Preserve user edits and unrelated dirty worktree changes.
- Prefer existing local patterns over introducing new abstractions.
- Update docs when behavior, architecture, or test strategy changes.
- Write plans to `docs/plan/<task-slug>/README.md` before mutating source.
- Run the Change Impact checklist before calling a source change done.
- Record behavioral claims about the runtime (routing precedence, transaction
  semantics, ORM behavior) together with how they were verified; mark the rest
  `(unverified)`. An unverified rule stated with authority reads as a fact and
  turns reviewers into false-positive generators.

## Commands

<Only commands that actually exist in this repo. Verify each one is defined in
the manifest, Makefile, or CI config before recording it. If none exist, say so
plainly instead of guessing.>

```bash
# install / setup
<command>

# build
<command>

# test
<command>

# lint / typecheck
<command>
```

Drop any slot this repo has no command for — an empty slot reads as an unfinished
fill-in. The install slot is often the only one an input-only manifest
(`requirements.txt`, `go.mod`, `Gemfile`) supports, and it is the command a fresh
agent needs first.

## Documentation Map

- `docs/spec/`: product behavior, API contracts, user-facing requirements.
- `docs/arch/`: architecture decisions, code conventions, module boundaries,
  data flow, integration boundaries, migration design. `IMPACT_MAP.md` here is
  the change-impact routing table the Change Impact checklist reads.
- `docs/test/`: test strategy, regression cases, manual verification notes.
- `docs/plan/`: local active implementation plans, one kebab-case directory per
  task (`docs/plan/<task-slug>/`), task overview in that directory's
  `README.md`. Ignored by git.
- `docs/archive/`: completed plans and historical notes. Completed task
  directories move to `docs/archive/plan/<task-slug>/`. Ignored by git.

### Naming and indexing

- Directories under `docs/` use kebab-case; markdown file names use
  UPPER_SNAKE_CASE. `README.md` is the only exception and is always the
  entrypoint.
- File names are context signals for agents: name by domain, API path, screen,
  or policy. Avoid sequence names like `API_1.md` — they carry no information
  about what is inside.
- Keep individual files roughly under 200 lines and 10,000 characters. Split
  larger docs into focused UPPER_SNAKE_CASE files with `README.md` as the index.
- Start small: one focused file per domain. When a domain grows across several
  docs, promote it to `docs/<area>/<domain>/README.md` plus supporting files in
  that directory.
- Every docs subdirectory `README.md` is the local table of contents: list the
  important files and task directories with status and a one-line purpose each.
- When adding, renaming, splitting, moving, or archiving a doc, update the
  nearest relevant `README.md` index in the same change.

## Task Workflow

```text
load memory → plan in docs/plan → impact scan → execute + verify → archive → reuse
```

1. **Load** — read this file, then the relevant `README.md` indexes, then only
   the spec/arch/test/plan docs the task actually needs.
2. **Plan** — write intent to `docs/plan/<task-slug>/README.md` before mutating
   source. Planning is exploration plus plan-file edits; execution starts only
   from the written plan.
3. **Impact scan** — for each target file, run the Change Impact checklist
   below and record the result under `## Impact` in the plan file, before and
   after the edit (the before pass finds what to watch; the after pass proves
   it was watched).
4. **Execute + verify** — follow the plan steps, mark completed steps
   `[DONE:n]`, verify against the standards in `docs/test/`.
5. **Archive** — move the completed task directory to
   `docs/archive/plan/<task-slug>/` and update the archive index.

A plan file holds: scope, target files, risks, the impact set, verification
method, and executable numbered steps. Supporting notes go in sibling
UPPER_SNAKE_CASE files in the same task directory.

## Change Impact

An edit is not done when the edited file compiles. Walk this list mechanically
for every changed file — it is a list precisely because "remember to think
about side effects" does not survive a long session:

1. **Tests** — the sibling test by this repo's convention (<fill in: e.g.
   `foo.ts` ↔ `foo.spec.ts`, or a mirrored `tests/` tree>); if none exists,
   the nearest suite that imports the file.
2. **Specs / contracts** — `docs/spec/` entries naming the touched API path,
   screen, or domain.
3. **Docs** — indexes and docs that reference the file or its domain; update
   them in the same change (the indexing rule above).
4. **Commands** — the narrowest verify command that covers the change
   (<fill in: the change-scoped command, e.g. an affected/filter variant>),
   then the full gate before hand-off.
5. **Neighbors** — direct importers of the changed symbol (grep it), plus the
   couplings listed for this area in `docs/arch/IMPACT_MAP.md`.

Record what was checked under `## Impact` in the task's plan file — "nothing
found" is a result worth recording; silence is indistinguishable from "never
looked". Use the fixed five-item, line-extractable shape in
`docs/plan/README.md`: the Tests bullet immediately follows the heading, with no
blank line before or between the five items. When a change reveals a coupling
the impact map does not list, add that row in the same change.

## Compaction Guidance

When a long session must be summarized, preserve: user decisions and
constraints; the active plan's slug, path, and status; touched plan and archive
files; relevant spec/arch/test context; implementation decisions; verification
results; unresolved risks and next steps; `[DONE:n]` markers.

Omit: repeated tool output, stale alternatives that were rejected, generic
chatter, and unrelated archive detail.

## Agent-Specific Entrypoints

- `CLAUDE.md` imports this file with `@AGENTS.md`.
- `CODEX.md` points here.

Keep long-lived instructions in this file so agent-specific files do not drift.
```

### `## Commands` — the no-commands-exist variant

When the survey finds nothing declared — no manifest scripts, no `Makefile`, no
CI config, no task runner — use this shape instead. **Never write an empty fence
or a slot with no command under it**: that reads as an unfinished fill-in, while
prose reads as a finding. A fence holding a real command is fine and preferred —
commands belong in the notation commands are written in, so they stay
copy-pasteable and greppable.

````markdown
## Commands

No build, test, or lint command is declared in this repository. Checked:
<manifest and its script block, Makefile, CI workflow files — name what you
actually looked at>. Record real commands here as soon as they exist; an agent
should never have to guess them.

<Manifest> does imply its one install command:

```bash
# install / setup
pip install -r requirements.txt
```
````

Drop that fence — and the sentence above it — only if the repo has no dependency
manifest at all. If it has one, the install command is not a guess.

Keep the opening claim as narrow as what you actually checked. "No automated
verification is configured" asserts more than a look at three file locations can
support; "no build, test, or lint command is declared" is the finding.

Say the same thing in the Step 5 report, so the user knows it is a finding about
their repo and not a section you skipped.

---

## CLAUDE.md and CODEX.md

These stay thin on purpose. Every rule that lives in an agent-specific file is a
rule that can silently diverge from the others.

`CLAUDE.md` carries one exception: the slash commands. They are a Claude Code
mechanism, so they cannot go in `AGENTS.md` without putting a rule in the
portable contract that Codex has no way to act on. Two pointer lines are not a
rule and duplicate nothing — every rule they touch still lives in one place.

Write those two lines **only when Step 4 actually installed the commands.** If
Step 4 was skipped on its runtime gate, `CLAUDE.md` is the `@AGENTS.md` import and
nothing else: a pointer to a command that was never written is a false claim in the
one file a later Claude Code session reads first.

`CLAUDE.md`:

```markdown
# CLAUDE.md

@AGENTS.md

Claude Code: `/task <slug>` opens a task (plan file + impact scan),
`/task-done <slug>` closes it (verify, archive, indexes). See
`project-memory-guide.md`.
```

`CODEX.md`:

```markdown
# CODEX.md

Canonical agent instructions for this repository live in `AGENTS.md`. Read that
file first.
```

If either file already exists, append only the missing import or pointer line.
Do not restructure content someone else wrote.

---

## .gitignore entries

`docs/plan/` and `docs/archive/` hold local working state — active intent and
personal history — so they stay out of version control. Append only what is not
already covered by an existing pattern:

```gitignore
# local project memory (active plans and archived history)
docs/plan/
docs/archive/
```

Keep each area's `README.md` tracked if the project wants the index shared;
negate with `!docs/plan/README.md` only when the user asks for it. The default
above is fully local.

---

## docs/README.md

```markdown
# Documentation

Project memory for humans and AI coding agents. `AGENTS.md` at the repo root is
the canonical rules file; this directory holds the durable knowledge those rules
point to.

## Areas

| Area | Holds | Committed |
| --- | --- | --- |
| [spec/](spec/README.md) | product behavior, API contracts, user-facing requirements | yes |
| [arch/](arch/README.md) | architecture decisions, conventions, boundaries, rationale | yes |
| [test/](test/README.md) | test strategy, regression cases, verification records | yes |
| `plan/` | active task plans — created locally, not committed | no (local) |
| `archive/` | completed plans and historical notes — created locally, not committed | no (local) |

## Rules

- Directories use kebab-case; markdown file names use UPPER_SNAKE_CASE.
  `README.md` is the only exception and is always the area index.
- Name files by domain, API path, screen, or policy — never by sequence
  (`API_1.md` tells a reader nothing).
- Keep files roughly under 200 lines and 10,000 characters; split larger docs
  into focused files with `README.md` as the index.
- Each area `README.md` is the local table of contents: files and task
  directories with status and a one-line purpose each.
- When adding, moving, splitting, or archiving a doc, update the nearest
  `README.md` index in the same change.
```

**The local rows are deliberately not links.** `docs/README.md` is committed, so a
link to `plan/README.md` is a dead link in every clone but the installer's — the row
is true, the link is what is false. Make them links only if a probe shows those
indexes are committed here.

The `Committed` column is a factual claim about this repo, as is "Local only —
this directory is git-ignored" in the `plan/` and `archive/` templates below.
Set them from the probes, re-run after this skill writes `.gitignore` — the claim
describes the state you leave behind. If the index is tracked while task bodies
are ignored, say that instead of picking one of the two extremes.

These are the places `git` can contradict the scaffold; they are not the only
factual claims it makes. The `## Project` Purpose and Primary stack lines are
claims the filesystem can contradict, and they get the same treatment.

---

## docs area indexes

Same shape for `spec/`, `arch/`, and `test/` — swap the purpose line and the
column header that fits the area.

`docs/spec/README.md`:

```markdown
# Spec

Product behavior, API contracts, and user-facing requirements.

| Document | Purpose |
| --- | --- |
| _(none yet)_ | |

Add a row whenever a document is added, renamed, or removed.
```

`docs/arch/README.md`:

```markdown
# Architecture

Architecture decisions, code conventions, module boundaries, data flow,
integration boundaries, and migration design — including the rationale, not just
the outcome.

| Document | Purpose |
| --- | --- |
| _(none yet)_ | |

Code conventions may start as a single `CODE_CONVENTIONS.md`. When they grow
across topics, promote to `conventions/README.md` as the index with supporting
UPPER_SNAKE_CASE files beside it.
```

`docs/test/README.md`:

```markdown
# Test

Test strategy, regression cases, and manual verification notes. The standards
here are what "verified" means for this project.

| Document | Purpose |
| --- | --- |
| _(none yet)_ | |
```

---

## docs/arch/IMPACT_MAP.md

The routing table the Change Impact checklist reads: touched code in an area →
the tests, specs, docs, verify command, and known couplings to check with it.
Add its row to `docs/arch/README.md` in the same change that creates it.

```markdown
# Impact Map

Change-impact routing: "I touched code in this area — what else must I check."
Consulted by the Change Impact checklist in `AGENTS.md`; maintained like any
index — touch a mapped area, update its row in the same change.

Every cell is evidence-backed: it records something observed (a naming
convention, a declared command, a doc that names the path, an import, git
co-change history), never a guess. A coupling you suspect but have not observed
goes in as `(suspected)` or not at all.

## Conventions

- Tests: <fill in: the observed convention, e.g. sibling `*.spec.ts` files>
- Change-scoped verify: <fill in: e.g. `npm run test -- --changed`> — falls
  back to the full gate in `AGENTS.md ## Commands` when scoping is unavailable.

## Areas

| Area (code roots) | Tests | Specs & docs | Known couplings (evidence) |
| --- | --- | --- | --- |
| _(seed from the Step 2 survey — one row per area that actually exists)_ | | | |

When a change reveals an unlisted coupling — an edit here broke something
there — add the row with what happened as evidence. That is how this map earns
trust: it accumulates verified couplings, not predicted ones.
```

**Seeding bar (bootstrap run).** Rows come only from what the survey observed:
the directory layout (areas), the test naming convention (verified against at
least one real pair), docs that name code paths, and — where git history is
deep enough — co-change pairs (`git log --name-only` aggregation). The
Couplings column starting near-empty is the correct outcome on day one; the map
is a ledger that accumulates evidence, not an up-front dependency graph. Do not
substitute an import-graph dump for it — imports are what the agent can grep
live (checklist item 5); the map exists for couplings grep cannot see (shared
DB state, event listeners, co-change pairs, cross-service contracts).

---

## docs/plan/README.md

```markdown
# Plans

Active implementation plans. One kebab-case directory per task
(`docs/plan/<task-slug>/`) with the task overview in that directory's
`README.md`, plus supporting UPPER_SNAKE_CASE files alongside it.

Local only — this directory is git-ignored.

## Active

| Task | Status | Purpose |
| --- | --- | --- |
| _(none yet)_ | | |

Status is one of `active`, `paused`, or `ready-to-archive`. Prefer pausing or
archiving stale work over accumulating a list of things nominally "active" —
a plan list that is mostly stale stops being read.

## Plan file contents

`docs/plan/<task-slug>/README.md` holds:

- **Scope** — what is in, and explicitly what is out
- **Target files** — the files expected to change
- **Risks** — what could break, and what is uncertain
- **Impact** — the Change Impact checklist result per target file: tests,
  specs, docs, commands, neighbors checked — including "nothing found"
- **Verification** — how this will be checked against `docs/test/` standards
- **Steps** — executable numbered steps, marked `[DONE:n]` as they complete

The Impact block has one fixed, line-extractable shape. Keep the first bullet
directly under the heading and keep all five items consecutive — no blank line
before or between them:

    ## Impact
    - Tests: <what was checked, or nothing found>
    - Specs: <what was checked, or nothing found>
    - Docs: <what was checked, or nothing found>
    - Commands: <what was checked, or nothing found>
    - Neighbors: <what was checked, or nothing found>

When a task finishes, move its directory to
`docs/archive/plan/<task-slug>/` and update both this index and the archive
index in the same change.
```

---

## docs/plan/project-memory-findings/README.md

Written only when the survey found something (SKILL.md Step 1). Skip the file
entirely otherwise — an empty findings file is noise a future agent has to read.

```markdown
# Project memory findings

Raised by the project-memory bootstrap. Nothing here was fixed automatically:
pre-existing content is never edited by that run. Each row is a correction someone
can approve or reject.

| Raised | Finding | Why it matters | Correction |
| --- | --- | --- | --- |
| <YYYY-MM-DD> | <what is wrong, with the file and line> | <what a future agent gets wrong because of it> | <the specific change> |

Delete a row once it is resolved. When the table is empty, delete this directory
and its row in `../README.md`.
```

The date is **per row**, not in the header, so the file accumulates across runs
instead of being a snapshot of the first one.

**Re-run rule.** A finding is identified by its *subject*, not its wording. On a
later run: add rows for subjects not already present; leave every existing row
byte-identical, including rows the user reworded; and never re-add a row the user
deleted — report that one as "previously raised, still true, you removed the row"
in the chat report only. If a row's subject is no longer true, say so in the report
and leave the row for the user to delete. That is the same never-fix-inherited-
content rule: once written, these rows are the user's content, not yours.

Add the row to the `## Active` table in `docs/plan/README.md` in the same change —
the naming-and-indexing rule this scaffold installs requires it, and skipping it
makes the run a counterexample to the rules it just wrote.

---

## docs/archive/README.md

```markdown
# Archive

Completed plans and historical notes. This is a map, not a reading list — the
index exists so a targeted lookup can find one document without loading the
whole history.

Local only — this directory is git-ignored.

## Completed plans

| Task | Completed | Outcome |
| --- | --- | --- |
| _(none yet)_ | | |

Completed task directories live at `archive/plan/<task-slug>/`. Temporary
reports and investigations go under `archive/report/<report-slug>/`.

Add a row when archiving. Keep the outcome to one line: what shipped, or why the
work stopped.
```
