---
name: screen-creator-bootstrap
description: >-
  Generates a Next.js/React/TypeScript repo's own project-tailored frontend skill PAIR:
  `screen-creator` (build a new screen through approval gates) and `component-checker` (audit
  components for duplication, design-system drift, and commonization). It is the frontend twin of
  `api-creator-bootstrap` — "api-creator-bootstrap 프론트 버전" means this skill. Discovers THIS repo's real conventions instead of assuming them,
  and while doing so HARVESTS the design the project already applies in code, repeated colors,
  spacing, class clusters, variant names, into `docs/design-system/`. Use for "set up
  screen-creator here", "화면 생성 스킬 이 레포에 맞게 만들어줘", "bootstrap the frontend screen + component
  skills", "이미 입힌 디자인을 공통 디자인시스템으로 뽑아줘". Do NOT use to build a screen or audit components right
  now (that is the generated skills' job), to scaffold a Next.js app from zero
  (`nextjs-bootstrap`), or to edit an existing skill (skill-creator / skill-ops).
  Native Android/iOS: `android-screen-creator-bootstrap`, `ios-screen-creator-bootstrap`.
---

# Screen Creator Bootstrap

Generate a **pair of frontend skills tailored to the project it runs in** — `screen-creator` (builds a new
screen) and `component-checker` (audits existing components for duplication and design-system drift). Both
are emitted from **one** discovered recipe so they never drift: `component-checker` points at
`screen-creator`'s quality rules instead of copying them.

## Mental model (read this first)

Each generated skill is two layers welded together:

1. **The portable machine** — a gated, low-exploration, reuse-first workflow. This does **not** change
   between projects: a 4-gate approval flow, a static codebase-context snapshot that removes the need to
   re-explore, a **reuse-before-you-write scan**, a lazy ladder (inventory → platform → installed
   dependency → new, with deliberate shortcuts marked `ponytail:`), leaf-first build order, a render check
   that exercises hover/pressed/focus/disabled against a defect catalog through its own zero-dependency
   headless-browser harness, and Brief-by-default output. This
   layer ships here as `assets/template/` and is copied almost verbatim.

2. **The project recipe** — the conventions *this* project actually uses: how routes and shells are
   grouped, where the `"use client"` boundary sits, how server/client/URL state is split, how the app talks
   to its API, where components live and which ones are already shared, what the design tokens are, and the
   real verify commands. This layer is **discovered from the target project**.

Your job is to **discover the recipe once, confirm it, then weld it into both machines.** The single
biggest failure mode is inventing conventions the project does not use — so discovery reads real code, and
nothing is generated until the recipe is confirmed.

**Why a frontend twin needs its own discovery:** backends converge (controller → service → repository).
Frontends do not. Two Next.js apps can disagree on almost everything that matters — where data is fetched,
whether pages are server or client, whether styling is Tailwind or CSS Modules, whether shared components
live in `components/ui/` or beside their route. A generated skill that guesses wrong here produces screens
that look foreign in their own codebase, which is worse than no skill at all.

## Workflow: three gates

Like the skills it produces, this skill is gate-driven. Do not skip a gate.

```
GATE B1  Discover   → read the target project, fill a Discovery Profile
GATE B2  Confirm    → show the profile, interview the gaps, get approval (STOP-and-wait)
GATE B3  Generate   → weld recipe into the machine, emit files, self-verify
```

**Hard block:** write nothing into the target project — not under `.claude/skills/`, not
`docs/design-system/` — until Gate B2 is approved. Before B2, only read/search, plus the probes
discovery runs (each verify command once, the dev server). Whatever those write into the target is
listed in the B2 recap, and nothing else is written.

---

## GATE B1 — Discover the project recipe

Goal: produce a **Discovery Profile** — the answers needed to fill every project-specific slot in the
templates. Use the same discipline the generated skill will preach: read a little, not a lot.

### B1.0 — Is this a re-run? (do this first, before reading anything else)

Generation copies directories and seeds docs. On a second run that overwrites a skill the team has
hand-edited, or a filled-in tokens file, **it destroys work** — which is worse than generating something
wrong. So the very first action is this check:

```bash
ls -d .claude/skills/screen-creator .claude/skills/component-checker docs/design-system 2>/dev/null
```

If none exist, this is a first run — continue to step 1 and ignore the rest of this section.

If **any** exists, stop discovery and report what is there before doing anything else:

- for each existing skill: does it still contain `{{` placeholders (never finished), and what does its
  Appendix A provenance sentence say it was tuned to?
- for `docs/design-system/`: is it still the shipped template (headings with no values, `TODO` markers), or
  has someone filled it in?
- `git rev-parse --git-dir >/dev/null 2>&1 && git status --porcelain .claude/skills/screen-creator docs/design-system`
  — uncommitted local edits are the strongest signal that someone has been working in there by hand. A
  target that is not a git repo simply skips this signal (the bare command exits 128); fall back to the
  two checks above, which need no history.

**A partial install is its own case, and none of the three choices below covers it.** If one skill of the
pair exists and the other does not, say so and do both: run the normal first-run copy for the missing
one, and Refresh the one that is there. If only `docs/design-system/` exists with no skill at all, this
is a **first run** — the folder's only consequence is the never-overwrite rule, so proceed normally and
do not offer the table.

Otherwise ask the user which of these to do, and **wait** — this is a blocking question, not a Gate B2
batch item, because the wrong answer deletes work:

| choice | what happens |
|---|---|
| **Refresh only** (recommended default when the pair already works) | **two directions, both required** — re-measure the repo into `codebase-context.md` and Appendix A, **and** port the machine deltas the template has gained since this pair was generated (`evals/check.sh <target>` is the arbiter of which ones). A refresh that only re-measures leaves the machine stale. The full recipe, and why each direction exists, is in [generation-guide.md](references/generation-guide.md) "Re-run first" — read it before touching a file. |
| **Regenerate** | full re-copy of both skills. Say plainly that hand edits will be lost, and confirm the working tree is committed or stashed first. |
| **Stop** | report the current state and exit. |

`docs/design-system/` is never overwritten on a re-run. If it exists and has been filled in, leave it and
point Appendix A at it. If it exists but is still the untouched template, offer to re-seed it as part of
**Regenerate** only.

### B1.1 — Discover

1. **Read [references/discovery-checklist.md](references/discovery-checklist.md).** It is the catalog of
   what to detect, where to look, and which items to ask about vs. read.
2. **Snapshot the structure — read directly; do NOT run the template script yet.** Read `package.json`,
   the `src/` (or `app/`) tree, and `tsconfig.json` to learn the stack, router, and path aliases. Do not
   execute `assets/template/scripts/update-skill-context.sh` from its source location: it derives its
   output path relative to its own file, so a pre-install run writes a stray `codebase-context.md` into
   this skill's own directory. The script is installed into the target and first run in Gate B3.
3. **Read ONE representative screen end-to-end.** The strongest evidence for conventions is a single
   existing screen that already goes from route to pixels. Read its `page.tsx`, the layout above it, the
   data hook or fetch it uses, its main view component, one leaf component it renders, and its test file
   if one exists. One good example beats ten greps.
4. **Inventory the shared components — this is the commonization baseline.** List what already lives in
   the shared component folder(s): path, one-line role, and roughly how many places import it. The
   generated `screen-creator` reuses this list to avoid rebuilding what exists, and `component-checker`
   audits against it. A recipe without this list produces a skill that silently duplicates components.
5. **Locate the design system — then harvest the one that is already applied.** Two separate findings:

   - **Token source**: check, in order, `@theme`/`:root` custom properties in the global CSS,
     `tailwind.config.*`, a tokens file (`*.tokens.json`, `styles/tokens.*`), `components.json`
     (shadcn), `.storybook/`. Record it `absent` / `detected-thin` / `detected`: thin means the core roles
     the screens actually render (of surface, text, primary, border, muted) have no tokens, primitives
     with no semantic layer included, never merely a short list. A raw value for a role that has a token is drift, and a repeated
     value outside every existing role is a backlog row proposing a new token; the source stays `detected`.
   - **Applied design**: a project can have no token file and still have a design — the same blue on
     every primary button, the same card padding, the same three status colors, consistent enough that a
     designer would recognise it. It just lives in the screens. Frequency-scan for it (colors, spacing,
     repeated class clusters, the `variant=` vocabulary the code already speaks) — counting **raw
     values only, never token references** (see design-harvest.md "What clears the bar"); if two or more **files**
     share a value, mark it `harvestable` and follow
     [references/design-harvest.md](references/design-harvest.md).

   The scan is mechanical — one command returning a table — so it can be broad where reading must stay
   narrow. Most repos with real screens come out `harvestable` whatever their token source says, and
   that crossing decides what Gate B3 writes: a blank template is only right for a project that genuinely
   has no design yet.
6. **Map the paired conventions — checklist §15, and do not fold it into step 5.** For every convention
   you just recorded, count how many places satisfying it actually takes. The repeated failure in real
   repos is not getting a convention wrong, it is filling one of its three registration points: an
   absent declaration clears typecheck, lint, the contract tests, `git diff` and grep simultaneously,
   because absence has no string to match. The detection is mechanical and takes about ten minutes
   (selector-list membership, `var()` references vs `:root` declarations, animations vs the
   reduced-motion list, dictionary parity, registry entries vs call sites, invalidated keys vs mounted
   ones, route-group special files). It produces two outputs that must not be mixed: the **registration
   rows** go to Appendix A "Paired conventions", and the **half-filled instances** you found go on the
   defect list, never into Appendix A as though they were intended.
7. **Fill the Discovery Profile** (the checklist gives the exact fields). Mark each field's status:
   - `detected` — pinned from code with `file:line` evidence. No question needed.
   - `uncertain` — the code shows 2–3 plausible candidates but none is clearly *the* convention (e.g. two
     screens disagree on where they fetch). Becomes an **interview question** at B2, with those candidates
     as the options.
   - `assumed` — no evidence in the repo (greenfield, or the app has no such screen yet) **and a real
     choice exists**. Becomes an **interview question** with the baseline's defaults as the options.
   - `N/A` — the field doesn't apply and there is no fork to decide (no list screen → no
     table/pagination convention to pick; single-locale app → no i18n key convention). Record "none" and
     move on — **do not** interview it.

   Interview only `uncertain`/`assumed` fields — a genuine decision the user must make. Never silently
   pick one, but never manufacture a question where there is nothing to decide.

