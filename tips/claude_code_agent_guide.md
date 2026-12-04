# Claude Code Agent Frontmatter 완전 정복

> 공식 문서 기준 검증 완료 (2026-04-13, 소스: [code.claude.com/docs/en/sub-agents](https://code.claude.com/docs/en/sub-agents))

---

## 빌트인 에이전트

Claude Code에 내장된 에이전트. 자동으로 사용됨.

| 에이전트 | 모델 | 도구 | 용도 |
|---------|------|------|------|
| `Explore` | Haiku | Read-only (Write, Edit 차단) | 코드베이스 탐색, 파일 검색 |
| `Plan` | inherit | Read-only (Write, Edit 차단) | 플랜 모드에서 컨텍스트 수집 |
| `general-purpose` | inherit | 전체 | 복잡한 멀티스텝 작업 |
| `Bash` | inherit | Bash | 별도 컨텍스트에서 터미널 명령 실행 |
| `statusline-setup` | Sonnet | Read, Edit | `/statusline` 설정 |
| `claude-code-guide` | Haiku | Glob, Grep, Read, WebFetch, WebSearch | Claude Code 기능 질문 답변 |

---

## 필수 필드

### `name`

```yaml
name: code-reviewer
```

- **소문자와 하이픈만 허용** (`CodeReviewer` ❌, `code_reviewer` ❌, `code-reviewer` ✅)
- 메모리 디렉토리 이름도 이 name 기준으로 생성됨 (`~/.claude/agent-memory/code-reviewer/`)
- 파일명도 이 이름과 일치시키는 것을 권장 (`code-reviewer.md`)

### `description`

```yaml
description: Reviews pull requests for architecture issues, security vulnerabilities, and code style. Use when code needs expert review before merging.
```

- Claude가 자동 위임할 때 이 필드만 보고 판단함
- "helps with things" 같은 모호한 설명 → 자동 위임 안 됨
- 구체적으로 **언제 써야 하는지**를 명시할수록 라우팅 정확도 올라감
- `"PROACTIVELY"` 키워드를 포함하면 Claude가 적극적으로 자동 위임

---

## Scope & 우선순위

같은 이름의 에이전트가 여러 scope에 존재할 때 우선순위:

| 우선순위 | 위치 | Scope | 생성 방법 |
|---------|------|-------|----------|
| 1 (최고) | Managed settings | 조직 전체 | 관리자가 배포 |
| 2 | `--agents` CLI 플래그 | 현재 세션만 | JSON으로 전달 |
| 3 | `.claude/agents/` | 현재 프로젝트 | 파일 생성 또는 `/agents` |
| 4 | `~/.claude/agents/` | 모든 프로젝트 | 파일 생성 또는 `/agents` |
| 5 (최저) | Plugin의 `agents/` | 플러그인 활성화된 곳 | 플러그인 설치 |

- `.claude/agents/`는 git에 커밋하여 팀과 공유 가능
- CLI 에이전트는 세션 종료 시 사라짐 (디스크에 저장 안 됨)
- `--add-dir`로 추가된 디렉토리는 에이전트 스캔 대상이 **아님**

---

## 모델 설정

### `model`

```yaml
model: sonnet   # 균형
model: opus     # 복잡한 작업
model: haiku    # 빠르고 저렴
model: claude-opus-4-6  # 정확한 버전 고정
model: inherit  # 메인 세션 모델 사용 (기본값)
```

**모델 해석 우선순위** (높은 순):

1. `CLAUDE_CODE_SUBAGENT_MODEL` 환경변수
2. 호출 시 전달된 `model` 파라미터
3. 서브에이전트 frontmatter의 `model`
4. 메인 세션의 모델

### `effort`

```yaml
effort: low     # 빠른 문법 체크
effort: medium  # 기본값
effort: high    # 복잡한 리팩토링
effort: max     # Opus 4.6 전용, 다른 모델에선 조용히 무시됨
```

- 기본값: 세션에서 상속
- 세션의 effort 레벨을 오버라이드

---

## 툴 접근 제어

### `tools` + `disallowedTools` 조합 규칙

```yaml
# 읽기 전용 탐색 에이전트
tools: Read, Grep, Glob
disallowedTools: Write, Edit
```

**해석 순서**: `disallowedTools` 먼저 제거 → `tools`로 허용 목록 필터링

```
상속된 툴 전체
- disallowedTools 제거
∩ tools 목록
= 최종 사용 가능 툴
```

**사용 가능한 주요 도구**: `Agent`, `Bash`, `Edit`, `Glob`, `Grep`, `Read`, `Write`, `WebFetch`, `WebSearch`, `Skill`, `TodoWrite`, `LSP` 등 (전체 목록은 공식 Tools reference 참조)

**주요 엣지케이스**:

| 상황 | 결과 |
|------|------|
| `tools` 생략 | 메인 세션 도구 전체 상속 (MCP 포함) |
| `tools: []` | 빈 배열이면 추론만 가능 |
| 같은 툴이 양쪽에 | disallowed가 이김 → 제거됨 |
| 존재하지 않는 도구 명시 | 조용히 무시됨 (에러 없음) |

### `Agent(type)` 구문으로 서브에이전트 스폰 제한

`--agent`로 메인 스레드로 실행되는 에이전트에서만 유효:

```yaml
# coordinator가 worker와 researcher만 스폰 가능
tools: Agent(worker, researcher), Read, Bash
```

```yaml
# 모든 서브에이전트 스폰 허용
tools: Agent, Read, Bash
```

- `Agent`를 tools에서 완전히 빼면 서브에이전트 스폰 불가
- **서브에이전트 내부에서는 효과 없음** (서브에이전트는 다른 서브에이전트를 스폰할 수 없음)
- v2.1.63에서 `Task` → `Agent`로 이름 변경. 기존 `Task(...)` 구문은 별칭으로 계속 작동

---

## 실행 제어

### `maxTurns`

```yaml
maxTurns: 5   # 5턴 후 강제 종료 후 결과 반환
maxTurns: 1   # 한 번 응답하고 끝
```

- 제한 도달 시 → 에이전트가 결과 요약 후 메인 세션에 반환
- `permissionMode`와 독립적으로 작동

### `isolation`

```yaml
isolation: worktree
```

- 독립된 git worktree에서 실행 → 파일 변경이 메인 작업에 영향 없음
- 변경사항 없으면 worktree 자동 삭제
- **git repo가 없으면 graceful하게 실패** (에러는 나지만 계속 실행)
- 서브에이전트 내부에서 `cd`는 Bash/PowerShell 호출 간에 유지되지 않으며, 메인 대화의 워킹 디렉토리에 영향 없음

**알려진 제한**:
- Plugin 에이전트의 frontmatter `isolation`은 무시될 수 있음 → Agent 도구 호출 시 `isolation: "worktree"`를 명시적으로 전달하는 것이 안전
- Team agent에서도 유사한 이슈 존재

---

## 권한 & 안전

### `permissionMode`

```yaml
permissionMode: default          # 민감한 작업에 승인 프롬프트
permissionMode: acceptEdits      # 파일 편집은 자동 승인, 나머지는 물어봄
permissionMode: auto             # 백그라운드 분류기가 판단
permissionMode: dontAsk          # 권한 프롬프트 자동 거부 (명시적 허용된 도구만 작동)
permissionMode: bypassPermissions # 모든 권한 체크 우회 (주의!)
permissionMode: plan             # 계획만, 실행 안 함 (읽기 전용 모드)
```

> **주의**: `dontAsk`는 "모든 것 자동 **승인**"이 아니라 "모든 것 자동 **거부**"임. `permissions.allow`에 명시된 도구만 작동한다.

> **주의**: `bypassPermissions`도 `.git`, `.claude`, `.vscode`, `.idea`, `.husky` 디렉토리 쓰기는 여전히 확인 프롬프트가 뜸 (`.claude/commands`, `.claude/agents`, `.claude/skills` 제외).

**상속 규칙 (중요)**:

| 부모 세션 모드 | 서브에이전트 동작 |
|--------------|----------------|
| `bypassPermissions` | 반드시 `bypassPermissions` 상속 (오버라이드 불가) |
| `auto` | 부모 auto 규칙 그대로 상속 (frontmatter 무시됨) |
| 그 외 | 서브에이전트 frontmatter로 오버라이드 가능 |

---

## 컨텍스트 & 지식

### `skills`

```yaml
skills:
  - api-conventions
  - error-handling-patterns
```

- 시작 시 스킬 **전체 내용**을 시스템 프롬프트에 주입 (호출 가능하게 등록하는 것이 아님)
- **부모 세션 스킬을 자동 상속하지 않음** → 명시적으로 지정 필요
- 스킬이 Agent 도구를 사용해도 OK (중첩 에이전트 가능)

### `memory`

```yaml
memory: user    # ~/.claude/agent-memory/<name>/ (모든 프로젝트 공유)
memory: project # .claude/agent-memory/<name>/ (git에 포함)
memory: local   # .claude/agent-memory-local/<name>/ (gitignore)
```

- 메인 세션 메모리와 **완전히 별개** (각 에이전트마다 독립)
- 기본값: 없음 (영구 메모리 없음)
- `project` scope → git으로 팀과 공유 가능 (권장 기본값)

**memory 활성화 시 동작:**
- `MEMORY.md`의 처음 200줄 또는 25KB가 시스템 프롬프트에 포함됨
- Read, Write, Edit 도구가 자동으로 활성화됨
- 에이전트가 메모리 파일을 직접 관리 (큐레이션 지침 포함)

**팁**: 에이전트 프롬프트에 메모리 활용 지침을 넣으면 효과적:
```markdown
작업 시작 전 agent memory를 확인하세요.
작업 완료 후 발견한 패턴을 memory에 기록하세요.
```

---

## 통합 & 서버

### `mcpServers`

```yaml
# 이름 참조 (이미 설정된 서버)
mcpServers:
  - slack
  - github

# 인라인 정의 (이 에이전트에만 스코핑)
mcpServers:
  - playwright:
      type: stdio
      command: npx
      args: ["-y", "@playwright/mcp@latest"]
  - github
```

- 이름 참조: 부모 세션의 MCP 연결을 공유
- 인라인 정의: 에이전트 시작 시 연결, 종료 시 해제 → 메인 대화 컨텍스트를 오염시키지 않음
- MCP 도구도 `tools`에서 별도로 허용해야 접근 가능

**Plugin 제한**: Plugin 에이전트에서는 `hooks`, `mcpServers`, `permissionMode` frontmatter가 **무시됨** → `.claude/agents/`에 복사해야 함

### `hooks`

에이전트 frontmatter에 직접 정의하는 훅 (에이전트 활성 중에만 실행):

```yaml
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate-command.sh"
  PostToolUse:
    - matcher: "Edit|Write"
      hooks:
        - type: command
          command: "./scripts/run-linter.sh"
  Stop:   # 자동으로 SubagentStop으로 변환됨
    - hooks:
        - type: command
          command: "./scripts/cleanup.sh"
```

**지원 이벤트**:

| 이벤트 | matcher 입력 | 발생 시점 |
|--------|-------------|----------|
| `PreToolUse` | 도구 이름 | 에이전트가 도구 사용 전 |
| `PostToolUse` | 도구 이름 | 에이전트가 도구 사용 후 |
| `Stop` | (없음) | 에이전트 종료 시 (→ SubagentStop으로 변환) |

**프로젝트 레벨 훅** (`settings.json`에서 정의):

```json
{
  "hooks": {
    "SubagentStart": [
      { "matcher": "db-agent", "hooks": [{ "type": "command", "command": "./setup-db.sh" }] }
    ],
    "SubagentStop": [
      { "hooks": [{ "type": "command", "command": "./cleanup.sh" }] }
    ]
  }
}
```

- 훅 커맨드는 stdin으로 JSON 입력을 받음 (`tool_input.command` 등)
- exit code 2 → 작업 차단 + stderr 메시지를 Claude에 피드백

---

## 디스플레이 & 실행

### `color`

```yaml
color: red      # 보안 감사 에이전트
color: blue     # 리서처
color: green    # 테스터
```

가능한 값: `red`, `blue`, `green`, `yellow`, `purple`, `orange`, `pink`, `cyan`

잘못된 값은 조용히 무시됨. 기능적 영향 없음.

### `background`

```yaml
background: true  # 백그라운드에서 독립 실행 (메인 세션 블로킹 안 함)
background: false # 기본값, 포그라운드 실행
```

- **포그라운드**: 메인 대화 블로킹, 권한 프롬프트/질문이 사용자에게 전달됨
- **백그라운드**: 동시 실행, 시작 전 필요한 권한을 미리 승인 → 미승인 요청은 자동 거부
- 실행 중 `Ctrl+B`로 백그라운드 전환 가능
- `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`로 비활성화 가능

### `initialPrompt`

```yaml
initialPrompt: "/src/auth/ 디렉토리 보안 감사 시작"
```

- `--agent` CLI 플래그로 에이전트를 **메인 세션**으로 실행할 때만 작동
- **서브에이전트로 호출될 때는 완전히 무시됨**
- 커맨드와 스킬이 처리됨 (예: `/` 명령 사용 가능)
- 사용자 프롬프트가 있으면 앞에 prepend됨

---

## 호출 방법

### 1. 자동 위임

Claude가 `description`을 보고 자동으로 적절한 에이전트에 위임.

### 2. 자연어 요청

```
Use the code-reviewer subagent to check my recent changes
```

### 3. @mention (확정적 호출)

```
@"code-reviewer (agent)" look at the auth changes
```

- `@` 입력 시 typeahead에서 에이전트 선택 (v2.2.0+)
- 파일 @mention과 동일한 방식
- Claude가 호출할 에이전트를 확정적으로 지정 (자동 판단이 아님)

### 4. 세션 전체를 에이전트로 실행

```bash
claude --agent code-reviewer
```

- 에이전트의 시스템 프롬프트가 기본 Claude Code 시스템 프롬프트를 **완전 대체**
- `CLAUDE.md` 및 프로젝트 메모리는 정상 로드됨
- `settings.json`에서 기본값 설정 가능:

```json
{ "agent": "code-reviewer" }
```

---

## 서브에이전트 관리

### `/agents` 명령

```
/agents
```

- **Running 탭**: 실행 중인 에이전트 확인/중지
- **Library 탭**: 생성/편집/삭제/조회
- CLI에서 목록만 보기: `claude agents`

### 서브에이전트 비활성화

```json
{
  "permissions": {
    "deny": ["Agent(Explore)", "Agent(my-custom-agent)"]
  }
}
```

또는 CLI: `claude --disallowedTools "Agent(Explore)"`

### 서브에이전트 재개

- 완료된 에이전트는 agent ID를 가짐
- `SendMessage` 도구로 재개 가능 (agent teams 활성화 시: `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`)
- 재개 시 이전 대화 전체를 유지한 채로 이어짐
- 트랜스크립트: `~/.claude/projects/{project}/{sessionId}/subagents/agent-{agentId}.jsonl`

### 자동 컴팩션

- 약 95% 용량에서 자동 컴팩션 트리거
- `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`로 조절 가능 (예: `50`)

---

## 실전 예시

### 보안 감사 에이전트 (읽기 전용)

```yaml
---
name: security-auditor
description: Performs security audits on authentication, authorization, input validation, and cryptography. Use when reviewing auth flows or before merging security-sensitive PRs.
model: opus
effort: high
tools: Read, Grep, Glob, Bash
disallowedTools: Write, Edit
maxTurns: 20
isolation: worktree
memory: project
color: red
skills:
  - cso
  - owasp-checklist
---

You are a senior security engineer...
```

### 빠른 리서치 에이전트

```yaml
---
name: researcher
description: Searches the web and documentation for technical information. Use for any research task that shouldn't pollute main context.
model: haiku
effort: low
tools: WebSearch, WebFetch, Read
maxTurns: 8
background: true
color: blue
---

You are a research assistant...
```

### DB 읽기 전용 에이전트 (훅으로 쿼리 검증)

```yaml
---
name: db-reader
description: Execute read-only database queries. Use when analyzing data or generating reports.
tools: Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate-readonly-query.sh"
---

You are a database analyst with read-only access.
Execute SELECT queries to answer questions about the data.
```

### 오케스트레이터 에이전트 (스폰 제한)

```yaml
---
name: coordinator
description: Coordinates work across specialized agents.
tools: Agent(worker, researcher), Read, Bash
---

You are a coordinator. Delegate to worker for implementation
and researcher for information gathering.
```

---

## 자주 빠지는 함정 정리

| 함정 | 설명 |
|------|------|
| `dontAsk` = 자동 승인으로 착각 | **자동 거부**임. 명시적으로 허용된 도구만 작동 |
| `tools: []` 의도치 않게 설정 | 모든 도구 차단됨, 순수 추론만 가능 |
| skills 자동 상속 기대 | 부모 스킬 안 넘어옴, 명시 필요 |
| `initialPrompt` 서브에이전트에서 기대 | `--agent` 메인 세션 전용, 서브에이전트에선 무시 |
| 부모가 `auto` 모드일 때 오버라이드 시도 | 불가, 부모 규칙 강제 상속 |
| git 없는 환경에서 `isolation: worktree` | graceful 실패, 에러 후 계속 실행 |
| `effort: max`를 Opus 외 모델에 | 조용히 무시됨 |
| 같은 도구가 tools와 disallowedTools 양쪽에 | disallowedTools가 이겨서 제거됨 |
| Plugin 에이전트에서 mcpServers/hooks/permissionMode | **무시됨**. `.claude/agents/`로 복사해야 함 |
| `allowed-tools:` 사용 (스킬 필드명) | 에이전트에서는 `tools:` 사용. 잘못 쓰면 **조용히 무시** → 전체 도구 상속 |
| 서브에이전트에서 서브에이전트 스폰 시도 | 불가. Agent 도구를 서브에이전트 tools에 넣어도 효과 없음 |
| 우선순위 혼동 | managed > CLI > project > user > plugin 순. CLI가 project보다 높음 |

---

## 전체 필드 한눈에 보기

| 필드 | 타입 | 기본값 | 역할 |
|------|------|--------|------|
| `name` | string | **필수** | 에이전트 식별자 (소문자+하이픈) |
| `description` | string | **필수** | 자동 위임 판단 기준 |
| `model` | string | `inherit` | 사용할 모델 (`sonnet`/`opus`/`haiku`/버전ID/`inherit`) |
| `effort` | string | 세션 상속 | 추론 노력 수준 (`low`/`medium`/`high`/`max`) |
| `tools` | string/list | 전체 상속 | 허용 도구 (콤마 구분, `Agent(type)` 구문 지원) |
| `disallowedTools` | string/list | 없음 | 차단 도구 목록 |
| `maxTurns` | int | 무제한 | 최대 실행 턴 수 |
| `isolation` | string | 없음 | `worktree`로 git worktree 격리 |
| `permissionMode` | string | 세션 상속 | 권한 승인 방식 |
| `background` | bool | `false` | 백그라운드 실행 여부 |
| `skills` | list | 없음 | 주입할 스킬 목록 (전체 내용 주입) |
| `memory` | string | 없음 | 영구 메모리 scope (`user`/`project`/`local`) |
| `mcpServers` | list | 세션 상속 | MCP 서버 (이름 참조 또는 인라인 정의) |
| `hooks` | object | 없음 | 라이프사이클 훅 (`PreToolUse`/`PostToolUse`/`Stop`) |
| `color` | string | 없음 | UI 색상 |
| `initialPrompt` | string | 없음 | `--agent` 메인 세션 전용 초기 프롬프트 |

---

## CLI에서 에이전트 정의 (JSON)

```bash
claude --agents '{
  "code-reviewer": {
    "description": "Expert code reviewer.",
    "prompt": "You are a senior code reviewer.",
    "tools": ["Read", "Grep", "Glob", "Bash"],
    "model": "sonnet"
  },
  "debugger": {
    "description": "Debugging specialist.",
    "prompt": "You are an expert debugger."
  }
}'
```

- `prompt` 필드가 마크다운 body (시스템 프롬프트) 역할
- 세션 종료 시 사라짐 (디스크에 저장 안 됨)
- 지원 필드: `description`, `prompt`, `tools`, `disallowedTools`, `model`, `permissionMode`, `mcpServers`, `hooks`, `maxTurns`, `skills`, `initialPrompt`, `memory`, `effort`, `background`, `isolation`, `color`

---

## 핵심 주의사항

- 서브에이전트는 메인 Claude Code 시스템 프롬프트가 **아닌**, 자신의 시스템 프롬프트 + 기본 환경정보만 받음
- 서브에이전트는 **다른 서브에이전트를 스폰할 수 없음**
- 에이전트 파일은 **세션 시작 시** 로드됨. 수동 추가 후에는 세션 재시작 또는 `/agents`로 즉시 로드
- 많은 서브에이전트가 상세 결과를 반환하면 메인 컨텍스트를 많이 소비 → 지속적 병렬 작업엔 agent teams 고려
