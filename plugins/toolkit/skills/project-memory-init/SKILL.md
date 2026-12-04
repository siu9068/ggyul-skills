---
name: project-memory-init
description: >-
  Installs durable file-based project memory AND a change-impact convention into a repository, once —
  AGENTS.md as the canonical agent rules file, docs/ README indexes, a seeded IMPACT_MAP that routes
  "I touched this code — which specs, tests, docs, commands, and neighbors must I check", and the
  Claude Code hooks that enforce the plan-first + impact-check workflow. Use whenever someone wants
  agents to stop re-deriving project rules from chat history or missing side effects of edits —
  "AGENTS.md 세팅해줘", "set up project memory in this repo", "이 레포에 AGENTS.md랑 docs 구조 세팅해줘", "bootstrap
  the agent docs scaffold", "변경 영향 분석까지 되는 프로젝트 기억 세팅해줘", "install the plan-first docs/plan workflow
  and its hooks", "make this repo agent-friendly". Use it even when AGENTS.md is never named, and even
  when the request already spells out the directories. It runs once per repository — so not for
  ordinary feature or bug work in a repo that already has AGENTS.md, and not for generating a
  CLAUDE.md codebase summary.
---

# Project Memory Init

Install durable, file-based project memory into a repository so agents can find
rules, product truth, rationale, verification knowledge, current intent, and
historical outcomes without re-deriving them from chat history. The goal is context
*density*, not token reduction — savings are a side effect.

The scaffold serves four flows, and every file it writes belongs to one of them:
**initialize** (this run), **load only what the task needs** (the indexes route
reads), **record intent and outcomes** (plan → archive), and **analyze change
impact** (when code changes, the map and workflow name what else to check —
tests, specs, docs, commands, neighboring sources). Memory without the fourth
flow answers "where is X"; the fourth answers "I touched X — what breaks".

**This runs once per repository**, and nothing about it executes again afterward:
`CLAUDE.md` inlines `@AGENTS.md` at session start and the hooks fire on their own.
Asked to do *ordinary work* in a repo that already has `AGENTS.md`? Read
`AGENTS.md` and follow it; this skill is not what you want.

But **never exit early because the scaffold looks installed.** A re-run over a
conformant repo is a designed path — it changes nothing, and the survey is the only
thing that catches a stale index, a command that no longer exists, or a git claim
that stopped being true. Exiting is cheaper and skips exactly the value.

## What gets written

```text
AGENTS.md            # canonical agent rules: purpose, working rules, the project's own verify commands, docs map
CLAUDE.md            # thin entrypoint: "@AGENTS.md" + the two slash-command pointers
CODEX.md             # thin entrypoint: points to AGENTS.md
project-memory-guide.md  # the human-facing half: what to type. Points at AGENTS.md for every rule
docs/
  README.md          # docs rules + area map (the routing table)
  spec/README.md     # product behavior, contracts, user-facing requirements
  arch/README.md     # architecture decisions, conventions, boundaries, rationale
  arch/IMPACT_MAP.md # change-impact routing: code area → tests, specs, docs, verify command, couplings
  test/README.md     # test strategy, regression cases, verification records
  plan/README.md     # active task plans (git-ignored)
  archive/README.md  # completed work history map (git-ignored)
  plan/project-memory-findings/README.md   # only if the survey found anything (see Step 1)
.gitignore           # entries for docs/plan/ and docs/archive/
.claude/             # Claude Code only; Step 4 skips this whole block elsewhere
  settings.json      # SessionStart + UserPromptSubmit hooks
  hooks/drift-check.sh   # mechanical staleness check, run by SessionStart
  commands/task.md       # /task <slug> — scaffolds a conformant plan file and indexes it
  commands/task-done.md  # /task-done <slug> — after-pass, archive, both indexes
```

One canonical rules file. The agent-specific files stay deliberately thin so
instructions cannot drift apart between `CLAUDE.md`, `CODEX.md`, and whatever
entrypoint the next tool invents.

## Step 1 — Survey before writing anything

Everything downstream depends on knowing what is already there, because the
governing rule is **gap-fill, never overwrite**. A repo arriving here may have
nothing, may have a hand-written `AGENTS.md` someone cares about, or may already
follow this convention completely.