Stop discovering when the profile is filled and every convention has at least one real code citation.
Do not enumerate the whole component tree — the inventory is a list of shared components, not of every
`.tsx` in the repo.

**Greenfield / no representative screen:** if the project has no screen to learn from, do not guess
silently. Detect the stack from config, then fall back to
[references/nextjs-baseline.md](references/nextjs-baseline.md) — the house baseline for Next.js 16 App
Router + React 19.2 + TypeScript strict — and mark every convention field `assumed` so it becomes a B2 question
with the baseline's choice as the recommended default. The baseline marks each default **house-verified**
(`§N`) or **best-practice fill** — quote which one you are offering at B2, and never present a fill as
observed house convention. Those marks stay in the conversation: the generated Appendix A writes
`assumed` plus the reason, never a `§N` pointer, because the target has neither the baseline nor the
guide it points into.

**Two web apps in one monorepo:** the snapshot script (first run at B3) picks the first workspace child
whose manifest has a web framework, so at B1 do that scan by reading: list **every** workspace manifest
that declares `next`/`react` (`grep -lE '"(next|react)"' apps/*/package.json packages/*/package.json`).
If more than one comes back, that is a Gate B2 question ("which app is this pair for?"), not a silent pick — generating against `apps/admin` when the
user meant `apps/web` produces a pair that is wrong in every field at once.

