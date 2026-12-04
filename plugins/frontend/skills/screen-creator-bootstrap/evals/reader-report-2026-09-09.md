Both skills generated and passing all mechanical checks.

## 생성 결과

**`.claude/skills/screen-creator/`** — 게이트 4단계 화면 생성 (SKILL.md + 스냅샷 스크립트 + 게이트 템플릿 3종 + 렌더 체크 하네스)
**`.claude/skills/component-checker/`** — 컴포넌트 중복·토큰 드리프트 감사

`.claude/skills/` 밖으로 나간 변경은 **`package.json`에 `update:skill-context` 스크립트 1줄 추가**가 전부입니다. `docs/design-system/`은 만들지 않았습니다 — 하베스트 스캔 결과 2개 이상 파일이 공유하는 raw value가 0개였고(모든 클래스 클러스터가 `text-ink`/`p-gutter` 같은 토큰 참조), `@theme`의 7개 토큰이 화면이 렌더하는 걸 전부 커버해서 `detected × none` 셀에 해당합니다.

**코드에서 확정한 컨벤션:** `(app)`/`(auth)` 라우트 그룹(쿠키 가드는 그룹 layout, middleware 없음) · `page.tsx`는 서버 컴포넌트이고 `'use client'`는 view/hook 레벨 · TanStack Query 리터럴 배열 키 · `src/lib/api.ts`의 `apiGet` 경유 · `_components/` 라우트 로컬 · named export만 · inline `type Props` + string-union variant · 로딩/에러/빈 상태는 `loading.tsx` 없이 view 안에서 한 번만 게이팅.

**리뷰 필요한 auto-decision 5개** (Appendix A에 `assumed` 태그, 총 18곳):
1. 세션 소스는 `session` 쿠키 — `src/stores/auth.ts`는 읽는 곳도 쓰는 곳도 없음
2. 리스트 필터는 URL `useSearchParams` — `useOrders(status?)`가 인자를 받는데 아무도 안 넘김
3. 테스트 기준 = leaf + view 각각 1개 — 실제로는 공유 컴포넌트 3개 중 1개만 테스트 있음
4. interaction-state 레시피 전체 — `Button`에 hover/active/focus-visible/disabled가 하나도 없어서 표준 레시피를 이 프로젝트 토큰으로 번역해 채움
5. 숫자 컬럼 우측 정렬 + `tabular-nums`

**검증 명령 4개 모두 실패합니다** — `node_modules`가 없어서 `next`/`tsc`/`vitest` 전부 command not found. Appendix A에 관측 결과 그대로 기록했고, `pnpm install` 전에는 Gate 3을 닫을 수 없다고 명시했습니다. 렌더 도달 등급은 **R4**(voiding check `test -d node_modules` 포함, install 후 `(auth)` R1 / `(app)` R2로 기록).

리포지토리 결함 11건은 컨벤션과 분리해 Appendix A 끝 Findings 섹션에 넣었습니다. 그중 큰 것: `QueryClientProvider`가 어디에도 없어서 주문 화면은 런타임에 throw하고, `/api` 핸들러(`route.ts`)가 레포에 하나도 없으며, `OrdersTable`이 head 3개를 넘기는데 `OrderRow`는 `<td>` 4개를 렌더합니다.

---

# screen-creator-bootstrap 스킬을 따라가며 마주친 문제

## 1. Gate B2의 run-mode 판정이 실제 상황과 정반대다 — 가장 심각

`SKILL.md` "GATE B2 — Interview the gaps" 표:

> | `AskUserQuestion` is unavailable... | **non-interactive** (headless / cron / subagent) | **do not ask. Do not stop.** |

이 세션에는 `AskUserQuestion`이 없습니다(deferred 목록에도 없음, `ToolSearch`로 확인). 그런데 **사람이 앞에 앉아서 직접 요청을 타이핑했습니다.** 스킬은 "Decide this mechanically, before asking anything"이라고 못박아서 기계적 판정을 따랐지만, 그 결과 **인터랙티브 세션에서 5개의 진짜 결정을 사용자에게 묻지 않고 자동으로 골랐습니다.**

스킬은 툴 가용성을 사람 존재의 프록시로 쓰는데, 이 프록시가 깨졌습니다. "Ending a non-interactive run on a question is a failure"라는 논리는 아무도 없을 때만 성립하는데, 판정 기준이 그걸 구분하지 못합니다. 그냥 평문으로 질문을 출력하고 기다리는 게 명백히 옳았지만 스킬이 명시적으로 금지합니다. **추측한 것: 기계적 판정을 문자 그대로 따르는 게 맞다고 판단했고, 대신 auto-decision을 전부 보고서에 노출시키는 걸로 완화했습니다.** 확신 없습니다.

