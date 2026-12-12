---
name: fe-guide
description: >-
  Produce the FE change guide for this repo's current work: compare a git range against `{{BASE_BRANCH}}` and write a timestamped, self-contained HTML guide into `{{OUTPUT_DIR}}` — the API/permission/error/enum changes a frontend developer must react to, pasteable into Jira with tables intact. It writes a document and nothing else — any request to build/set up/port/tune a *skill* ("가이드 뽑는 스킬 만들어줘", "set up the FE guide skill here") goes to `fe-guide-bootstrap` instead. Use when asked for "FE 가이드", "프론트 가이드", "{{BASE_BRANCH}}와 비교", "지라에 붙일 내용", "FE 가이드 뽑아줘", "what changed for the frontend", or to hand a backend branch's changes to the FE team. Works from a feature branch (auto-diffs against `{{BASE_BRANCH}}`) and from `{{BASE_BRANCH}}` itself (asks which point to measure from). Not for code review or changelogs.
---

# FE Guide

Diff a range, keep only what the frontend can observe, and write a timestamped HTML guide into
`{{OUTPUT_DIR}}`.

The guide's reader is a frontend developer who will not read the backend diff. Everything in it has
to be actionable without opening the code — a backend auth class name is useless, "이 API는 이제
관리자만 호출 가능, 버튼 숨김 처리 필요" is not.

## Step 0 — Decide what to compare

If `git rev-parse --verify HEAD` fails, report that history is unavailable and write nothing.
Resolve this before reading any diff, and ask only what you can't derive. Guessing the range wrong
means the entire guide is about the wrong changes.

**Base branch.** Use the user's explicit argument if given, otherwise `{{BASE_BRANCH}}`. If that
branch doesn't exist locally, show recent branches and ask which one is the base:

```bash
git for-each-ref --sort=-committerdate refs/heads \
  --format='%(refname:short)%09%(committerdate:relative)%09%(authorname)%09%(subject)' | head -15
```

**Range.** Compare `git rev-parse --abbrev-ref HEAD` against the base:

- **On a feature branch** (`HEAD` ≠ base) → the range is `<resolved-base>...HEAD`. Don't ask
  anything; this is the normal case and the answer is unambiguous.
- **On `{{BASE_BRANCH}}` itself** → the range would be empty, so a starting point is required. Show
  the picklist below and let the user choose.

Do not `git fetch` or update branches unless the user asks — a silent fetch changes what the base
branch means mid-run.

### Picklist: measuring from a point on `{{BASE_BRANCH}}`

This project uses **{{MERGE_STYLE}}** merges, so lead with that list.

*Merge-commit projects* — each row is a branch that landed, which is usually how people think about
"where do I want to measure from":

```bash
git log --merges -n 8 --format='%h%x09%cr%x09%an%x09%s' HEAD |
while IFS=$'\t' read -r h rel an subj; do
  printf '%s\t%s\t%s\t%s\t(%s개 커밋)\n' "$h" "$rel" "$an" "$subj" "$(git rev-list --count $h..HEAD)"
done
```

*Squash/rebase projects, or when the above returns fewer than 2 rows* — fall back to plain commits:

```bash
git log -n 20 --format='%h%x09%cr%x09%an%x09%s' HEAD |
while IFS=$'\t' read -r h rel an subj; do
  printf '%s\t%s\t%s\t%s\t(%s개 커밋)\n' "$h" "$rel" "$an" "$subj" "$(git rev-list --count $h..HEAD)"
done
```

Render it as a numbered list. Pull the branch name out of the merge subject (`Merge pull request
#23 from org/feat/order-cancel` → `feat/order-cancel`) — that's the label the user recognizes, not
the hash. Drop back-merges (`Merge branch '{{BASE_BRANCH}}' into …`); they land no new work and
just pad the list. Always append the release-branch preset and a manual entry:

```
비교 범위를 고르세요 (현재 {{BASE_BRANCH}} 위):
  1. feat/order-cancel 머지 이후      (3일 전 · 김광복 · PR #142)   커밋 2개
  2. fix/auth-guard-403 머지 이후     (5일 전 · 이OO   · PR #139)   커밋 5개
  3. feat/product-search 머지 이후    (1주 전 · 김광복 · PR #131)   커밋 9개
  4. {{RELEASE_BRANCH}}과의 차이 전체 (아직 배포 안 된 것 전부)      커밋 14개
  5. 직접 입력 (해시 / 태그 / 브랜치)
```