**Not a Next.js project:** the skill's description says Next.js, and the machine assumes a file-system
router. If the manifest shows Vite, CRA, Remix, React Router, or TanStack Start, the snapshot says so and
points at the router setup file instead of listing a route tree. **Say this out loud at B2 before
generating** — but be accurate about what it costs, because the three affected fields fail in three
different ways and lumping them together overstates the damage:

| field | what actually happens on a code-routed SPA |
|---|---|
| route & shell rules | **relocated, not lost.** The route table (`createBrowserRouter`, `<Routes>`, a route tree file) is a *better* source than a folder scan. Read it and write Appendix A in its vocabulary. Still `detected`. |
| runtime boundary | **N/A, not uncertain.** A SPA has one runtime, so there is no fork to interview. Delete the section and state that `"use client"` / `server-only` / RSC do nothing here. Never make this a question. |
| screen-state special files | `loading.tsx`/`error.tsx` do not exist, but the *ladder* usually does — inline in the page. Read how one screen gates pending/error/empty and record that as the convention. |

The portable machine — gates, reuse scan, leaf-first order, commonization — applies unchanged. Offer to
continue on that footing, or to stop. Do not quietly generate App Router advice for a Vite SPA, and do not
manufacture interview questions for forks the stack does not have.

---

## GATE B2 — Interview the gaps, then confirm (STOP and wait)