```bash
ls -a                                    # repo root: AGENTS.md, CLAUDE.md, CODEX.md, .gitignore, .claude/
ls -la AGENTS.md CLAUDE.md CODEX.md 2>/dev/null  # SYMLINKS? — a repo may already unify them as one file
ls docs/ 2>/dev/null                     # which areas exist — under which names
find docs -maxdepth 2 -name README.md 2>/dev/null   # which indexes exist
cat .claude/settings.json 2>/dev/null     # READ it — never assume absent; it must be merged into, not replaced
cat .gitignore 2>/dev/null                # READ it — a broad docs/** already covers the local layers

# Probe the paths you will CREATE, at index level AND body level. Ignore rules are
# per-path, and check-ignore calls a tracked path not-ignored — so probing a
# directory that already exists answers a different question. Per directory: the two
# readings agreeing means fully ignored or fully tracked; disagreeing means the
# hybrid shape (index committed for shared status, bodies local).
git check-ignore -v docs/spec/README.md docs/arch/README.md docs/test/README.md \
                    docs/plan/README.md docs/plan/PROBE/README.md \
                    docs/archive/README.md docs/archive/PROBE/README.md
git ls-files docs/plan docs/archive        # are the "local" layers already tracked?
ls docs/plan docs/archive/plan 2>/dev/null # do the index rows match real directories?
```

**With no `.gitignore` yet, that reading is provisional — do not write a git claim
from it.** It says *not ignored* for the paths this run is about to ignore. Write
`.gitignore`, re-probe, and let Step 3 set every git claim from the second reading.

Record, for each target path, whether it is **missing**, **present but
incomplete**, or **already correct**. That classification drives every write
below.

**Acceptance criterion for this whole skill**, stated exactly, because a vague
version of it is what lets churn in:

- conformant repo, no findings → **byte-identical.** Nothing written, a no-op
  reported.
- conformant repo, findings → the findings file and its one row in
  `docs/plan/README.md`. **Nothing else changes.**
- anything else → you are about to rewrite a file that is already correct. Stop.

On a clean-slate repo the criterion is unreachable by construction, since every
target is missing; it describes the *next* run over what you are about to write.

A run that classifies every target as already-correct is **survey-and-report only**.
Do not create a plan directory for it — the installed hook asks for a plan before
mutating source, and there is no source mutation here. Scaffold installation is not
project work either, so the same holds when targets do need writing.

### Findings — the one definition

This section is the whole rule. Steps 2, 3, and 5 refer to it and never restate
it; if you are adding a category, add it here.

A **finding** is anything you learn to be untrue, unreachable, or misleading —
whether it is in the scaffold or in the source. "Already correct" means
*structurally* correct, and the survey will turn up content that is present,
correctly shaped, and false. Common shapes, not a closed list:

- a `## Commands` section listing a script the manifest no longer defines, or a
  command that would fail today for a reason the agent did not cause
- a `docs/plan/README.md` row for a task whose directory does not exist, a task
  directory with no row, or a row detached from the table it belongs to
- a git claim that does not match the probes; indexes that will land ignored
  under a broad `docs/**` pattern
- an index that omits an area that exists
- a substantive project rule living in `CLAUDE.md`/`CODEX.md` instead of
  `AGENTS.md` — "Never commit directly to main" binds every agent but Codex reads
  `CODEX.md` → `AGENTS.md` and never sees it. Quote it, name which runtimes are
  blind to it, offer to move it into `## Working Rules`
- a `## Project` purpose the code does not support; a manifest that disagrees
  with the layout; a stub behind a README describing working behavior
- a doc that routes a question to a person instead of answering it — "ask the data
  team", "see Slack", an owner's name with no procedure. Name the area index that
  should hold the answer instead (run procedure → `docs/test/`)

**Never fix a finding in content you inherited.** Where it goes depends only on
who wrote the line — not on how serious it is. The test is "did I write this line
in this run?"

| The line is | Do |
| --- | --- |
| pre-existing | leave it exactly as it is. Never edit it. |
| authored by you in this run | annotate the finding in place, next to the fact it qualifies — but an annotation may only qualify a fact, never substitute for a structural fix you could have made correctly in the first place |

Then, for **every** finding either way, both of:

1. **Write it to `docs/plan/project-memory-findings/README.md`** — one row per
   finding: what is wrong, why it matters, the correction the user could make. Add
   it to the `## Active` table in `docs/plan/README.md`, because the rule you are
   installing says an index gets updated in the same change. Skip the file
   entirely when there are no findings.