## 2. `{{ROUTE_LOCAL_PATH}}` 예시가 스킬 자기 체커를 통과 못 하는 값이다

`generation-guide.md` §2:

> **`{{ROUTE_LOCAL_PATH}}` / `{{SHARED_COMPONENT_PATH}}`**: the real paths, e.g. `src/app/(app)/<route>/_components/`

같은 문서 §6:

> Every path named in Appendix A's **folder-layout block** exists in the repo

`<route>`가 든 경로는 존재할 수 없습니다. 가이드가 권장한 값이 가이드의 체크리스트를 위반합니다. **추측한 것:** folder-layout 블록에는 실존 경로(`src/app/(app)/orders/_components/`)를 쓰고 슬롯 값은 가이드 예시대로 `<route>` 패턴을 유지했습니다. check.sh는 통과했지만 그건 제가 두 곳을 다르게 쓴 덕분이지 가이드를 따른 결과가 아닙니다.

## 3. generation-guide와 check.sh가 backlog 경로에서 직접 충돌한다

`generation-guide.md` `{{BACKLOG_PATH}}` 항목:

> **When the harvest wrote no backlog at all** (no drift found), do not leave the default path standing as if it existed — rewrite check 2's "start at" clause to say plainly that no `migration.md` was written and **naming where a future backlog would land**.

시킨 대로 "`docs/design-system/migration.md`에 만들어져야 한다"고 썼더니 `check.sh`가:

```
FAIL  every backlog path component-checker names exists in the target
      dangling: docs/design-system/migration.md
```

체커는 경로가 **언급되면** 존재를 주장한 것으로 읽습니다. 가이드는 언급하라고 하고 체커는 언급하면 떨어뜨립니다. **회피한 방법:** 경로를 조합된 문자열로 쓰지 않고 산문으로 위치만 서술("a design-system docs folder at the repo root — which this project does not have"). 두 요구를 다 만족시켰지만 어느 문서도 이 표현을 지시하지 않았습니다.

## 4. Step 3 예시 충돌 검사 grep이 자기가 경고한 케이스를 못 잡는다

`generation-guide.md` §5.3은 `useOrders.ts` 충돌을 **이름까지 대며** 경고하고 기계적 grep을 제공합니다:

```bash
grep -oE '`[A-Z][A-Za-z0-9_]*(\.[a-z]+)?`|`[a-z][A-Za-z0-9_]*\.[a-z]+`' <the checker>
```

그런데 템플릿의 실제 텍스트는 `` `useOrders.ts:L6-14` ``입니다. `:L6-14` 때문에 두 패턴 다 매치 안 됩니다. **가이드가 지목한 바로 그 충돌을, 가이드가 제공한 grep이 놓칩니다.** 제 첫 스캔은 clean이었고 파일을 눈으로 읽다가 발견했습니다. `OrderTable.tsx:41`(실존 `OrdersTable`과 한 글자 차이)도 같은 이유로 안 잡혔습니다. 둘 다 수동으로 개명했습니다.

## 5. `detected` vs `detected-thin` 판정 기준이 자기모순인데, 우연히 결과가 같았다

`discovery-checklist.md` §7은 `detected-thin`을 "under ~8 values"로 정의합니다. 이 프로젝트는 **7개**. 그런데 `generation-guide.md` §2는:

> Seven fully semantic tokens covering everything the screens render is `detected`, not `detected-thin`

숫자 기준과 서술 기준이 정확히 이 케이스에서 반대 답을 냅니다. 심지어 가이드가 예로 든 숫자가 하필 7입니다. **추측한 것:** 서술 기준("makes you reach past it")을 채택해 `detected`로 판정했습니다. 다행히 applied design이 `none`이라 `detected × none`과 `detected-thin × none` 둘 다 "폴더 안 만듦"으로 수렴해서 실제 산출물은 안 바뀌었습니다. drift가 있는 레포였다면 이 모호함이 결과를 갈랐을 겁니다. 가이드도 "on a repo *with* drift they pick different answers"라고 인정하면서 판정법은 안 줍니다.

## 6. Findings 섹션은 필수 산출물인데 템플릿에 자리가 없다

`generation-guide.md` §6:

> The discovery **Findings** list is in the generated file. **The template has no heading for it, so add one** — this is the one place §2's "walk the headings in the file, the file wins" does not apply.

§2는 "파일의 헤딩을 따라가라, 충돌하면 파일이 이긴다"고 하고, §6은 "여기서만은 예외"라고 합니다. 규칙에 대한 예외가 400줄 떨어진 다른 문서에 있고, §2만 읽으면 Findings를 통째로 빠뜨립니다. **추측한 것:** `{{FORBIDDEN_PATTERNS}}` 뒤에 `### Findings` 헤딩을 직접 만들어 붙였습니다. 위치도 형식도 지정된 게 없습니다. check.sh는 이 섹션의 존재를 검사하지 않아서(reader 항목에도 없음) 빠뜨려도 아무도 모릅니다.

## 7. R3/R4 판정이 "직접 해보라"면서 직접 해보는 걸 금지한다

`discovery-checklist.md` §12b는 "answer by trying"이라 해놓고, 바로 위 §12는 "do not run an install"이라고 합니다. `node_modules`가 없으면 시도 자체가 불가능합니다. §12b가 이 모순을 인지하고 긴 blockquote로 우회 규칙을 주는데, 그 규칙이 "harness가 링크할 스타일시트가 **오늘** 존재하는가"로 R3/R4를 가릅니다. Tailwind v4에서 이건 "빌드 산출물이 있는가"와 같은 질문이고, 빌드는 install이 필요하니 install 없는 체크아웃은 **항상 R4**입니다. 조건부 규칙처럼 보이지만 실제로는 상수입니다.

추가로 `render-check.mjs --selftest`는 통과했는데(브라우저 있음) 등급은 R4입니다. 가이드가 "selftest is **not** the render rung"이라고 명시해서 따랐지만, 최종 산출물에는 "브라우저는 되는데 R4"라는 얼핏 모순돼 보이는 문장이 남습니다. 왜 그런지 한 줄 덧붙였습니다 — 지시받은 건 아닙니다.

## 8. 스냅샷 스크립트가 superlative 동률을 안 알려준다

`generation-guide.md` §2는 "A superlative names every item that ties"를 강하게 요구하고 실패 사례까지 듭니다. 그런데 스크립트가 만드는 `codebase-context.md` §9는:

```
| largest source file | 13 src/app/(app)/orders/_components/OrdersTable.tsx |
```

**`OrderRow.tsx`도 13줄인데 안 나옵니다.** 스냅샷을 그대로 옮겨 적었으면 가이드가 금지한 바로 그 문장을 썼을 겁니다. `wc -l`을 따로 돌려서 동률을 찾아 Appendix A에는 둘 다 적었지만, 스킬의 권위 있는 데이터 소스가 스킬 자신의 규칙을 위반하는 형식으로 출력합니다.

## 9. `{{TOKEN_EXAMPLE}}` 지시가 실행 불가능한 조합을 요구한다

`generation-guide.md` §5.2: 예시 hex `#1f2937`을 "이 프로젝트에서 매핑될 text/ink 토큰"으로 채우되, 토큰이 없으면 "hex를 바꿔라"고 하며 "backlog의 첫 행이 정직한 소스"라고 합니다. **backlog가 없는 프로젝트에는 정직한 소스가 없습니다.** 토큰(`--color-ink`)은 있지만 `#1f2937`은 레포에 없고, `#111827`로 바꾸면 "in 4 files"가 거짓이 됩니다(1 파일). **추측한 것:** hex를 `#111827`로 바꾸고 문구를 "written raw in 4 files"로 고쳐 가정적 시나리오임이 드러나게 했고, 예시 블록 전체가 허구임을 밝히는 blockquote를 fence 뒤에 붙였습니다. 마지막 것은 어느 문서도 요구하지 않았습니다.

## 10. 재실행 감지가 git 아닌 타깃에서 신호 하나를 잃는다

B1.0은 손수정 감지의 "가장 강한 신호"로 `git status`를 듭니다. 이 타깃은 git 레포가 아닙니다(`NOT_GIT`). 스킬이 이 경우를 언급은 하지만("a target that is not a git repo simply skips this signal"), 남는 두 신호(`{{` 잔존, provenance 문장)는 **완성된 손수정 스킬을 완성된 생성물과 구분하지 못합니다.** 이번엔 first run이라 무해했지만, 누가 손으로 다듬은 pair가 있는 non-git 타깃에서 재실행하면 감지 수단이 사실상 없습니다.