Split the Discovery Profile in two and handle each differently:

1. **`detected` fields** → present as a compact table (field · value · `file:line` evidence). These are
   settled by code — **do not** interview them; re-asking what you already proved just annoys the user.

2. **`uncertain` / `assumed` fields** → **interview them.** For each undetermined field ask ONE focused,
   multiple-choice question:
   - the **options** are the real candidates discovery surfaced — for `uncertain`, the 2–3 patterns seen
     in code; for `assumed`, the baseline's convention plus the common alternatives;
   - the **first option is the recommended default** (label it so), so the user can one-tap approve;
   - include a one-line **why it's undetermined** (e.g. "two screens disagree", "no list screen exists yet").

   Where the runtime offers a structured question tool (`AskUserQuestion` in Claude Code), prefer it and
   batch up to 4 fields per call, one option set per field. Where it does not, ask the same numbered
   questions in plain text.

**Which run am I in? Decide this mechanically, before asking anything.**

| test | you are | what to do |
|---|---|---|
| a human is there to answer **and** the prompt did not pre-approve | **interactive** | ask the batched questions, then **stop and wait**. Write nothing. |
| nobody is there to answer, or a question comes back with nothing usable | **non-interactive** (headless / cron / subagent) | **do not ask. Do not stop.** Take the recommended default for every undetermined field, mark it `assumed`, generate, and list every auto-decision in the Brief. |
| the prompt already granted approval ("기본값으로 진행해", "all defaults, go", "질문 없이") | **pre-approved** | same as non-interactive — the approval has been given, so asking again ignores it. |

Ending a non-interactive run on a question is a **failure**, not caution: nobody is there to answer, so
the run produces no skill at all and the work is thrown away. The hard block exists to stop *unapproved*
writes, and in a non-interactive run the documented auto-decision path **is** the approval — that is the
whole point of recording every `assumed` field in the Brief, where a human reviews them after the fact.

Non-interactive means **no human is present**, not "this runtime has no `AskUserQuestion`". A runtime that
lacks the tool but has a user in front of it is interactive: ask in plain text and wait for the answer.
Auto-deciding B2 because a tool name was missing skips the one approval gate this skill exists to enforce.

Always surface these explicitly in the recap, because they change files outside the skill directory
(count the bullets below rather than a number in this sentence):

- **Design system**: the token source (path, or absent) **and** whether the applied design was
  `harvestable` → what will be written into `docs/design-system/`, and whether a migration backlog is
  produced.
- **The proposed semantic token names**, if a harvest ran. The harvested *values* are facts and need no
  approval; the *names* are a recommendation, and a token set the team did not choose is one they work
  around rather than adopt. Show the mapping (`#2563eb` in 6 files → `--color-primary`) and let the user
  rename.
- **Any token the harvest could not fill — as a question when the fix is a replacement, as a `TODO` when
  it would be an invention.** A color that fails contrast while already rendering text is a wrong value
  on screen: there is a concrete before and after, and leaving it as a `TODO` in a file reports the
  problem to nobody. A token with no value behind it at all (a `danger` vocabulary the code speaks but
  nothing branches on) would have to be invented, and choosing this project's red is designing, not
  fixing — leave it `TODO` for the first real surface. **Do not use "does it have call sites" as the
  test**; it is the obvious phrasing and it gets the second case backwards.
  [references/design-harvest.md](references/design-harvest.md) has how to build the question — every
  option carries a **measured** ratio, a new color is labelled as new, and declining stays on the list.
- **Any manifest change**: the `update:skill-context` package script the generation adds.
- **Other files outside the skills B3 will write**: `DESIGN.md` + `.impeccable/` when the DESIGN.md
  sync runs, and the `.codex/skills` link when another agent runs in this repo.
- **Files a B1 probe wrote**: what the verify commands or the dev server left in the target (`.next/`,
  `next-env.d.ts`, `*.tsbuildinfo`, a rewritten `tsconfig.json`, `@types/*` Next installed on its own),
  so the user decides what stays.

