# Generation guide: welding the recipe into the machine

Run this after B2 approval. It turns the confirmed profile into `android-screen-creator` +
`android-component-checker` at the **repo root**, plus the Android parts of `docs/design-system/mobile/`.

`<skills>` below is `<REPO_ROOT>/.claude/skills`. `<this skill>` is the directory holding this file's
parent `SKILL.md`.

Use the B1.0 paths in all commands. On partial installs, skip every write to healthy members.
If only the checker needs repair, reuse the creator's snapshot or set `SNAPSHOT_OUT` to a temporary
file. Report drift on the retained member without refreshing it. Copy whole directories only on a
fresh install or an approved regeneration. Repair unfinished files in place.

## 0. Re-run first: the Refresh recipe

If B1.0 found an existing pair and the user chose **Refresh only**, skip section 1's copy entirely: a
`cp -R` over a directory the team edited is the one irreversible thing this skill can do. A refresh runs
in **two directions, both required**:

- **Repo to skill (re-measure).** Run the installed snapshot and the verify chain the way B1 does
  (`--rerun-tasks --no-daemon`, so the result is this tree's and not the build cache's), then edit **in
  place**: Appendix A's inventory region, the verify-status table, the render-reachability line (its
  condition lives outside the repo, so it goes stale first), and any measured line whose expiry condition no
  longer holds. The verify table records command, pass/fail and test counts only (no device, no cache, no
  timing), and Refresh edits a verify row only when its result or counts differ; a matching row keeps its
  bytes, date included, so an unchanged repo produces no diff. Leave every other line, hand edits
  included, and list the regions you rewrote in the Brief.
- **Template to skill (port machine deltas).** Run `bash <this skill>/evals/check.sh <REPO_ROOT>`. Its
  template-drift item compares each generated body outside Appendix A and outside the filled slots with the
  current template and names the lines to port; the scripts and verbatim assets are compared too. Port with
  targeted in-place edits, never a wholesale re-copy of `SKILL.md`. A missing asset file is copied. The
  scripts may be replaced wholesale when their diff against the template shows only the `TAILOR` lines;
  re-apply those lines after copying.

Design docs are never re-seeded on a refresh. A `TODO(android)` section that is still open may be filled;
a filled one gets a proposed diff in the Brief.

## 1. File manifest

```bash
mkdir -p <skills>/android-screen-creator <skills>/android-component-checker
cp -R <this skill>/assets/template/. <skills>/android-screen-creator/
mv <skills>/android-screen-creator/SKILL.md.tpl <skills>/android-screen-creator/SKILL.md
cp <this skill>/assets/template-component-checker/SKILL.md.tpl <skills>/android-component-checker/SKILL.md
chmod +x <skills>/android-screen-creator/scripts/*.sh
```

| File | Portable? | What to change |
|---|---|---|
| `android-screen-creator/SKILL.md` | machine verbatim, slots filled | description triggers, the slots below, Appendix A |
| `scripts/config.sh` | logic verbatim | the six `TAILOR` lines only |
| `scripts/update-skill-context.sh` | verbatim | nothing; caps only if one bites on this repo |
| `scripts/scan-drift.sh` | logic verbatim | its `TAILOR` block: `DP_GRID`, `DP_HAIRLINE`, `EXEMPT` |
| `assets/ui-defaults.md` | verbatim | nothing. Project values live in the theme and Appendix A; a tailored copy would be a second, drifting token list |
| `assets/visual-defect-checklist.md` | verbatim | optionally append house-specific defects under the closing comment |
| `assets/compose-rules.md`, `assets/gate2-plan.md`, `assets/gate4-checks.md` | verbatim | nothing. Project differences go in Appendix A, which wins |
| `assets/codebase-context.md` | generated | produced by the first snapshot run (step 4.4) |
| `android-component-checker/SKILL.md` | machine verbatim, slots filled | section 6 below |

Copy with the shell, never Read-then-Write: the machine text must survive byte for byte, and a
paraphrase silently drops the words that make a gate hold. Then edit only `{{...}}` slots and Appendix A.