The commit count is what makes the list self-explanatory — it tells the user how much they're about
to pull in before they pick. Get it for the release preset with
`git rev-list --count {{RELEASE_BRANCH}}..HEAD`.

Resolved ranges: options 1–3 → `<hash>..HEAD` · option 4 → `{{RELEASE_BRANCH}}...HEAD` · option 5 →
whatever the user types, verbatim. If someone wants only the changes a single merge brought in
rather than everything since, that's option 5 with `<hash>^..<hash>`.

State the resolved range in one line before proceeding (`범위: 6ea996f..HEAD (커밋 2개)`) so a
mis-pick is caught before the guide is written, not after.

## Step 1 — Read the diff

```bash
git diff --stat <RANGE> -- {{DIFF_SCOPE}} {{DIFF_EXCLUDE}}
git diff <RANGE> -- {{DIFF_SCOPE}} {{DIFF_EXCLUDE}}
```

Scoping matters: without it the guide fills up with infra, lockfile, and frontend-side churn that
the FE team either doesn't care about or wrote themselves.

## Step 2 — Filter to FE impact

Not every backend change is FE-facing. A change belongs in the guide only if it moves one of:
request/response shape, permissions, errors, visible states, the meaning of visible data, or
observable API behavior. Internal refactors that preserve all six don't go in.

In this project ({{STACK}}), that means watching:

| 무엇 | 어디 |
|---|---|
| 엔드포인트 추가/변경/삭제 | {{FE_IMPACT_HANDLERS}} |
| 요청/응답 스키마 | {{FE_IMPACT_SHAPES}} |
| 권한·인증 | {{FE_IMPACT_AUTH}} |
| 에러 코드·상태 | {{FE_IMPACT_ERRORS}} |
| 화면에 보이는 데이터 | {{FE_IMPACT_DATA}} |
| API 문서 | {{API_DOC_CONVENTION}} |

Behavior-only changes count too. A service that starts filtering out soft-deleted rows changed no
schema, but the FE's list screen now shows fewer items — that belongs in the guide. So does a change
in how fields are *exposed* rather than defined: a serialization switch between snake_case and
camelCase, or a field newly hidden from the response, breaks the FE with no visible DTO edit.

Track the diff evidence internally; keep it out of the output. The guide carries conclusions, not
hunks.

## Step 3 — Write it, or don't

**If there is at least one FE-impacting change**, write the guide using the HTML template below, in
{{OUTPUT_LANG}}.

Get the timestamp from the machine — never from memory. A guessed date on a document whose whole
job is "what changed and when" is a quiet correctness bug:

```bash
mkdir -p "{{OUTPUT_DIR}}"
STAMP=$(date '+%Y%m%d-%H%M%S')
HUMAN=$(date '+%Y-%m-%d %H:%M (%Z)')    # 머리말:     2026-08-03 00:32 (KST)
echo "{{OUTPUT_DIR}}/FE_GUIDE_$STAMP.html"
```

Create the file exclusively. On a collision, append a numeric suffix until the path is free. In
chat, report only: the file path, how many impacts, and whether there are open confirmation items.
Do not paste the guide into chat — it defeats the purpose of the file.

**If there are none**, write nothing at all — no file, no directory. Just say so in one line in
chat. An empty guide dated today reads like a reviewed "nothing changed" verdict when in fact
nobody has looked at anything.

## API completeness

An endpoint existing does not mean a screen is finished. Before calling an API complete, check that
its request params and response fields are actually sufficient for the FE to render and interact —
required columns, states, actions, filters, and enum/status options available without FE-side
guessing. If a screen can't be built from the current response, mark the API `부분 구현` and list
what's missing under `확인 필요`. Marking something complete that isn't is the failure that costs
the FE team a sprint.

## Output template

One self-contained file: no external CSS, fonts, scripts, or images. The reader opens it in a
browser, selects all, and pastes into Jira — which keeps the table and heading structure but throws
away most styling. So the structure has to carry the meaning and the CSS is only there to make the
browser view readable. That's why the markup stays plain `<table>`/`<h2>`/`<ul>` rather than
anything div-based.