- **The backlog's path**, if a harvest will write one. `docs/design-system/migration.md` is the default,
  but a repo with its own single-source design-system folder and file-naming rule cannot take it without
  creating a second competing location. Ask here — at B3 it is too late, and a default that does not exist
  in the target makes `component-checker` re-derive the backlog on every audit while appearing to read it.

Then show the **final recap** (now fully decided) and ask for the go-ahead to generate. On the
**interactive** row only, wait for an explicit approval ("진행해", "go", "looks right") — asking "shall I
generate?" is a question, not an answer to one.

---

## GATE B3 — Generate the tailored skills

Follow [references/generation-guide.md](references/generation-guide.md) for the exact file manifest and
placeholder-filling rules. In short:

**screen-creator:**
1. Copy `assets/template/` into `<target>/.claude/skills/screen-creator/`, then rename the entrypoint:
   `mv SKILL.md.tpl SKILL.md`. It ships as `.tpl` so the unfilled template is not itself discovered as a
   live skill (Codex registers every `SKILL.md` under a skill directory; Claude Code does not). On a
   **Refresh only** re-run (B1.0), skip this copy entirely — edit Appendix A in the existing file
   instead.
2. In the generated `SKILL.md`, replace the top-of-file variables and the **Appendix A** body with the
   confirmed recipe. Rewrite each section in this project's own vocabulary — a Tailwind project should
   not read like a CSS-Modules one.
3. Tailor `scripts/update-skill-context.sh` to the target's structure and wire it to run on skill load
   via a package script.
4. Genericize the gate templates in `assets/` so their tables name *this* project's routes, shells, and
   commands.

**component-checker:**
5. Copy `assets/template-component-checker/SKILL.md.tpl` to
   `<target>/.claude/skills/component-checker/SKILL.md`. Fill its slots from the **same** recipe. It ships
   no script of its own — it reuses `screen-creator`'s snapshot and points at `screen-creator`'s quality
   rules. Confirm that cross-reference path resolves.

**design system:**
6. Cross the two axes from B1.1 step 5 — token source × applied design. The write rule is unchanged
   (`<target>/docs/design-system/` is created only if it does not already exist, and no existing file is
   ever overwritten), but what goes into a folder created for the first time depends on the harvest:
   a blank template only when the project genuinely has no design yet, otherwise the harvested tokens
   with **observed values and proposed names in separate tables**, plus `migration.md` — the backlog of
   raw values that should become tokens. **The matrix decides, on both axes** — a `detected` token source
   with drift to record (`applied design: harvestable`) gets the backlog plus the coverage inventory and
   `contrast.js`, and nothing else; a `detected` source with no drift (`applied design: none`) gets no
   folder at all, and Appendix A points at the source instead. [references/design-harvest.md](references/design-harvest.md)
   has the matrix and the fill rules; **the bootstrap writes the backlog and never applies it** — that is
   `component-checker`'s Step 4, under user approval.

   Wherever `migration.md` lands, `inventory.md` and `contrast.js` go beside it, and `{{BACKLOG_PATH}}` is
   filled with the location B2 confirmed — then **checked that it resolves**. `inventory.md` is the
   **coverage map** of every element a full design system eventually answers, with `missing` as the honest
   default; it is what lets the generated `screen-creator` fill the system's gaps one real screen at a time
   instead of pretending the system is complete.

   **Then sync DESIGN.md** whenever this run wrote harvested content into `docs/design-system/`, full
   system or backlog-only (not for a blank template, not for the no-folder cell, and not when an existing
   folder was left untouched): invoke the `frontend:impeccable`
   skill with `document`, which runs in bridge mode and derives `DESIGN.md` + `.impeccable/design.json`
   from the harvest. The generated `screen-creator` runs impeccable's detector, which with DESIGN.md
   present also flags fonts, colors, and radii outside the harvested system. If the skill or engine is unavailable,
   say so in the Brief and move on. If anything under `docs/design-system/` changes later in this run (a
   self-verify fix-up), run the generated `screen-creator` §6.0 freshness check and re-sync on `stale`.

**cross-runtime discovery (skip unless another agent runs in this repo):**
7. Claude Code discovers the generated pair at `<target>/.claude/skills/`. Codex reads
   `<target>/.codex/skills/` and never looks in `.claude/`, so on a repo where `.codex/` already exists or
   `codex` is on PATH, point one at the other and a single copy serves both:
   ```bash
   mkdir -p .codex && ln -sfn ../.claude/skills .codex/skills
   ```
   Skip the step otherwise. Where symlinks are unavailable, copy the pair instead and say so in the Brief,
   because a copy has to be refreshed on every re-run while a link does not.