2. **Summarize it in the Step 5 report**, so the user sees it now.

Two destinations because a finding has two audiences with different lifetimes: the
user, who needs it now and can act, and the next agent, who needs it in six months
and cannot ask. A chat report alone has the durability of the chat history this
skill exists to replace — worst on the gap-fill branch, where preservation means the
file itself can never carry the correction.

Note in your report that the findings file is **local-only** under the default
`.gitignore`, so it survives sessions but not clones; offer
`!docs/plan/project-memory-findings/` to anyone who wants it shared.

The common case is `## Commands` on a fresh install: record the invocations, then a
short prose note under the fence naming which cannot pass today and why. The next
agent runs `npm test`, gets a non-zero exit, and needs to know whether it broke
something or whether the command never passed.

## Step 2 — Learn the project

`AGENTS.md` is worthless if it is generic. Before writing it, find out:

- **Purpose** — what this project is, in one or two sentences. Check
  `README.md`, the package manifest description, the repo name.
- **Primary stack** — languages, frameworks, runtimes. Check manifests
  (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `Gemfile`) and the
  actual directory layout.
- **The project's own verify commands** — how *this* repo builds, tests, lints,
  and validates. Read the manifest's script block, `Makefile`, CI workflow
  files.
- **The impact-map seed** — the mechanical facts change-impact analysis runs on:
  the test naming convention (sibling `foo.spec.ts`? a mirrored `tests/` tree?),
  the narrowest change-scoped verify command if one is declared (`affected`,
  `--filter`, `--changed` variants), and which docs reference which code areas.
  Every seed fact carries its evidence (the file or convention it was read
  from); the template and evidence bar are in TEMPLATES.md → IMPACT_MAP.

That last one is load-bearing and easy to get wrong. **Record only commands that
actually exist in this repo.** Do not invent `npm test` because the project has
a `package.json`; check whether a `test` script is defined. Do not import
commands from the source concept or from other projects. An `AGENTS.md` listing
a command that fails is worse than one listing none — it teaches every future
agent a wrong fact, and they will run it.

The bar is **declared, not executed**: a command counts if it is defined in the
manifest, `Makefile`, or CI config. Do not install dependencies or run the
commands to prove they work — that is beyond what this skill should do to
someone's repo, and a fresh checkout often cannot run them anyway.

**Record the invocation, not the script body.** Both are equally "declared", but
only one is what a future agent types: write `npm run build`, with the underlying
`tsc -p tsconfig.json` as a trailing comment if worth knowing.

**A dependency declaration implies its install command.** Any manifest with a
single canonical installer implies it, whether or not the same file also declares
scripts: `requirements.txt` → `pip install -r requirements.txt`; `package.json`
with a lockfile → `npm ci`, without one → `npm install`. That is not invention —
it is the file's one unambiguous meaning, and usually the first command a fresh
agent needs. Keep "do not invent" pointed at *tasks* (`npm test`, `make lint`)
that nothing defines.

**Record the command, and raise a finding for any that an agent would run and get
a failure it did not cause.** Three shapes, and only the first is visible by
reading the manifest: it references something absent (`tsc -p tsconfig.json` with
no `tsconfig.json`); it has nothing to operate on (`vitest run` with zero test
files — everything it names is installed and it still fails); it needs a toolchain
or system library the repo never declares (a source-only Python package wanting a
compiler and headers, a native addon, a CGO build). The bar is the consequence —
an agent misled about how to verify its work — not the cause you noticed first.
Judge the repo as checked out, but "dependencies are not installed yet" is not a
finding.

Where the manifest and the actual layout disagree, describe what the project
*declares* about itself and raise the mismatch as a finding. Do not silently pick
whichever story you find more convincing.

If you genuinely cannot find verify commands, use the **no commands exist** variant
of `## Commands` in TEMPLATES.md rather than guessing into the template's fence.

## Step 3 — Write the docs scaffold

Read [references/TEMPLATES.md](references/TEMPLATES.md) for the content of
`AGENTS.md`, the thin entrypoints, and each `docs/**/README.md` index. Fill in
what you learned in Step 2.

