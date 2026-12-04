# Contributing to ggyul-skills

## 개발 환경

- Git
- Claude Code 또는 OpenCode 에이전트
- 텍스트 에디터 (Markdown 편집용)

클론한 뒤 한 번 `git config core.hooksPath .githooks`를 실행한다. pre-commit 훅이 두 가지를 자동으로 처리한다.
spec-implementer의 `references/classifying.md`, `dispatching.md`를 고쳐 커밋하면 feature-builder의 사본을 맞춰 같이 커밋하고, 사본만 고친 커밋은 막는다.
SKILL.md에 달러 기호 뒤에 숫자가 오는 토큰이 있으면 커밋을 막는다. Skill 도구가 그 토큰을 호출 인자로 바꿔 넣기 때문이다.
훅을 켜지 않은 클론도 push하면 GitHub Actions(`.github/workflows/skill-checks.yml`)가 같은 검사를 돌린다.

## 스킬 추가 방법

### 1. 디렉토리 생성

```bash
mkdir -p plugins/<backend|frontend|toolkit>/skills/<skill-name>
```

스킬은 세 플러그인 중 하나에 속합니다. 서로를 `Skill()`로 직접 호출하는 스킬은
**반드시 같은 플러그인**에 넣어야 합니다 (예: `nestjs-bootstrap`/`-domain-module`/`-migration`).

**네이밍 규칙:**
- 소문자 + 하이픈만 사용: `^[a-z0-9]+(-[a-z0-9]+)*$`
- 1-64자, 연속 하이픈(`--`) 불가
- 디렉토리명 = frontmatter `name` 필드와 동일

### 2. SKILL.md 작성

```yaml
---
name: skill-name
description: 스킬이 하는 일 + 언제 트리거되는지. 최대 1024자.
---
```

**description 작성 가이드:**
- **What + When** 포함 필수: 무엇을 하는지 + 어떤 상황에서 사용하는지
- 한국어/영어 트리거 키워드 포함 (에이전트가 키워드로 매칭)
- 3인칭 서술 ("Generates...", "Analyzes...")
- **리드 + 원문 구조를 쓴다.**

  ```
  description = [리드 138자 이내] + " " + [원문 그대로]
  ```

  Claude Code는 description을 자르지 않지만 Codex CLI는 전체 스킬이 공유하는 예산에 맞춰
  잘라낸다. 2026-09-10 실측으로 이 마켓플레이스 3개 플러그인만 깔았을 때 스킬당 약 187자,
  다른 플러그인까지 깔면 약 138자였다. 스킬을 더 깔수록 줄어드는 값이지 고정값이 아니다.

  리드에는 "무엇을 만드는가 + 가장 강한 트리거 + 배타조건"을 담는다. 그 뒤는 **원래 문장을
  한 글자도 고치지 말고 그대로 둔다.** Claude가 잘 동작하던 이유가 그 문장 그대로에 있을 수
  있고, 의미를 보존했다는 것은 그 이유를 보존했다는 증거가 못 된다. 이건 스크립트로 검증되는
  불변식이다.

  ```python
  assert old_description in new_description
  ```

  기존 description을 압축하거나 다시 쓰는 것은 Claude 쪽 회귀 위험을 측정 없이 지는 것이다.
  실제로 2026-09-10에 33개를 재작성했다가 이 구조로 되돌렸다.
- 1024자 상한은 Anthropic 스펙의 값이고, 이 버전 Claude Code에서 잘리는 것은 확인되지
  않았다. 실제로 이 레포에 1024자를 넘는 스킬이 14개 있다.

**본문 작성 가이드:**
- 500줄 이하 유지
- Claude가 이미 아는 일반 지식은 설명하지 않음
- Step-by-step 워크플로우 구조 사용
- Rules 섹션에 절대 준수 사항 명시
- Error Recovery 테이블 포함

### 3. 기존 스킬 참고

```
plugins/<plugin>/skills/<skill-name>/
├── SKILL.md              # 필수
├── references/           # 참조 문서 (필요 시)
└── scripts/              # 실행 스크립트 (필요 시)
```

