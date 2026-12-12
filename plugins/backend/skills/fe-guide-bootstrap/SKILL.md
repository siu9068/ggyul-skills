---
name: fe-guide-bootstrap
description: >-
  Build and install a project-tailored `fe-guide` skill that turns a backend branch diff into a
  frontend-facing change guide (API/permission/error/enum changes as a timestamped, Jira-pasteable
  HTML file). This generates the skill itself; it never produces a guide. Works for any backend
  stack (NestJS, FastAPI, Spring, Go, Rails): it discovers THIS repo's real conventions
  (base/release branch, merge/squash history, contract-bearing files, monorepo scope, output dir)
  instead of hardcoding `dev...HEAD`. Trigger whenever the deliverable is a *skill*: "프론트 가이드 뽑는
  스킬 만들어줘", "fe-guide 스킬 세팅해줘/깔아줘", "FE 가이드 스킬 빌더", "set up the FE guide skill here", "set up /
  port the FE guide skill to this repo", "generate a project-tailored FE change guide skill", or a
  hardcoded fe-guide variant that doesn't fit this repo and needs regenerating, including when the
  user never says "fe-guide". NOT for producing a guide right now (that's `fe-guide`), nor for
  editing an arbitrary skill (skill-creator / skill-ops).

---

# FE Guide Bootstrap

Generate a `fe-guide` skill tuned to the project it will run in.

The portable part never changes: diff a range, keep only what the frontend can observe, write a
Jira-pasteable guide. What changes per project is everything the diff depends on — what the base
branch is called, whether history has merge commits to pick from, which paths are even worth
diffing, and which files in this stack actually move the API contract. Hardcoding those is why a
fixed `dev...HEAD` version of this skill only ever works in the repo it was written for.

Your job: **discover that once, confirm it, weld it into the template.** The dominant failure mode
is inventing conventions the project doesn't use — so discovery reads real git history and real
code, and nothing is written until the profile is approved.

## Workflow: three gates

```
GATE 1  Discover  → read target repo's git + stack conventions, fill the Profile
GATE 2  Confirm   → show the Profile, interview only the gaps (STOP-and-wait)
GATE 3  Generate  → fill the template, write the skill, self-verify
```

Before Gate 2 approval, only read and search. Check `fe-guide/SKILL.md` under both
`.claude/skills/` and `.codex/skills/`. A nonempty skill with frontmatter `name: fe-guide`
and no slots matching `\{\{[A-Z][A-Z0-9_]*\}\}` is installed. Other double braces are valid.
During setup or repair, keep a working skill in either location and return its actual path.
Report divergent copies or occupied links without replacing them.

---

## GATE 1 — Discover

Read [references/discovery-checklist.md](references/discovery-checklist.md). It lists every field,
where to look for it, and which ones are worth asking about.

Fill a **Discovery Profile** — one row per field, each with a value, the evidence you read it from
(`file:line`, or the git command and its output), and a status:

- `detected` — pinned to real evidence. No question needed.
- `uncertain` — 2–3 plausible candidates in the repo, none clearly *the* convention. Becomes a
  Gate 2 question with those candidates as options.
- `assumed` — no evidence at all **and a real choice exists**. Becomes a Gate 2 question with the
  stack's common conventions as options.

Read economically: the git config + branch listing + `git log` on the base branch + the manifest +
**one representative controller/router read end-to-end** should fill nearly everything. Do not
enumerate the codebase.

Stop when every field has a value and at least one citation.

---

## GATE 2 — Confirm (STOP and wait)

Split the Profile in two.

**`detected` fields** → show as a recap table (field · value · evidence). Do not interview these;
re-asking what you already proved from the repo just wastes the user's turn.

**`uncertain` / `assumed` fields** → ask one focused multiple-choice question each. Put the
most-likely candidate first and label it as the recommended default so it can be approved with one
tap, and include a one-line reason it's undetermined ("두 브랜치 이름이 섞여 있음", "머지 커밋이
없어서 squash인지 rebase인지 불명"). Where the runtime offers a structured question tool
(`AskUserQuestion` in Claude Code), prefer it and batch up to 4 fields per call. Where it does
not, ask the same numbered questions in plain text.

Confirm only changes outside the scope already approved. For a partial install, repair
missing files or unfilled slots in the selected directory. Preserve user edits. Replacing
an existing skill requires explicit approval for that path. If approval is needed, show the
recap and wait for it.

**Non-interactive run** (subagent / cron / headless: no human is there to answer): don't block.
Leave an existing skill unchanged unless replacement was explicitly authorized.
Take the recommended default for each undetermined field, mark it `assumed`, and list every
auto-decision in the Gate 3 report. Non-interactive means **no human is present**, not "this
runtime has no `AskUserQuestion`". A runtime that lacks the tool but has a user in front of it is
interactive: ask in plain text and wait for the answer.

---

## GATE 3 — Generate

1. For a new install, copy `assets/template/SKILL.md.tpl` to `<target>/.claude/skills/fe-guide/SKILL.md`.
   Use the actual selected path for an approved repair or replacement. It ships
   as `.tpl` so the unfilled template is not itself discovered as a live skill (Codex registers
   every `SKILL.md` under a skill directory; Claude Code does not).
2. Replace every `{{PLACEHOLDER}}` from the Profile. The full list, with what each one expects, is
   the table at the bottom of the template file — work through it top to bottom.
3. Rewrite the `| 무엇 | 어디 |` table under the template's **Step 2 — Filter to FE impact** in this
   project's vocabulary — the left column too, not just the globs. A NestJS repo
   should read "controller / DTO / Swagger decorator / guard"; a FastAPI repo should read "router /
   Pydantic schema / dependency"; a Spring repo "@RestController / record / @PreAuthorize". Leaving
   the generic list in place is the most common way a generated skill turns out useless.
4. If `{{OUTPUT_LANG}}` is not `한국어`, translate everything the *guide's reader* will see into it —
   the HTML skeleton's section headings and `.meta` labels, `<html lang>`, `<title>`, the Step 2
   table's headers, and the picklist prompt strings. The skill's own instruction prose stays as
   written; only the human-facing output strings move. This is the one field that isn't a
   substitution, which is why it survives a slot check while still shipping a Korean-headed
   guide to an English team.
5. Delete the placeholder table itself from the generated file — it's build-time scaffolding, not
   runtime instruction.
6. For a new `.claude` install when Codex is in use, keep an existing `.codex/skills` link intact. If it points
   elsewhere or is broken, report it without changing it. If absent, create a link to
   `../.claude/skills`. For an existing real directory, link only newly installed skill
   directories from it to `../../.claude/skills/<name>`. Skip and report occupied paths
   (including broken symlinks). Never force-replace anything. If symlinks are unavailable,
   copy only to absent paths and report the independent copies.

**Self-verify** before reporting:

- [ ] Frontmatter actually parses as YAML — run a parser on it, don't eyeball it. Keep `description`
      on a `>-` block scalar: filled-in values routinely contain `: ` or quotes, and a plain scalar
      that hits one breaks the parse *silently*, after which the skill matches on its name alone and
      every trigger phrase you wrote stops counting.
- [ ] `name: fe-guide`; description names *this* project's base branch.
- [ ] `description` is ≤ 1024 characters *after* substitution — the spec caps it there, and an
      over-limit description risks being dropped from the skill listing, which kills every trigger
      phrase at once. Count it, don't estimate it.
- [ ] No upper-case slots remain (`\{\{[A-Z][A-Z0-9_]*\}\}`). The selected directory contains
      `SKILL.md` with no unrenamed `SKILL.md.tpl`.
- [ ] Test branch and history commands against available commits. In an unborn repository
      (`git rev-parse --verify HEAD` fails), record history checks as deferred until the first
      commit. With no merges check the plain-commit fallback.
- [ ] The FE-impact criteria name real directories that exist in the target.
- [ ] No template-stack vocabulary leaked anywhere in the generated file — grep it for
      `controller|DTO|guard|TypeORM|Nest` (and the equivalents of whatever stack the template
      examples used); a FastAPI repo's criteria must read router/schema/dependency throughout,
      prose included, not just the Step 2 table.
- [ ] The output directory is writable, and if the repo has a `.gitignore`, offer to add it —
      guides accumulate one file per run, and untracked HTML piling up in `git status` is noise
      the team will start ignoring.
- [ ] The HTML skeleton survived intact: no external CSS/font/script URLs, and the timestamped
      filename line (`STAMP=$(date …)` → `FE_GUIDE_$STAMP.html`) is still there.
- [ ] Every reader-facing string is in `{{OUTPUT_LANG}}` — skeleton headings and `.meta` labels, not
      just `<html lang>` and `<title>`. Checking only the two attributes passes a guide whose section
      headings are still in the template's language.
- [ ] Placeholder parity both ways: every field in the discovery checklist appears in the generated
      file, and every variation point in the generated file was actually decided. A slot check
      only catches the half that was placeholdered in the first place.

Report briefly: generated path, base/release branch and merge style it was tuned to, the diff scope,
and any `assumed` field the user should double-check.

---

## Output location

```
<target>/.claude/skills/
└── fe-guide/
    └── SKILL.md      # self-contained; no scripts, no assets
```

One file on purpose. The generated skill is a workflow plus a prompt template — bundling scripts
would mean the target repo has to keep them in sync with nothing to gain.