**Judge presence at the heading level, not the word level.** A section, index
table, or pointer line counts as *present* if something already there does its
job — even if it is terser than the template or worded differently. In that case
leave it alone. Only a heading-level element that is entirely absent gets added.
This is what stops the skill from churning files: without it, "gap-fill" decays
into rewriting everyone's prose to match a template, and appending a second
pointer sentence next to the one that was already fine.

**Except for indexes, where completeness is the function.** A thin prose section
still communicates; an index missing three of five entries is broken — an agent
entering through `docs/README.md` cannot reach the areas it omits. Creating a
directory obliges indexing it, and adding a missing row is a gap-fill, not a
rewrite. Skip it and the run violates the rule it installs verbatim into
`AGENTS.md` ("update the nearest relevant `README.md` index in the same change").

### Template text comes in three kinds

The templates are not uniform text to be copied uniformly:

| Kind | Example | Rule |
| --- | --- | --- |
| **Rule / contract** | the Working Rules bullets, the naming and indexing rules | copy **verbatim** — a reworded rule is a different contract |
| **Name / path reference** | `docs/spec/`, `docs/arch/` in the Documentation Map | **adapt** to what this repo calls it |
| **Factual claim about state** | "Ignored by git", "Committed: yes", the `## Project` Purpose and Primary stack lines | **verify against the repo**, then copy, correct, or drop |

Matching the file's existing voice applies to headings and formatting around your
addition, never to the rule text inside it.

Names are a default; the contract is the routing — that one index leads an agent to
product behavior, rationale, and verification knowledge. If the repo already has
`docs/specs/` or `docs/architecture/`, that *is* the area: write the index there and
use that path in the Documentation Map. Never create a same-purpose sibling.

Factual claims get copied unverified because they read like prose rather than
assertions, and a false statement in the canonical rules file is worse than a
missing one. Git claims are the obvious members, not the whole set — the
`## Project` lines are claims the filesystem can contradict.

A consequence to accept on purpose: a section that exists but is thin reads as
present, and you leave it. The bootstrap installs the *structure* that makes density
accumulate; authoring the content is the ongoing work it exists to hold. Raise a
notably thin section as a finding — but only on the gap-fill path, since on a
from-scratch install everything is thin by construction (covered by the
fresh-`AGENTS.md` handoff in Step 5).

Gap-fill rules per path:

| Path | If missing | If present |
| --- | --- | --- |
| `AGENTS.md` | write the full template | add only the sections it lacks; leave existing sections and their wording alone, stale content included — raise it as a finding. Ordering: after gap-fill, template sections appear in **template order**, and custom sections keep their original relative order after them. Custom sections — a deployment runbook, a domain glossary — are never edited, split, or inserted into, but they do not pin their neighbours. Inside a section that *is* present, a **missing factual-claim line** (Primary stack, a verify command that exists and is unrecorded) is a gap-fill, not a rewrite: add the line, touch nothing else. |
| `CLAUDE.md` | write `@AGENTS.md` entrypoint | append only the `@AGENTS.md` import line if absent; do not restructure the file |
| `AGENTS.md` ↔ `CLAUDE.md` are one file (symlink, either direction) | — | the drift-cannot-happen property already holds by a different implementation. Add **no** import line — it would make the file import itself. Edit the real file, never the symlink name (editors may replace a symlink with a regular file). The template's `## Agent-Specific Entrypoints` sentences are factual claims — rewrite them to describe the symlink instead of copying the import wording. |
| `CODEX.md` | write the pointer | add a pointer only if none to `AGENTS.md` exists; different wording still counts |
| `docs/README.md` | write the area map | add the `## Areas` or `## Rules` heading only if that heading is absent — **and** add a row for any area that exists or that this run just created, leaving existing rows and their wording untouched |
| `docs/<area>/README.md` | write the index (note `plan/` and `archive/` have their own shapes in TEMPLATES.md) | leave alone; a real index beats a template. If it uses a different format than the template (bullets where the template has a table), **keep the existing format** and carry any required claim inline — never convert the file. Raise the divergence as a finding so the user can normalize it if they want. |
| `docs/arch/IMPACT_MAP.md` | seed it from the Step 2 evidence — rows only for what was actually observed (a naming convention, a declared command, a doc that names a path). Never pad it with guessed couplings; an empty Couplings column is correct on day one. | leave alone; add rows only for areas that exist and have no row, each with evidence. An existing map in another format or location (adopt the repo's name/path) is the map — reference it, do not duplicate it. |
| `docs/<area>/` under another name (`specs/`, `architecture/`) | adopt the repo's name: write the index there and use that path in the Documentation Map | leave alone |
| `.gitignore` | create with the two entries | append only entries not already covered (a broader `docs/**` already covers them) |

### What the Documentation Map may claim about git

Set this from the Step 1 probes, re-taken after `.gitignore` is written. Three
shapes are all common:

| Probe result | Write |
| --- | --- |
| task files and index both ignored | "Ignored by git." (the template default) |
| index and bodies both tracked | that they are committed — and raise a finding, since "local" is not what this repo does; only the user can decide whether to `git rm --cached` |
| index tracked, bodies ignored | that the index is shared while task directories stay local — the deliberate shape for a team that wants shared status with local detail |

Both of the template's ready-made sentences are wrong for the third shape, and
writing either one replaces a missing fact with a false one.

The same probe covers the other direction, easy to miss: under a broad `docs/**`
pattern the indexes you create for `spec/`, `arch/`, and `test/` land ignored and
invisible to teammates, while pre-existing docs stay visible because they are
already tracked — so the committed/local split `docs/README.md` states as fact is
false the moment you write it. Do not edit the ignore pattern; a deliberate
`docs/**` may be policy. Raise it as a finding with the negation lines that would
fix it (`!docs/spec/`, `!docs/spec/**`, …).

### `project-memory-guide.md` — the reader who is not an agent

Everything above is written for agents. Nothing in it tells a person what to
type, and `AGENTS.md` deliberately never mentions the slash commands, so a human
looking for the entry point finds the rules and no way in. Write the root
`project-memory-guide.md` from
[references/CLAUDE_CODE_TEMPLATES.md](references/CLAUDE_CODE_TEMPLATES.md).

Two constraints, and the second is the one that gets violated:

1. It is **committed**, unlike the plan and archive layers. Teammates are the
   audience.
2. It **restates no rules.** Every rule stays a pointer to `AGENTS.md`. A second
   document describing the same workflow is exactly the drift this whole scaffold
   is built to prevent — and a guide is the most tempting place to do it, because
   explaining the *why* next to the *what* reads as helpful. It is not: it creates
   a second source of truth that nobody remembers to update.

If a `project-memory-guide.md` already exists, leave it. Same rule as every other
file: report it and move on.

When appending to an existing `AGENTS.md`, match the file's existing heading
style and voice. The goal is a file that reads like one author wrote it, not a
template stapled onto someone's work.

## Step 4 — Install the Claude Code layer: hooks and `/task` (Claude Code only)

**Gate first: is this runtime Claude Code?** Hooks and `.claude/commands/` load
only there; the paragraph at the end of this step says why. Decide before writing
anything, mechanically:

```bash
echo "CLAUDECODE=${CLAUDECODE:-<unset>} AI_AGENT=${AI_AGENT:-<unset>}"
ls -d .codex 2>/dev/null                 # where Codex reads this repo's skills
```

`CLAUDECODE=1` is the signal, measured on Claude Code 2.1.266. Do **not** test
`CLAUDE_PLUGIN_ROOT`: it is unset in the Bash tool's environment even on Claude
Code, so gating on it skips this step on the one runtime that wants it.

Claude Code means `CLAUDECODE=1` **and** this session actually has the `Skill` and
`TodoWrite` tools. Anything else: **skip the whole step.** No
`settings.json` merge, no `drift-check.sh` copy, no `task.md`, no `task-done.md`.
Report it as skipped, naming the runtime, per Step 5. Also drop the two
slash-command pointer lines from `CLAUDE.md` (TEMPLATES.md marks them), since the
commands they name were never installed.

Emitting these files into a runtime that ignores them is worse than skipping: the
files sit there looking installed, and the report claims an enforced workflow that
nothing performs. Skipping costs nothing portable: `AGENTS.md` and the `docs/`
scaffold are the whole contract everywhere else.

Read [references/HOOKS.md](references/HOOKS.md) before touching
`.claude/settings.json`. It has the exact JSON shape, the merge procedure, the
validation command, and the handoff note you must deliver.

Five things in that file cause silent failures if skipped, so do not write
hooks from memory:

1. **Merge, never replace.** A malformed `settings.json` silently disables every
   setting in it — including settings that have nothing to do with you.
2. **The `UserPromptSubmit` context is capped at one line.** It pays tokens on
   every single turn.
3. **Newly created settings files start dormant.** The user must open `/hooks`
   once or restart. Without that sentence in your report, a correct install
   looks broken.
4. **The drift check is copied into the repo, not referenced from the skill.**
   `cp` the shipped `scripts/drift-check.sh` to `.claude/hooks/drift-check.sh` and
   `chmod +x` it. `settings.json` is committed, so a command pointing at
   `~/.claude/skills/...` runs on your machine and silently does nothing for
   everyone else. Do not write your own version of the script. Because it is
   vendored, a **re-run must diff the installed copy against the shipped one** and
   report a stale revision as a finding — HOOKS.md has the command and the reason
   it is not optional.
5. **The drift check is measured before it is wired.** One run against the real
   repo, sized; past the noise threshold the script stays installed but unwired,
   and the noise becomes a finding. HOOKS.md has the threshold and the command.

The maintenance rule in Working Rules is prose, and prose recall is exactly what
the hooks exist to compensate for — so accuracy gets a mechanical layer too, not
just plan-first. The check compares manifest scripts to recorded commands, index
rows to real directories, and git claims to probes. It never edits, always exits
0, and prints nothing when clean.

### The `/task` command

The hooks tell every agent to write a plan file first. Nothing so far produces
one. Copy the `.claude/commands/task.md` template from
[references/CLAUDE_CODE_TEMPLATES.md](references/CLAUDE_CODE_TEMPLATES.md) so `/task <slug>` scaffolds a
conformant plan file, runs the before-scan, and adds the index row.

Four things to get right:

1. **The file is named `task.md`.** `plan` collides with plan mode, the `Plan`
   subagent, and the `plan-*` review skills, so `/plan` resolves to something
   else and the user never finds this. `task` is the word `AGENTS.md` already
   uses for the unit — `docs/plan/<task-slug>/`.
2. **A pre-existing `.claude/commands/task.md` is never overwritten.** Same rule
   as every other file here: report it, leave it, move on. Read it first — if it
   already scaffolds plan files, there is nothing to add.
3. **Write it in the language the target repo's docs use.** The template text is
   English because this file is; a repo whose `AGENTS.md` is in another language
   gets the command in that language, or the one artifact an agent reads on every
   task is the one that does not match the project.
4. **It only writes the plan.** The command must not continue into source edits.
   A scaffolder that starts implementing defeats the approval step the plan-first
   rule exists to create.

### The `/task-done` command

`/task` opens a task and nothing closes one. The closing half is four mechanical
obligations that all land at the same moment and are spread across four
documents — the Impact after pass, an `IMPACT_MAP.md` row for any coupling the
work revealed, the move to `docs/archive/plan/`, and both indexes. Install
`.claude/commands/task-done.md` from
[references/CLAUDE_CODE_TEMPLATES.md](references/CLAUDE_CODE_TEMPLATES.md).

The asymmetry is worth seeing: forgetting the index half surfaces next session
when `drift-check.sh` runs, so it is annoying but recoverable. Forgetting the
after pass or the map row surfaces never. Those two are why this command carries
the verification step rather than trusting the plan's own checklist.

Same four rules as `/task`: repo's language, never overwrite an existing file,
no source edits, and it must be able to *fail* — a close-out that always succeeds
records "verified" with nothing behind it.

No dormancy handoff is needed here, unlike `settings.json`: a command file is
picked up without a restart (verified — a newly written `task.md` appeared in the
same session that wrote it). Say so, so the user does not go looking for a
reload step that does not exist.

**Hooks and slash commands are Claude Code mechanisms only.** Codex and other
runtimes have no equivalent — do not attempt to install either for them, and do
not write runtime-specific config for a runtime that cannot read it. `AGENTS.md`
is the portable contract; both are a single-runtime reinforcement layer on top,
and neither may hold a rule that exists nowhere else.

All of it gets written now, not staged: `AGENTS.md` loads once and gets buried
in a long session, where plan-first discipline is the first thing to slip. The
hooks are what survive that, `/task` and `/task-done` are what make complying
cheaper than skipping, and `project-memory-guide.md` is what stops the person who
owns the repo from having to reverse-engineer any of it.

## Step 5 — Report

Tell the user, concretely:

- Files **created**, files **appended to** (naming which sections), files **left
  untouched** because they were already correct.
- The verify commands you recorded in `AGENTS.md`, so they can correct them if you
  guessed wrong.
- The impact-map rows you seeded, with the evidence each row carries, so a wrong
  coupling can be corrected before agents start trusting it.
- **Every finding**, as defined in Step 1 — summarized here, written in full to
  `docs/plan/project-memory-findings/README.md`. Do not re-derive the list; it is
  the same one. Say what you checked even when nothing turned up: a no-op report
  that lists nothing cannot be told apart from a healthy repo.
- **If Step 4 was skipped**, say so first and name the runtime: hooks, `/task`, and
  `/task-done` were not written because that runtime has no mechanism to load them,
  and `AGENTS.md` plus the `docs/` scaffold carry the whole convention there. Then
  skip the four bullets below: do not report a hook merge, a drift-check run, a
  dormancy step, or slash commands that this run never installed.
- If `.claude/settings.json` was created fresh: **open `/hooks` once, or restart
  the session, before the hooks take effect.** Say in the same breath that
  `/task` needs no such step — otherwise the dormancy warning reads as covering
  both.
- That `/task <slug>` and `/task-done <slug>` are installed and are how a plan
  file gets written and closed, with one example invocation each. An entry point
  nobody is told about is not an entry point. If either command file was already
  there and left untouched, say that instead.
- That `project-memory-guide.md` is the file to read — or hand to a teammate —
  and that it is the only committed file here written for a person rather than an
  agent. Point at it *instead of* re-explaining the workflow in chat: a summary
  in a session that ends is the problem this scaffold exists to solve.
- The `jq` validation result for the hooks, **plus the `del(.hooks)` diff showing
  nothing outside `hooks` changed** — the merge reindents the whole file, so say so
  and prove it (HOOKS.md has the command). If the file did not exist, say the diff
  is vacuous rather than presenting it as evidence.
- That the drift check is installed at `.claude/hooks/drift-check.sh`, **what one
  measured run of it printed on this repo** (bytes and finding count — HOOKS.md
  requires measuring before wiring), and whether it was wired to `SessionStart`
  or left unwired because the output exceeded the noise threshold. **If `jq` is
  not on PATH, say it will warn every session until installed**, because the
  manifest half of the check needs it.
- If you set up `docs/plan/` fully local (the default), one line naming the
  tradeoff: the hooks tell every agent to write a plan file before touching
  source, and those plans stay on one machine. That is deliberate — plans are
  working state, not product truth — but a team that wants shared task status can
  negate the index alone (`!docs/plan/README.md`) and keep the bodies local. Offer
  it; do not switch the default on your own.

**If you created `AGENTS.md` from scratch, close by asking for the one thing
only the user has.** Every content section is generic by construction — the
Working Rules you just wrote are identical in any repository. If the reason they
wanted this installed is "I keep re-explaining the rules of this project every
session," the scaffold alone does not fix that; it installs the container. Ask
for the constraints, conventions, and gotchas they repeat, and offer to write
them into Working Rules and the relevant `docs/` area. Frame it as what is left:
the structure is installed, the project-specific knowledge is theirs to supply.

Then stop. Do not begin using the workflow you just installed on some unrelated
task, and do not offer to build further tooling on top of it — `/task` is the
only companion command this skill installs.

## Out of scope — keep it out

This bootstraps structure and conventions only: plain files any agent can read.
Deliberately excluded, and not to be added even if they seem helpful:

- graph indexes, vector caches, embeddings, generated cache directories
- traceability-enforced JSON blocks or machine-checked doc schemas
- a validation CLI, npm package, or adapter packages — the skill writes the
  files itself; there is nothing to install and nothing to run
- a `PreToolUse` hook that blocks edits until a plan file exists. Deferred on
  purpose: add it only after observing agents repeatedly skip plan-first with
  the reminders and `/task` both installed. Enforcement that fires on every
  edit is expensive to get wrong, and the cheap layers come first.

`/task` used to sit in this list, on the argument that a plan-file scaffolder is
premature until agents are observed skipping plan-first. That conflated two
things. Enforcement is what needs evidence; a way to *produce* the artifact the
workflow mandates is not optional tooling. Without it the scaffold ships a
machine-checked file shape and no means of writing one, so the first task after
install begins with the user setting up what the install should have finished.

The only commands that appear anywhere in the output are the target project's
own verify commands, recorded in its `AGENTS.md`.