```html
<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>FE Guide — 2026-08-03 00:32</title>
<style>
  body { font: 15px/1.65 -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
         max-width: 1100px; margin: 2rem auto; padding: 0 1.5rem; color: #1a1a1a; }
  h1 { border-bottom: 2px solid #1a1a1a; padding-bottom: .4rem; }
  h2 { margin-top: 2.4rem; border-bottom: 1px solid #ccc; padding-bottom: .3rem; }
  h3 { margin-top: 1.8rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
  table { border-collapse: collapse; width: 100%; margin: .8rem 0; }
  th, td { border: 1px solid #bbb; padding: .45rem .6rem; text-align: left; vertical-align: top; }
  th { background: #f2f2f2; }
  code { background: #f2f2f2; padding: .1rem .3rem; border-radius: 3px;
         font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
  .meta { background: #f7f7f7; border-left: 4px solid #666; padding: .8rem 1rem; margin: 1rem 0; }
  .breaking { color: #b00; font-weight: 600; }
</style>
</head>
<body>

<h1>FE Guide</h1>

<div class="meta">
  <div>생성 시각: 2026-08-03 00:32 (KST)</div>
  <div>범위: <code>dev</code> ↔ <code>6ea996f</code> (커밋 2개)</div>
</div>

<h2>1. 한 줄 요약</h2>
<p>이번 변경이 FE에 주는 핵심 영향 1문장</p>

<h2>2. FE 필수 반영 항목</h2>
<table><thead><tr>
  <th>우선순위</th><th>구분</th><th>내용</th><th>영향 화면/모듈</th><th>FE 작업</th>
</tr></thead><tbody></tbody></table>

<h2>3. API 변경 인덱스</h2>
<table><thead><tr>
  <th>변경 유형</th><th>Method</th><th>Path</th><th>FE 영향</th>
  <th>호환성</th><th>권한 변경</th><th>에러 변경</th>
</tr></thead><tbody></tbody></table>

<h2>4. API 변경 상세</h2>

<h3>GET /v1/example</h3>
<ul>
  <li>변경 유형: 추가 / 수정 / 삭제 / 동작 변경</li>
  <li>FE 영향도: 필수 / 낮음 / 없음</li>
  <li>호환성: 호환 / <span class="breaking">Breaking</span> / 확인 필요</li>
  <li>영향 화면/기능: 화면명 또는 모듈명</li>
  <li>요약: FE가 알아야 하는 핵심 변경</li>
</ul>

<h4>Request</h4>
<table><thead><tr>
  <th>위치</th><th>필드</th><th>Before</th><th>After</th><th>필수 여부</th><th>FE 작업</th>
</tr></thead><tbody></tbody></table>

<h4>Response</h4>
<table><thead><tr>
  <th>필드</th><th>Before</th><th>After</th><th>변경 유형</th><th>FE 작업</th>
</tr></thead><tbody></tbody></table>

<h4>권한/인증</h4>
<ul>
  <li>인증 필요 여부: Before → After</li>
  <li>호출 가능 권한: Before → After</li>
  <li>FE 처리: 버튼 노출, 접근 제어, 401/403 처리 등</li>
</ul>

<h4>에러 응답</h4>
<table><thead><tr>
  <th>Status</th><th>Error Code</th><th>Message 변경</th><th>FE 작업</th>
</tr></thead><tbody></tbody></table>

<h4>FE 반영</h4>
<ul><li>화면/상태/폼/테이블/에러 처리 작업</li></ul>

<h4>확인 필요</h4>
<ul><li>FE/BE 합의가 필요한 점</li></ul>

<h2>5. Enum / Status / 상수 변경</h2>
<table><thead><tr>
  <th>이름</th><th>Before</th><th>After</th><th>영향</th><th>FE 작업</th>
</tr></thead><tbody></tbody></table>

<h2>6. API 외 영향</h2>
<table><thead><tr>
  <th>구분</th><th>변경 내용</th><th>영향</th><th>FE 작업</th>
</tr></thead><tbody>
  <tr><td>날짜/시간 포맷</td><td></td><td></td><td></td></tr>
  <tr><td>파일 업로드/다운로드</td><td></td><td></td><td></td></tr>
  <tr><td>pagination/sort/filter</td><td></td><td></td><td></td></tr>
  <tr><td>feature flag/config</td><td></td><td></td><td></td></tr>
  <tr><td>seed/migration 초기 데이터</td><td></td><td></td><td></td></tr>
  <tr><td>기타</td><td></td><td></td><td></td></tr>
</tbody></table>

<h2>7. FE 반영 체크리스트</h2>
<ul>
  <li>API client/schema 업데이트</li>
  <li>Request parameter/body 반영</li>
  <li>Response field/type/nullability 반영</li>
  <li>enum/status 매핑 반영</li>
  <li>권한별 화면 노출/버튼 제어 반영</li>
  <li>401/403/404/409 등 에러 처리 반영</li>
  <li>pagination/sort/filter 변경 반영</li>
  <li>파일 업로드/다운로드 처리 확인</li>
  <li>관련 화면 QA 케이스 추가 또는 수정</li>
</ul>

<h2>8. 확인 필요</h2>
<table><thead><tr>
  <th>항목</th><th>관련 API/영역</th><th>확인 대상</th><th>질문</th>
</tr></thead><tbody></tbody></table>

</body>
</html>
```

