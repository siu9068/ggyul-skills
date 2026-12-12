# Discovery Checklist — the FE Guide Profile

Every field the generated `fe-guide` needs to know about the target repo. Record **value ·
evidence · status** (`detected` / `uncertain` / `assumed`) for each.

Read economically. Git metadata answers section 1 almost entirely; the manifest plus **one
controller/router read end-to-end** answers sections 2–4.

When a field can't be pinned from evidence, it becomes a Gate 2 question with real candidates —
never a silent guess, and never a free-text "what's your base branch?" with no options. Conversely,
if a field has no evidence *and* no real fork to choose between (single-app repo → no monorepo
scoping to decide), mark it `N/A` and skip it. Interview decision forks, not absences.

---

## 1. Git conventions

The section that actually breaks when ported. Run the commands; don't infer from branch names alone.

| Field | Placeholder | Where to look |
|---|---|---|
| Base branch (what feature branches merge into) | `{{BASE_BRANCH}}` | `git branch -a`, `git symbolic-ref refs/remotes/origin/HEAD`, CI workflow `on.pull_request.branches`, `CONTRIBUTING.md` |
| Release / production branch | `{{RELEASE_BRANCH}}` | same sources — the branch the base branch merges *into* (`main`, `master`, `prod`, `release`) |
| Merge style | `{{MERGE_STYLE}}` | `git log --merges -n 10 <base> \| wc -l` — several merge commits → `merge`; zero or near-zero → `squash` |

`{{MERGE_STYLE}}` decides which picklist the generated skill leads with. Getting it wrong means the
user is shown an empty list on first run, so verify it with the actual command rather than assuming
the team's stated policy.

If `origin/HEAD` is unset and no CI config pins a branch, base branch is `uncertain` — offer the
2–3 branches that actually have recent commits, most-recently-updated first.

Trunk-based repos have no separate release branch — base and release are both `main`. Mark
`{{RELEASE_BRANCH}}` `N/A` rather than inventing one: a release preset whose range is
`main...HEAD`-on-`main` is always empty. Gate 3 then drops the release preset from the picklist
(see the placeholder table in the template).

## 2. Stack → what counts as an FE-impacting file

Detect the framework, then map it to the concrete paths and markers the diff filter should watch.
Read one representative endpoint end-to-end and cite the real paths.

| Field | Placeholder | Notes |
|---|---|---|
| Language + framework | `{{STACK}}` | `package.json` / `pyproject.toml` / `go.mod` / `pom.xml` + the entrypoint |
| Request handler layer | `{{FE_IMPACT_HANDLERS}}` | NestJS `*.controller.ts` · FastAPI `routers/*.py` · Spring `*Controller.java` · Go handler pkg |
| Request/response shape layer | `{{FE_IMPACT_SHAPES}}` | DTOs, Pydantic schemas, serializers, records, response structs |
| Auth / permission layer | `{{FE_IMPACT_AUTH}}` | guards + role decorators, FastAPI dependencies, `@PreAuthorize`, middleware |
| Errors | `{{FE_IMPACT_ERRORS}}` | exception classes, error-code enums, exception filters/handlers |
| Visible data | `{{FE_IMPACT_DATA}}` | entities/models, migrations, seeds, enums, constants — only where they change what the FE renders |
| API doc convention | `{{API_DOC_CONVENTION}}` | Swagger decorators / OpenAPI spec file / type hints only / none. Tells the generated skill where to read the contract from, and whether a doc-only change is worth reporting |

Cite paths that exist. `apps/api/src/**/*.controller.ts` beats "the controllers".

## 3. Diff scope

| Field | Placeholder | Where to look |
|---|---|---|
| Paths worth diffing | `{{DIFF_SCOPE}}` | monorepo layout — the backend app(s) only |
| Paths to exclude | `{{DIFF_EXCLUDE}}` | the FE app itself, infra/terraform, `docs/`, lockfiles, generated clients |

Single-app repo → `{{DIFF_SCOPE}}` is `.` and `{{DIFF_EXCLUDE}}` is just the noise files. Mark it
`detected`, don't interview it.

In a monorepo where the FE lives alongside the API, excluding the FE app matters: a diff that
includes the frontend's own commits floods the guide with changes the FE team already made.

## 4. Output

The generated skill writes one timestamped HTML file per run
(`<dir>/FE_GUIDE_YYYYMMDD-HHMMSS.html`), so guides accumulate rather than overwrite.

| Field | Placeholder | Where to look |
|---|---|---|
| Guide directory | `{{OUTPUT_DIR}}` | existing `FE_GUIDE.md`/`docs/` conventions; `fe-guides` at the repo root as default |
| Output language | `{{OUTPUT_LANG}}` | the language of existing docs / commit messages / PR bodies |

`{{OUTPUT_LANG}}` is the only field that changes more than a substitution: the template's HTML
skeleton and picklist strings ship in Korean, so anything other than `한국어` means Gate 3 has to
translate them. Pin it from evidence rather than defaulting.

Because output accumulates, check whether the directory should be tracked. Generated guides are
build artifacts for most teams — if the repo has a `.gitignore`, offer to add the directory at
Gate 3 rather than letting a growing pile of untracked HTML clutter `git status`. If the team
wants the history reviewable in PRs, leave it tracked; that is the user's call, not a default.

## 5. Greenfield fallback

A new repo with no HEAD uses `git symbolic-ref --short HEAD` for the proposed base. Defer history checks and omit a release preset until a release branch exists.

Fresh repo with one commit and no merge history: don't guess. Mark section 1 `assumed` and offer the
common flows as options (`dev` → `main` gitflow-lite, or trunk-based on `main` alone), and mark
`{{MERGE_STYLE}}` as `squash` — it's the safer default because the generated skill's fallback path
(plain commit list) works under either style, while the merge-commit path renders empty under
squash.

---

## Profile recap format for Gate 2

```
| 항목 | 값 | 근거 | 상태 |
|---|---|---|---|
| base 브랜치 | dev | .github/workflows/ci.yml:8 (pull_request.branches) | detected |
| release 브랜치 | main | git symbolic-ref origin/HEAD | detected |
| 머지 방식 | merge (최근 10개 중 8개가 머지커밋) | git log --merges | detected |
| diff 범위 | apps/api | pnpm-workspace.yaml:2 | detected |
| 출력 디렉터리 | fe-guides/ (루트) | 기존 가이드 파일 없음, 기본값 | assumed |
```