다른 플러그인의 스킬을 호출할 때는 `Skill(<plugin>:<skill-name>)`처럼 접두어가 필요합니다.

### 4. 스킬 생성기 템플릿을 고칠 때

`api-creator-bootstrap`과 `screen-creator-bootstrap`은 `assets/template*`을 대상 프로젝트에
복사해서 스킬을 만든다. 복사된 스킬은 그 뒤 템플릿이 바뀌어도 따라오지 않는다. 기존 설치에
새 기능을 옮기는 길은 bootstrap을 다시 실행해 **Refresh only**를 고르는 것 하나뿐이고, Refresh는
`evals/check.sh <target>`이 FAIL로 표시한 항목만 옮긴다.

그래서 템플릿에 기능을 추가하거나 바꾸면 같은 변경에 검사 항목 두 개를 함께 넣는다.

- `evals/check-template.sh`: 템플릿에 그 기능이 있는지 본다. 대상 레포 없이 돈다.
- `evals/check.sh`: 생성된 스킬에 그 기능이 있는지 본다. 이 항목이 없으면 Refresh가 그 기능을
  모르고 넘어가서, 기존 설치는 옛 동작으로 남는다. FAIL 메시지에는 템플릿의 어느 부분을 옮길지 적는다.

검증은 이 순서로 한다.

```bash
bash plugins/<plugin>/skills/<bootstrap>/evals/check-template.sh      # 전부 PASS
bash plugins/<plugin>/skills/<bootstrap>/evals/check.sh <기존 설치>   # 새 항목이 FAIL로 잡히는지
```

기존 설치에서 새 항목이 FAIL로 나와야 Refresh가 그 항목을 옮긴다. 이 규칙은 다시 실행하면 파일
전체를 덮어쓰는 `fe-guide-bootstrap`에는 해당하지 않고, 앱 코드를 만드는 `nestjs-bootstrap`,
`fastapi-bootstrap`, `nextjs-bootstrap`에도 해당하지 않는다.

## 커밋 컨벤션

한글 구조적 커밋 메시지를 사용합니다:

```
<type>(<scope>): <한글 제목>
```

| Type | 용도 |
|------|------|
| `feat` | 새 기능 (스킬 추가) |
| `fix` | 버그 수정 |
| `refactor` | 코드 개선 |
| `docs` | 문서 수정 |
| `style` | 포맷팅 |
| `test` | 테스트 |
| `chore` | 빌드/CI |

**예시:**
```
feat(skills): test-generator 스킬 추가
docs(skills): auto-commit-push 워크플로우 개선
refactor(skills): feature-planner TDD 섹션 강화
```

## 브랜치 전략

- `main`: 안정 버전
- `feat/<name>`: 새 스킬 추가
- `fix/<name>`: 기존 스킬 수정
- `docs/<name>`: 문서 개선
- `refactor/<name>`: 스킬 리팩토링

## Pull Request 프로세스

1. `main`에서 브랜치 생성
2. 스킬 추가/수정
3. SKILL.md 검증 체크리스트 확인:
   - [ ] 파일명이 `SKILL.md` (대문자)
   - [ ] frontmatter에 `name`, `description` 포함
   - [ ] `name`이 디렉토리명과 일치
   - [ ] `description`에 What + When 포함
   - [ ] 본문 500줄 이하
   - [ ] reference 파일은 1단계 깊이만
   - [ ] 스킬이 속할 플러그인 선택 (새 플러그인이면 `.claude-plugin/marketplace.json`에 등록)
   - [ ] `claude plugin validate .` 통과
   - [ ] 생성기 템플릿을 고쳤다면 `check-template.sh`와 `check.sh`에 검사 항목 추가 ("스킬 생성기 템플릿을 고칠 때" 참고)
4. PR 제출 및 설명 작성

## 이슈 리포트

- 스킬 동작 오류: 재현 절차 + 예상 동작 + 실제 동작 기재
- 새 스킬 제안: 목적 + 사용 시나리오 2-3개 기재