**Codex:** When `.codex/` exists or `codex` is on PATH, preserve any existing links and files.
If `.codex/skills` is absent, create `.codex/` and link `.codex/skills` to `../.claude/skills`.
For a real directory, link only missing members present in `.claude/skills`, from `.codex/skills/<name>`
to `../../.claude/skills/<name>`. Check both `-e` and `-L` before creating a link. On a conflicting
entry, report it and leave it untouched. If links are unavailable, copy only missing members.
Verify that both generated skills resolve and report stale copies.

## 2. Install location and learning scope are two variables

The default path is `<REPO_ROOT>/.claude/skills/`: nested `apps/*/.claude/skills` is never loaded.
The conventions are learned from `ANDROID_ROOT` (`apps/mobile/android` in a monorepo, `.` standalone).
Every command the generated skill names runs from one of the two, and the text says which: the
snapshot and drift scan from the repo root, Gradle from `{{ANDROID_ROOT}}`.

## 3. Slot rules

### General rules (apply to every slot)

- **Measurements expire.** An inventory, a verify-status table, a rung, "the largest file is N lines":
  each is written with its date and the condition that voids it, quoting the snapshot's §10 row label
  verbatim ("`public composables (production)` read 6 on 2026-10-17; if §10 differs, this line is
  void"). A number without its expiry becomes an instruction to skip work.
- **Every number names what it counted, every superlative names its ties.** Re-run the command when
  writing the sentence.
- **Every `file:line` and every backticked repo literal is re-checked when written.** Open the file at
  that line; `grep -rF` the literal. `check.sh` grades both.
- **No bootstrap vocabulary in generated files:** never `B1`/`B2`/`B3`, "Discovery Profile", "the recipe",
  "baseline" for this skill's defaults (Material's "baseline color scheme" is Material's own term),
  `android-baseline.md`, "house-verified", or a path into this skill. Write what the pointer
  meant: an `assumed` field is tagged `assumed` with its reason inline; a failing verify command is
  "pre-existing repo blocker: `./gradlew spotlessCheck` fails (3 files unformatted); the chain cannot
  close until it is fixed".
- **Every Appendix A sentence is cited (`file:line`) or tagged `assumed`.** The provenance line does not
  cover an untagged fill sitting between cited neighbours.
- **Appendix A describes, never schedules.** No "the first promotion is the button wrapper", no composable
  to build next: §5.4's ladder decides each from a screen's real callers.
- **Delete a subsection only when the whole field is absent.** Single locale still gets one true sentence
  ("strings live in `values/strings.xml` only; no locale folders yet").
- **Appendix A targets about 130 lines, at most 150** (`check.sh` warns above that), so a fresh creator
  lands near 540 and the conventions later screens add keep it under 600 (`check.sh` warns above 600 in
  total and fails above 700). The template's headings, blank lines and fixed sentences take about 60, so
  write each subsection to these per-subsection budgets, in non-blank lines the fill adds, and the first
  draft lands there: Folder layout & naming 9, Screen anatomy 3, Navigation 5, ViewModel and state 3, Data
  layer and API 7, Dependency injection 2, Component structure & commonization 3, Design system & tokens 8,
  Paired conventions one row per convention, Screen states 3, Strings, accessibility, formatting 3, Test
  convention 3 plus the verify table and a render line of at most 3, Findings one line per defect. A
  subsection over its budget is restating: merge facts that share a citation into one bullet.
- **Nothing the machine above already says** (it is read in the same file): a machine rule is not restated
  for a field B2 never asked (one-off events, the error variant). A B2 decision is never dropped, even when
  it picked the machine's default: it stays one line naming the choice, tagged ("Arguments: key fields
  through Hilt assisted injection (`assumed`: no key takes any yet)"), the line Gate 4 "Appendix A caught up"
  swaps for a citation once a screen makes it real. One bullet per convention, the rule first and its
  citation after; no narrative of how a fact was found. Cite with the shortest path suffix that is unique
  in the repo (`status/StatusScreen.kt:24`, `MainActivity.kt:28`): `check.sh` resolves
  suffixes and warns when the cited line lacks the code literal or dp value written just before it, and a
  full package path on every citation doubles an appendix's length. Point at another subsection by its heading,
  never "above" or "below".

### Slots in `android-screen-creator/SKILL.md`

| Slot | Fill |
|---|---|
| `{{PROJECT_NAME}}` | the app or repo name |
| `{{TRIGGER_PHRASES}}` | phrases a developer here would say ("안드로이드 주문 내역 화면 만들어줘", "add a settings screen to the app", "새 화면 추가"), comma-separated, inside the description's block scalar; no angle brackets |
| `{{ANDROID_ROOT}}` | the Gradle root relative to the repo root (`apps/mobile/android` or `.`) |
| `{{ENTRY_SUFFIX}}` / `{{BODY_SUFFIX}}` | the stateful / stateless suffix pair in use (`Screen` / `Content` on android-bootstrap repos; `Route` / `Screen` elsewhere). Bare words, no backticks: they render inside `<Feature>{{ENTRY_SUFFIX}}` |
| `{{THEME_PATH}}` | the theme folder in backticks, or, when the token source is `absent`, "none yet (bare `MaterialTheme` in `<file>`); a theme is created deliberately, not by a screen" |
| `{{COMPONENT_TREE_EXAMPLE}}` | the bare tree (it sits inside a fence), first line `(example shape: OrderHistory is illustrative and does not exist)`, an obviously fictional feature, nodes tagged `[reuse]`/`[promote]`/`[new]`, entry, body, leaves, ViewModel, repository |
| `{{BUILD_ORDER}}` | a numbered block, innermost first. Default for a by-feature Hilt + Retrofit app: 1 DTOs and API interface (to the caller's contract when given); 2 repository interface + implementation + DI binding, and the test fake (when the project keeps fakes in the ViewModel test file, the fake is written in step 4 instead); 3 leaf composables, stateless, each with previews, and the strings they read in every locale (a leaf calls `stringResource`, so its strings exist before it compiles); 4 ViewModel + its test (fake repository, Main dispatcher, Turbine); 5 body composable over the UiState, previews per state; 6 entry composable; 7 navigation key + registration. Drop a level the project does not have (no repository layer, no DI) |
| `{{TEST_SCENARIO_CHECKLIST}}` | a markdown list in the project's test vocabulary: ViewModel emits Loading then Success with the fake's data; empty; IOException to the offline variant; each contract error code to the variant §5.4 maps it to, its code asserted; retry from Error. Add body UI-test rows only if the project has Compose UI tests, screenshot rows only if it has a screenshot tool. A project with no tests gets a manual-QA list and says so |
| `{{VERIFY_SEQUENCE}}` | the observed chain as one bare command, no backticks (wrapped once at Gate 2 item 7): `./gradlew assembleDebug testDebugUnitTest lintDebug spotlessCheck --continue`. A step observed failing stays in it, and Appendix A names the blocker |
| `{{LEVEL_MOCK_TABLE}}` | `level / fakes / does not fake` rows: leaf composable (nothing, plain values); ViewModel (repository via hand-written fake; never the ViewModel); repository (the API interface via a fake, if repositories are tested at all); body (nothing, a UiState value) |
| `{{RECIPE_PROVENANCE}}` | one true sentence, the first variant that holds: more than half the profile's fields `assumed`, "Most of it was **assumed** at generation time rather than read from existing screens, so treat it as provisional and revisit it once the first real screen lands."; `{{FORBIDDEN_PATTERNS}}` quotes the project's own docs, "It was generated from the project's actual code and convention docs on <date>."; otherwise "It was generated from the project's actual code on <date>; the project has no convention document, so every rule here is read from its screens." |
| `{{FOLDER_LAYOUT}}` | the tree where a new feature's files go, real paths, inside the existing fence: only the files a new feature adds and its test. App-wide files (the nav host, the network module, the theme, `strings.xml`) are cited in their own subsection, not drawn here |
| `{{FILE_NAMING}}` | one sentence with an example, a leaf composable's own file included (named after the composable, `OrderRow.kt`) |
| `{{FEATURE_LOCAL_PATH}}` | the folder a new feature-local composable lands in: one backticked path with a `<feature>` placeholder (`` `<pkg path>/<feature>/` ``) and nothing else, because it renders mid-sentence and inside parentheses in the checker's example |
| `{{SHARED_COMPONENT_PATH}}` | the design-system folder: one backticked path and nothing else, same reason. When it does not exist yet, write the path the convention will use and say "does not exist yet; the first promotion creates it" in `{{COMPONENT_LOCATION_RULES}}` |
| `{{SCREEN_ANATOMY_RULES}}` | entry and body names, which file holds them, Scaffold placement, preview annotations, with `file:line`. A padding or gap seen in one file is an observation for `{{DESIGN_TOKEN_RULES}}`, never a structure rule here |
| `{{NAVIGATION_RULES}}` | library, key style, where keys and registrations live, arguments, how a screen navigates out |
| `{{STATE_RULES}}` | state exposure, UiState shape, events, SavedStateHandle use |
| `{{API_RULES}}` | client, serialization, DTO placement, base URL and how a contract path joins it (the full contract path minus its leading slash, unless the base URL carries a prefix; say which), error handling, and where a missing contract is read from (`apps/api` when present) |
| `{{DI_RULES}}` | framework, module per feature, binding style; "no DI" is a sentence, not a deletion |
| `{{COMPONENT_LOCATION_RULES}}` | shared folder, prefix, feature-local convention, domain-aware shared location, wrappers of material3 |
| `{{SHARED_COMPONENT_INVENTORY}}` | one dated line, never the table: context §4 is the inventory, and a pasted copy grows with every promotion. The `shared composables` count from §10 with its expiry, plus what §4 cannot show (a wrapper's role, a deprecated one). Empty: say whether the repo has no shared composables yet or the scan looked in the wrong folder (then fix `DS_DIRS_DEFAULT` and re-run) |
| `{{DESIGN_TOKEN_RULES}}` | token source and its state, which value families are tokenized (color, type, shape, spacing), the icon rule, where the docs and backlog are, contrast findings, and whether dark mode exists (no dark scheme: say Gate 4 reports `no dark scheme (token source absent)`). The spacing rule is a pointer, never a list: "raw dp follows `scripts/scan-drift.sh` (the 4dp grid plus 0, 1 and 2dp hairlines while there are no spacing tokens)". Name `AppTheme.extendedColors` or `AppTheme.spacing` only if the theme defines them; say how the brand button radius is applied (a wrapper's `shape =`, or nowhere yet) |
| `{{PAIRED_CONVENTIONS}}` | the discovery rows: one row per convention with a real second place, every place named by path, enforcement or `none`. A place outside the app (the backend controller of the API endpoint row) is marked "read-only: verified, never written by this skill" |
| `{{SCREEN_STATE_RULES}}` | the loading / empty / error / offline idiom from the representative screen |
| `{{STRINGS_A11Y_RULES}}` | string location and locales, the language `values/` is written in as a fact, never as the language of new copy: new copy is the task's confirmed copy, and when its language differs it still goes in `values/` (every key needs a default) while the report says the file now mixes languages; formatting, a11y conventions in evidence |
| `{{TEST_CONVENTION_RULES}}` | runner, dispatcher rule, fakes vs mocks, file location; the JDK the build needs, with this machine's `JAVA_HOME=...` form as an example rather than a rule; the dated `command / declared / observed` table, recording command, pass/fail and test counts only (no device, no cache, no timing; observed = passes or the first error line, plus test counts); the render-reachability line with today's rung, its condition, the read-only probe that voids it, and the rung once it clears |
| `{{FORBIDDEN_PATTERNS}}` | rules from the project's own docs, verbatim. None: "this project documents no conventions of its own; the rules above are what the code shows." Findings never go here |

Then add a `### Findings` heading at the end of Appendix A (before the end marker): the defects
discovery found, introduced as "what the repo currently does, not rules to follow", one line per defect.
Drift the `migration.md` backlog already lists (raw values, a preview in bare `MaterialTheme`) is one
pointer line to that backlog, not a line per item: the backlog is where it gets fixed.

## 4. Tailoring the scripts and running them

1. `config.sh`: set `ANDROID_ROOT_DEFAULT`, `DS_DIRS_DEFAULT` (the design-system folder),
   `SHARED_UI_DIRS_DEFAULT` (the domain-aware shared UI folder) and `THEME_DIRS_DEFAULT`, relative to
   ANDROID_ROOT, and `ENTRY_SUFFIX`. Name every shared folder Appendix A names, even one that does not exist
   yet: the TAILOR folders and detection are combined, and a folder Appendix A names but the scripts cannot
   see makes its composables look feature-local, so the checker re-proposes their promotion. `check.sh`
   fails such a folder.
2. `scan-drift.sh`: `DP_GRID` only if the harvest observed a different grid than 4dp; one `EXEMPT` line
   per place where a raw value is correct (a splash or widget file drawn before the theme exists, a
   generated file under `src/main`), each with its reason in Appendix A. In `config.sh`, add to
   `M3_NEVER_WRAPPED` any material3 name the project's wrappers import but features may still call. Spacing
   tokens are not a TAILOR line: the scan detects a `Spacing` class in the theme folders on every run.
3. Write the design docs (section 5) before the first snapshot run, so the snapshot sees the backlog.
4. Run `bash .claude/skills/android-screen-creator/scripts/update-skill-context.sh` from the repo root.
   Sanity-check §4: if every `uses` reads 0 while the screens visibly call those composables, name
   extraction is not matching this repo; fix it before reporting. Run `scan-drift.sh` once and compare
   its counts with the B1 dry run.

## 5. Writing `docs/design-system/mobile/`

The matrix and ownership rules are in [design-harvest.md](design-harvest.md). Mechanically:

1. Folder missing and the matrix says create: `mkdir -p docs/design-system/mobile && cp
   <this skill>/../native-design-system-import/assets/template-design-system/* docs/design-system/mobile/`.
   Source missing: write no docs, put the observed table in Appendix A, say so in the Brief.
2. List the parts still owed to Android: `grep -n '^TODO(android)' docs/design-system/mobile/*.md`. For
   each line, write the part it describes from evidence (design-harvest.md lists them), then delete the
   marker line. A part with no evidence keeps its marker (the Compose column of a table the theme does
   not define yet, for instance). A part with evidence for some of it (two of four screen states) is
   filled that far and keeps its marker line, rewritten to say what remains:
   `TODO(android): empty and error rows, no screen renders them yet.` Never touch a `TODO(shared)`,
   `TODO(ios)` or `TODO(macos)` line, or a part without a marker, except the platform-named rows design-harvest.md lets
   any platform append.
3. Run `node docs/design-system/mobile/contrast.js` for every ratio you write, both colors on the line.
4. Record which parts you filled and which you left (already filled, or no evidence) for the Brief, and
   check the result in `git diff docs/design-system/mobile/`: in each changed table row only the Android
   cell changed, and the shared Variants and Notes cells only gained `Android:` text.

When no folder exists and none is created (`detected` x `none`), Appendix A says tokens live in the theme folder, and the
checker's backlog line already covers the missing file ("if that file exists").

## 6. `android-component-checker`

1. Fill its slots from the same profile: `{{PROJECT_NAME}}`, `{{ANDROID_ROOT}}`, `{{BODY_SUFFIX}}`,
   `{{SHARED_COMPONENT_PATH}}`, `{{FEATURE_LOCAL_PATH}}`. Read the full verification chain from the creator's Gate 2 item 7. Its Appendix A copies no project fact: it points at the sibling's Appendix A, so the verify
   table and the token rules live in one file. Plus:
   - `{{CHECKER_TRIGGER_PHRASES}}`: audit phrases ("컴포저블 중복 찾아줘", "컴포넌트 공통화해줘",
     "find hardcoded colors in the app").
   - `{{TOKEN_EXEMPTIONS}}`: the `EXEMPT` lines from `scan-drift.sh` with their reasons, or `none`; no
     closing period (the template ends the cell).
   - `{{TOKEN_EXAMPLE}}`: the token the example's dark gray **text** (`#1F2937`) would map to here
     (`MaterialTheme.colorScheme.onSurface`), never a brand color. Bare text: it is wrapped in backticks.
   - `{{VERIFY_FAST}}`: the fastest compile check (`./gradlew compileDebugKotlin`), bare.
   - `{{PROMOTION_RULES}}`: a pointer plus the measurement, never the threshold sentence itself: "As in
     the sibling's Quality rules, unchanged. Measured <date>: `shared composables` read 0 in §10, so the
     rule is forward-looking here; if §10 differs, this sentence is void." An override (the team keeps
     single-use composables shared on purpose) is stated as an override.
2. **The Step 3 example must not name anything in this repo.** Check every backticked name in it:
   ```bash
   awk '/^## Step 3/{f=1} f&&/^```/{c++; if(c==2) exit} f' <skills>/android-component-checker/SKILL.md \
     | grep -oE '`[A-Z][A-Za-z0-9]*(\.kt)?[`:]' | tr -d '`:' | sed 's/\.kt$//' | sort -u \
     | while read -r n; do grep -rqw --include='*.kt' "$n" <ANDROID_ROOT> && echo "COLLIDES: $n"; done
   ```
   Rename every `COLLIDES:` row to something fictional.
3. Keep every detector row, even one that cannot fire today (no DS folder, no navigation library): the
   body stays identical to the template, which is what lets a Refresh port later changes, and the row fires
   the day its condition appears.
4. The cross-references must resolve: `grep -n '^### 5.4 Quality rules' <skills>/android-screen-creator/SKILL.md`,
   and each sibling Appendix A heading the checker's Appendix A names.

## 7. Self-verify

`bash <this skill>/evals/check.sh <REPO_ROOT> --design-system yes|no` runs the mechanical half:
frontmatter, no unfilled slots, no `.tpl`, the bodies identical to the templates outside the slots (template drift),
the verbatim assets, scripts executable, the shared folders Appendix A names visible to the scripts, the
snapshot runs with non-zero counts and no absolute path, the drift scan's output format, negative triggers,
no bootstrap vocabulary, the provenance line, cross-references, `file:line` citations, the size budget,
design-doc markers. Pass `--design-system` with the matrix's answer, so a folder that should exist and does
not is a FAIL: `no` only for `detected` x `none` with no folder before the run. Then read for the judgement half:

- [ ] Appendix A reads in this project's vocabulary; the build order matches how it composes a screen.
- [ ] Every Appendix A sentence is cited or tagged `assumed`; the provenance line matches reality.
- [ ] Verify commands are the ones observed, with failing ones named as pre-existing blockers.
- [ ] The render-reachability line carries its condition, its read-only probe and the rung once cleared.
- [ ] `{{PROMOTION_RULES}}` points at the sibling's rule instead of repeating it.
- [ ] Both descriptions carry negative triggers that do not overlap: "build a screen" routes to
      `android-screen-creator`, "find duplicated composables" to `android-component-checker`.
- [ ] Only `TODO(android)` markers were replaced in `docs/design-system/mobile/`; in each changed table
      row only the Android cell changed, and the shared Variants and Notes cells only gained `Android:` text.

## 8. Brief

- Both skill paths, and the Codex link, made or found.
- ANDROID_ROOT, and the conventions tuned to (navigation, DI, state exposure, entry/body pair, test bar).
- `docs/design-system/mobile/`: created / filled parts / skipped parts, the harvest's numbers (values
  found, values clearing the bar, files scanned), the backlog size, and that `android-component-checker`
  applies it at Step 4.
- Every `assumed` field, every deferred decision (contrast left unset), every Finding.
- Files written outside `.claude/skills/` (the design docs, `.codex/skills`), and what B1's verify run left
  behind (`build/`, the Gradle cache).
- Proposed rows for shared design-doc sections, as input for `native-design-system-import`.
- The one command that refreshes the snapshot.