Repeat the `<h3>` block once per changed endpoint, and keep Request/Response/권한/에러 nested under
it rather than promoting them to top-level sections — the FE dev works one endpoint at a time and
shouldn't have to cross-reference four separate tables. Put `해당 없음` in a single-cell row rather
than leaving a table body empty, so it's clear the section was considered and not skipped. Escape
`<`, `>`, and `&` in any field names or values you paste in, or the guide silently loses them.

Breaking changes to call out explicitly: field deletion, type narrowing, a new required field, enum
removal or rename, stricter auth, changed default behavior, changed error contract.

## Common mistakes

- Dumping the guide into chat instead of writing the file.
- Creating a file when nothing is FE-impacting.
- Writing a remembered or guessed timestamp instead of the output of `date`.
- Pulling in a CDN stylesheet or web font — the file has to render correctly when someone emails it.
- Treating every backend refactor as FE impact.
- Naming backend auth/middleware classes instead of describing the permission behavior FE will observe.
- Skipping behavior-only changes because no schema moved.
- Running on `{{BASE_BRANCH}}` and silently diffing an empty range instead of asking for a start point.

---

<!-- BUILD-TIME ONLY — fe-guide-bootstrap fills these and then deletes this table. -->

| Placeholder | Fill with |
|---|---|
| `{{BASE_BRANCH}}` | branch feature work merges into (`dev`, `develop`, `main`) |
| `{{RELEASE_BRANCH}}` | branch the base merges into (`main`, `master`, `prod`). `N/A` when trunk-based (base == release) — then delete picklist option 4, its `rev-list --count` sentence, and the "release-branch preset" mention, renumbering the manual-entry option |
| `{{MERGE_STYLE}}` | `merge` or `squash` — decides which picklist leads |
| `{{STACK}}` | e.g. `NestJS + TypeORM`, `FastAPI + SQLAlchemy` |
| `{{FE_IMPACT_HANDLERS}}` | real glob, e.g. `apps/api/src/**/*.controller.ts` |
| `{{FE_IMPACT_SHAPES}}` | DTO / schema / serializer paths |
| `{{FE_IMPACT_AUTH}}` | guard / dependency / middleware paths + role decorators |
| `{{FE_IMPACT_ERRORS}}` | exception classes, error-code enums, filters |
| `{{FE_IMPACT_DATA}}` | entities, migrations, seeds, enums, constants |
| `{{API_DOC_CONVENTION}}` | Swagger decorators / OpenAPI file / type hints / none |
| `{{DIFF_SCOPE}}` | pathspec, e.g. `apps/api` — `.` for single-app |
| `{{DIFF_EXCLUDE}}` | exclude pathspecs, e.g. `':!**/pnpm-lock.yaml' ':!apps/web'` — empty if none |
| `{{OUTPUT_DIR}}` | directory the timestamped guides accumulate in, e.g. `fe-guides`, `docs/fe-guides` |
| `{{OUTPUT_LANG}}` | `한국어` / `English` — not a substitution: if not `한국어`, translate the HTML skeleton (headings, `.meta` labels, `lang`, `title`), the Step 2 table headers, and the picklist strings |

Also rewrite the Step 2 table's left column in this project's own vocabulary, and check every glob
resolves to a directory that exists.