Then **self-verify both** (checklist in the generation guide): valid frontmatter, project-appropriate
triggers, every path named in Appendix A exists, the snapshot runs clean, the
component-checker→screen-creator quality reference resolves, and **no `{{PLACEHOLDER}}` markers remain**.

Report Brief: both generated skill paths, the design-system path (seeded, harvested-into, or pre-existing)
with the harvest's numbers if one ran, whether DESIGN.md was synced, the backlog size and the one command that applies it, the manifest
line added, the conventions they were tuned to, and any `assumed` fields the user should double-check.
Describe the backlog as **input to `component-checker`**, not as leftover work — a list of unapplied
changes reads as an abandoned job unless you say who picks it up.

---

## Output location & manifest

Generated into the **target project** (not this skill's directory) — a pair sharing one recipe:

```
<target>/
├── .claude/skills/
│   ├── screen-creator/
│   │   ├── SKILL.md                        # machine + Appendix A filled from the recipe
│   │   ├── scripts/update-skill-context.sh # project-tailored structure snapshot (shared)
│   │   └── assets/
│   │       ├── codebase-context.md         # first snapshot output (regenerated on demand)
│   │       ├── gate1-decisions-template.md
│   │       ├── gate2-plan-template.md
│   │       ├── final-report-template.md
│   │       ├── visual-defect-checklist.md  # ─┐
│   │       ├── ui-defaults.md              #  │
│   │       ├── render-check.mjs            #  │ copied verbatim — project-neutral
│   │       ├── measure-alignment.js        #  │ by construction
│   │       └── wireframe.html              # ─┘
│   └── component-checker/
│       └── SKILL.md                        # audit machine + Appendix A; reuses screen-creator's
│                                           #   snapshot and references its quality rules
└── docs/design-system/                     # created ONLY if it does not already exist,
    ├── tokens.md                           #   and no existing file is ever overwritten.
    ├── components.md                       #   Which of these files are written is decided by
    ├── patterns.md                         #   the token-source × applied-design matrix, so a
    ├── inventory.md                        #   backlog-only outcome writes just the last three.
    ├── migration.md                        #   migration.md's path is {{BACKLOG_PATH}} — the
    └── contrast.js                         #   default, or wherever B2 put it.
```

Every row's purpose, portability and what (if anything) gets tailored is in
[generation-guide.md](references/generation-guide.md) §1 — do not re-derive it from this tree.

---

## Where this sits among the bootstraps

Five bootstraps sit in this family; two of them (`nestjs-bootstrap`, `nextjs-bootstrap`) scaffold an
*app*, and three generate project-tailored *skills*. They do not call each other — this is the order a repo
usually meets them, not a pipeline:

```
backend    nestjs-bootstrap ──▶ api-creator-bootstrap ──▶ (build APIs) ──▶ fe-guide-bootstrap
                                  → api-creator + test-checker              → fe-guide
frontend   nextjs-bootstrap ──▶ screen-creator-bootstrap ──▶ (build screens)
                                 → screen-creator + component-checker
```

Two of these change how this skill behaves; the rest is orientation.

- **The upstream is a default, not a prerequisite.** `nextjs-bootstrap` is what a house repo usually
  arrives from, so its shape (`src/atomics/ui` + `atomics/components`, `api/<domain>`, `helper/utils.ts`,
  `styles/globals.css`, Query + Zustand) is the expected discovery result — but nothing here requires it.
  If discovery finds the house shape, say so and move fast; if it doesn't, follow what's actually there
  rather than steering the repo toward the bootstrap's layout.
- **Design system ownership is here, not upstream.** `nextjs-bootstrap` wires only the token plumbing
  (shadcn CSS variables, `@theme`, the font singleton) and deliberately invents no palette or type scale.
  So a repo can arrive with the plumbing and no design system at all — which is what the harvest is for,
  and why the never-overwrite write rule matters.

The other two relationships are just placement: `api-creator-bootstrap` is this same machine on the
backend side (one recipe → a builder + an auditor that share it), and `fe-guide` meets `screen-creator` at
a person rather than a file — no handoff format exists between them, and inventing one would couple two
skills that are useful precisely because they are independent.
