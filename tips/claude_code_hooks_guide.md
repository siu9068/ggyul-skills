# Claude Code Hooks 완전 정복

> 공식 문서 기준 검증 완료 (2026-04-13, 소스: [code.claude.com/docs/en/hooks](https://code.claude.com/docs/en/hooks), [hooks-guide](https://code.claude.com/docs/en/hooks-guide))

---

## Hooks란?

Claude Code 라이프사이클의 특정 시점에 **자동으로 실행되는** 사용자 정의 핸들러. LLM이 판단해서 실행하는 것이 아니라, 이벤트가 발생하면 **결정론적으로** 항상 실행된다.

**4가지 Hook 타입**:

| 타입 | 설명 | 실행 방식 |
|------|------|----------|
| `command` | 쉘 커맨드 실행 | stdin으로 JSON 입력, stdout/stderr/exit code로 결과 |
| `http` | HTTP POST 요청 | request body로 JSON 입력, response body로 결과 |
| `prompt` | LLM 단일 턴 평가 | Claude 모델이 yes/no 판단 반환 |
| `agent` | 서브에이전트 스폰 | Read/Grep/Glob 등 도구 사용 후 판단 반환 (최대 50턴) |

---

## 설정 위치 & Scope

| 위치 | Scope | 공유 가능 |
|------|-------|----------|
| `~/.claude/settings.json` | 모든 프로젝트 | 아니오 (로컬 머신) |
| `.claude/settings.json` | 단일 프로젝트 | 예 (git 커밋 가능) |
| `.claude/settings.local.json` | 단일 프로젝트 | 아니오 (gitignore됨) |
| Managed policy settings | 조직 전체 | 예 (관리자 제어) |
| Plugin `hooks/hooks.json` | 플러그인 활성화 시 | 예 (플러그인에 번들) |
| Skill/Agent frontmatter | 해당 컴포넌트 활성 중 | 예 (컴포넌트 파일에 정의) |

**설정 해상도**: Managed policy → User → Project → Local → Plugin → Skill/Agent 순으로 병합. `allowManagedHooksOnly` 설정 시 user/project/plugin 훅 차단 가능 (managed `enabledPlugins`의 플러그인 훅은 예외).

---

## 기본 구조

```json
{
  "hooks": {
    "이벤트이름": [
      {
        "matcher": "매칭 패턴",
        "hooks": [
          {
            "type": "command",
            "command": "실행할 커맨드"
          }
        ]
      }
    ]
  }
}
```

3단계 중첩:
1. **Hook Event**: 라이프사이클 시점 선택 (`PreToolUse`, `Stop` 등)
2. **Matcher Group**: 필터링 (`"Bash"`, `"Edit|Write"` 등)
3. **Hook Handler**: 실행할 핸들러 (command, http, prompt, agent)

---

## 전체 이벤트 목록 (26개)

### 세션 라이프사이클

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `SessionStart` | 세션 시작 또는 재개 | 아니오 | command만 |
| `SessionEnd` | 세션 종료 | 아니오 | command, http |
| `InstructionsLoaded` | CLAUDE.md 또는 rules 파일 로드 | 아니오 | command, http |
| `ConfigChange` | 설정 파일 변경 감지 | **예** | command, http |

### 프롬프트 & 턴

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `UserPromptSubmit` | 사용자 프롬프트 제출, Claude 처리 전 | **예** | 4종 모두 |
| `Stop` | Claude가 응답 완료 | **예** | 4종 모두 |
| `StopFailure` | API 에러로 턴 종료 | 아니오 | command, http |

### 도구 실행

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `PreToolUse` | 도구 실행 **전** | **예** | 4종 모두 |
| `PostToolUse` | 도구 성공 **후** | 아니오 | 4종 모두 |
| `PostToolUseFailure` | 도구 실패 **후** | 아니오 | 4종 모두 |
| `PermissionRequest` | 권한 대화상자 표시 직전 | **예** | 4종 모두 |
| `PermissionDenied` | auto 모드에서 도구 거부 | 아니오 | command, http |

### 서브에이전트 & 태스크

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `SubagentStart` | 서브에이전트 스폰 | 아니오 | command, http |
| `SubagentStop` | 서브에이전트 완료 | **예** | 4종 모두 |
| `TaskCreated` | TaskCreate로 태스크 생성 | **예** | 4종 모두 |
| `TaskCompleted` | 태스크 완료 처리 | **예** | 4종 모두 |
| `TeammateIdle` | Agent Team 팀원이 idle 상태 진입 직전 | **예** | command, http |

### 환경 & 파일

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `CwdChanged` | 작업 디렉토리 변경 (`cd`) | 아니오 | command만 |
| `FileChanged` | 감시 중인 파일 변경 | 아니오 | command만 |
| `WorktreeCreate` | worktree 생성 시 (기본 git 동작 대체) | **예** | command, http |
| `WorktreeRemove` | worktree 제거 시 | 아니오 | command, http |

### 컴팩션

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `PreCompact` | 컨텍스트 압축 전 | 아니오 | command, http |
| `PostCompact` | 컨텍스트 압축 후 | 아니오 | command, http |

### MCP Elicitation

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `Elicitation` | MCP 서버가 사용자 입력 요청 | **예** | command, http |
| `ElicitationResult` | 사용자가 MCP 입력에 응답 후, 서버 전송 전 | **예** | command, http |

### 알림

| 이벤트 | 발생 시점 | 차단 가능 | 지원 타입 |
|--------|----------|----------|----------|
| `Notification` | Claude Code가 알림 발송 | 아니오 | command, http |

---

## Matcher 패턴

### 평가 규칙

| Matcher 값 | 평가 방식 | 예시 |
|-----------|----------|------|
| `"*"`, `""`, 또는 생략 | 전체 매치 | 이벤트 발생 시 항상 실행 |
| 문자, 숫자, `_`, `\|`만 포함 | 정확한 문자열 (또는 `\|`로 구분된 목록) | `Bash`, `Edit\|Write` |
| 그 외 문자 포함 | JavaScript 정규표현식 | `^Notebook`, `mcp__memory__.*` |

### 이벤트별 Matcher 대상 필드

| 이벤트 | Matcher 대상 | 예시 |
|--------|-------------|------|
| `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest`, `PermissionDenied` | 도구 이름 | `Bash`, `Edit\|Write`, `mcp__.*` |
| `SessionStart` | 시작 방식 | `startup`, `resume`, `clear`, `compact` |
| `SessionEnd` | 종료 이유 | `clear`, `resume`, `logout`, `prompt_input_exit`, `bypass_permissions_disabled`, `other` |
| `Notification` | 알림 타입 | `permission_prompt`, `idle_prompt`, `auth_success`, `elicitation_dialog` |
| `SubagentStart`, `SubagentStop` | 에이전트 타입 | `Bash`, `Explore`, `Plan`, 커스텀 에이전트 이름 |
| `PreCompact`, `PostCompact` | 트리거 방식 | `manual`, `auto` |
| `ConfigChange` | 설정 소스 | `user_settings`, `project_settings`, `local_settings`, `policy_settings`, `skills` |
| `StopFailure` | 에러 타입 | `rate_limit`, `authentication_failed`, `billing_error`, `invalid_request`, `server_error`, `max_output_tokens`, `unknown` |
| `InstructionsLoaded` | 로드 이유 | `session_start`, `nested_traversal`, `path_glob_match`, `include`, `compact` |
| `Elicitation`, `ElicitationResult` | MCP 서버 이름 | 설정된 MCP 서버 이름 |
| `FileChanged` | 감시할 파일명 (리터럴, `\|` 구분) | `.envrc\|.env` |
| `UserPromptSubmit`, `Stop`, `TeammateIdle`, `TaskCreated`, `TaskCompleted`, `WorktreeCreate`, `WorktreeRemove`, `CwdChanged` | Matcher 미지원 | 항상 모든 발생에서 실행 |

### `if` 필드 (세밀한 필터링)

Matcher는 그룹 레벨에서 도구 이름만 필터링. `if`는 핸들러 레벨에서 **도구 이름 + 인자**를 함께 필터링:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(git *)",
            "command": "./scripts/check-git-policy.sh"
          }
        ]
      }
    ]
  }
}
```

- [Permission rule syntax](https://code.claude.com/docs/en/permissions) 사용
- `"Bash(git *)"` → git 명령만, `"Edit(*.ts)"` → TypeScript 파일만
- **도구 이벤트에서만 작동**: `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest`, `PermissionDenied`
- 다른 이벤트에 `if`를 설정하면 **훅이 절대 실행되지 않음**

### MCP 도구 매칭

MCP 도구 이름 패턴: `mcp__<서버>__<도구>`

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "mcp__memory__.*",
        "hooks": [{ "type": "command", "command": "echo 'Memory op' >> ~/mcp.log" }]
      },
      {
        "matcher": "mcp__.*__write.*",
        "hooks": [{ "type": "command", "command": "./validate-mcp-write.py" }]
      }
    ]
  }
}
```

> **주의**: `mcp__memory`처럼 `.*` 없이 쓰면 문자+언더스코어만 포함 → 정확한 문자열 비교가 되어 아무것도 매칭 안 됨.

---

## 공통 입력 필드 (모든 이벤트)

모든 이벤트의 JSON 입력에 포함되는 필드:

| 필드 | 설명 |
|------|------|
| `session_id` | 현재 세션 식별자 |
| `transcript_path` | 대화 JSON 파일 경로 |
| `cwd` | 훅 실행 시 작업 디렉토리 |
| `permission_mode` | 현재 권한 모드 (`"default"`, `"plan"`, `"acceptEdits"`, `"auto"`, `"dontAsk"`, `"bypassPermissions"`) — 일부 이벤트에서만 포함 |
| `hook_event_name` | 발생한 이벤트 이름 |

`--agent` 또는 서브에이전트 내부에서 실행 시 추가 필드:

| 필드 | 설명 |
|------|------|
| `agent_id` | 서브에이전트 고유 식별자 (서브에이전트 내부에서만) |
| `agent_type` | 에이전트 이름 (예: `"Explore"`, `"security-reviewer"`) |

---

## Exit Code 규칙

| Exit Code | 의미 | 동작 |
|-----------|------|------|
| **0** | 성공 | stdout의 JSON 파싱. 대부분 이벤트에서 작업 진행 |
| **2** | 차단 에러 | stderr를 Claude에 피드백. stdout JSON 무시. 차단 가능 이벤트만 실제 차단 |
| **기타** | 비차단 에러 | stderr 첫 줄이 트랜스크립트에 표시. 작업 계속 진행 |

> **핵심**: Exit code 1은 차단하지 **않는다**. 정책 강제가 목적이면 반드시 `exit 2` 사용. 예외: `WorktreeCreate`는 모든 비정상 exit code가 생성 실패를 유발.

### 이벤트별 Exit Code 2 동작

**차단 가능 이벤트**:

| 이벤트 | Exit 2 효과 |
|--------|-----------|
| `PreToolUse` | 도구 호출 차단 |
| `PermissionRequest` | 권한 거부 |
| `UserPromptSubmit` | 프롬프트 처리 차단 + 프롬프트 삭제 |
| `Stop` | Claude 정지 방지, 대화 계속 |
| `SubagentStop` | 서브에이전트 정지 방지 |
| `TeammateIdle` | 팀원 idle 방지 (계속 작업) |
| `TaskCreated` | 태스크 생성 롤백 |
| `TaskCompleted` | 태스크 완료 방지 |
| `ConfigChange` | 설정 변경 적용 차단 (`policy_settings` 제외) |
| `Elicitation` | Elicitation 거부 |
| `ElicitationResult` | 응답 차단 (action이 decline으로 변경) |
| `WorktreeCreate` | 모든 비정상 exit code가 worktree 생성 실패 유발 |

**차단 불가 이벤트** (exit 2의 효과):

| 이벤트 | 동작 |
|--------|------|
| `PostToolUse` | stderr를 Claude에 표시 (도구는 이미 실행됨) |
| `PostToolUseFailure` | stderr를 Claude에 표시 |
| `PermissionDenied` | exit code/stderr 무시. JSON `retry: true`만 유효 |
| `StopFailure` | 출력/exit code 완전 무시 |
| `Notification`, `SubagentStart`, `SessionStart`, `SessionEnd`, `CwdChanged`, `FileChanged`, `PreCompact`, `PostCompact` | stderr를 사용자에게만 표시 |
| `WorktreeRemove` | 디버그 모드에서만 로그 |
| `InstructionsLoaded` | exit code 무시 |

---

## JSON 출력

Exit code만으로는 허용/차단 두 가지뿐. 더 세밀한 제어를 위해 **exit 0 + stdout JSON** 사용.

> **중요**: exit 2와 JSON을 혼용하지 말 것. Exit 2일 때 stdout JSON은 무시된다.

### 공통 JSON 필드

| 필드 | 기본값 | 설명 |
|------|--------|------|
| `continue` | `true` | `false`면 Claude가 완전히 중지. 이벤트별 decision보다 우선 |
| `stopReason` | 없음 | `continue: false`일 때 사용자에게 표시. Claude에는 안 보임 |
| `suppressOutput` | `false` | `true`면 stdout을 디버그 로그에서 생략 |
| `systemMessage` | 없음 | 사용자에게 표시되는 경고 메시지 |

**전체 중지 예시**:

```json
{ "continue": false, "stopReason": "빌드 실패, 에러 수정 후 계속하세요" }
```

> **출력 제한**: `additionalContext`, `systemMessage`, 또는 plain stdout으로 주입되는 내용은 **10,000자** 제한. 초과 시 파일로 저장되고 미리보기+경로로 대체.

### Decision Control 패턴 요약

| 이벤트 | 패턴 | 주요 필드 |
|--------|------|----------|
| `PreToolUse` | `hookSpecificOutput` | `permissionDecision` (allow/deny/ask/defer), `permissionDecisionReason`, `updatedInput`, `additionalContext` |
| `PermissionRequest` | `hookSpecificOutput.decision` | `behavior` (allow/deny), `updatedInput`, `updatedPermissions`, `message`, `interrupt` |
| `PermissionDenied` | `hookSpecificOutput` | `retry: true` (모델에 재시도 허용 알림) |
| `PostToolUse` | top-level + `hookSpecificOutput` | `decision`, `reason` (top-level); `additionalContext`, `updatedMCPToolOutput` (`hookSpecificOutput` 내부) |
| `PostToolUseFailure` | `hookSpecificOutput` | `additionalContext` |
| `UserPromptSubmit` | top-level + `hookSpecificOutput` | `decision`, `reason` (top-level); `additionalContext`, `sessionTitle` (`hookSpecificOutput` 내부) |
| `Stop`, `SubagentStop` | top-level | `decision: "block"`, `reason` |
| `ConfigChange` | top-level | `decision: "block"`, `reason` |
| `SessionStart` | `hookSpecificOutput` | `additionalContext` (stdout도 컨텍스트에 추가됨) |
| `WorktreeCreate` | stdout (경로) / `hookSpecificOutput` | `worktreePath` (HTTP 훅) |
| `Elicitation`, `ElicitationResult` | `hookSpecificOutput` | `action` (accept/decline/cancel), `content` |
| `TeammateIdle`, `TaskCreated`, `TaskCompleted` | exit code / `continue` | exit 2로 차단 + stderr 피드백, 또는 `continue: false`로 팀원 완전 중지 |
| 기타 (Notification, SubagentStart 등) | 없음 | Decision control 없음. 부수 효과만 |

---

## 이벤트별 상세

### SessionStart

세션 시작 또는 재개 시 발생. **command 타입만** 지원.

**Matcher**: `startup`, `resume`, `clear`, `compact`

**입력 JSON**:

```json
{
  "session_id": "abc123",
  "transcript_path": "/Users/.../.claude/projects/.../transcript.jsonl",
  "cwd": "/Users/my-project",
  "hook_event_name": "SessionStart",
  "source": "startup",
  "model": "claude-sonnet-4-6"
}
```

| 필드 | 설명 |
|------|------|
| `source` | `"startup"`, `"resume"`, `"clear"`, `"compact"` |
| `model` | 모델 식별자 |
| `agent_type` | `claude --agent <name>` 사용 시 (선택) |

**출력**: stdout 텍스트가 Claude 컨텍스트에 추가됨. `hookSpecificOutput.additionalContext`도 사용 가능.

**특수**: `CLAUDE_ENV_FILE` 환경변수 접근 가능 (환경변수 영속화용).

**활용 예시 — 컴팩션 후 컨텍스트 재주입**:

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "compact",
        "hooks": [
          {
            "type": "command",
            "command": "echo 'Reminder: use Bun, not npm. Run bun test before committing.'"
          }
        ]
      }
    ]
  }
}
```

### UserPromptSubmit

사용자 프롬프트 제출 후 Claude 처리 전.

**Matcher**: 미지원 (항상 실행)

**입력 JSON**:

```json
{
  "session_id": "abc123",
  "cwd": "/Users/my-project",
  "permission_mode": "default",
  "hook_event_name": "UserPromptSubmit",
  "prompt": "Write a function to calculate factorial"
}
```

**Decision control**:

| 필드 | 위치 | 설명 |
|------|------|------|
| `decision` | top-level | `"block"` → 처리 차단 + 프롬프트 삭제 |
| `reason` | top-level | 차단 시 사용자에게 표시 (컨텍스트에 추가 안 됨) |
| `additionalContext` | `hookSpecificOutput` | Claude 컨텍스트에 추가 |
| `sessionTitle` | `hookSpecificOutput` | 세션 제목 설정 (`/rename`과 동일) |

```json
{
  "decision": "block",
  "reason": "프롬프트에 민감 정보 포함",
  "hookSpecificOutput": {
    "hookEventName": "UserPromptSubmit",
    "additionalContext": "추가 컨텍스트",
    "sessionTitle": "세션 제목"
  }
}
```

stdout 텍스트도 exit 0 시 컨텍스트에 추가됨.

### PreToolUse

도구 파라미터 생성 후, 실행 전.

**Matcher**: 도구 이름 (`Bash`, `Edit`, `Write`, `Read`, `Glob`, `Grep`, `Agent`, `WebFetch`, `WebSearch`, `AskUserQuestion`, `ExitPlanMode`, MCP 도구명)

**입력 JSON**:

```json
{
  "session_id": "abc123",
  "cwd": "/Users/my-project",
  "permission_mode": "default",
  "hook_event_name": "PreToolUse",
  "tool_name": "Bash",
  "tool_input": { "command": "npm test" },
  "tool_use_id": "toolu_abc123"
}
```

**도구별 `tool_input` 스키마**:

| 도구 | 주요 필드 |
|------|----------|
| `Bash` | `command`, `description`(선택), `timeout`(선택), `run_in_background` |
| `Write` | `file_path`, `content` |
| `Edit` | `file_path`, `old_string`, `new_string`, `replace_all` |
| `Read` | `file_path`, `offset`(선택), `limit`(선택) |
| `Glob` | `pattern`, `path`(선택) |
| `Grep` | `pattern`, `path`(선택), `glob`(선택), `output_mode`(선택), `-i`, `multiline` |
| `WebFetch` | `url`, `prompt` |
| `WebSearch` | `query`, `allowed_domains`(선택), `blocked_domains`(선택) |
| `Agent` | `prompt`, `description`, `subagent_type`, `model`(선택) |
| `AskUserQuestion` | `questions` (배열: `{question, header, options, multiSelect}`), `answers`(선택) |

**Decision control** (`hookSpecificOutput`):

| 필드 | 설명 |
|------|------|
| `permissionDecision` | `"allow"` (권한 프롬프트 생략), `"deny"` (도구 호출 차단), `"ask"` (사용자에게 확인), `"defer"` (`-p` 모드 전용, 프로세스 종료 후 나중에 재개) |
| `permissionDecisionReason` | allow/ask: 사용자에게 표시. deny: Claude에 표시. defer: 무시 |
| `updatedInput` | 도구 입력 전체를 교체 (실행 전 수정) |
| `additionalContext` | 도구 실행 전 Claude 컨텍스트에 추가 |

**복수 훅 우선순위**: `deny` > `defer` > `ask` > `allow`

> **주의**: `"allow"`를 반환해도 deny rule은 여전히 적용됨. 훅은 제한을 강화할 수 있지만, permission rule보다 느슨하게 만들 수는 없음.

> **Deprecated**: 이전 버전에서는 top-level `decision`/`reason` 필드를 사용 (`"approve"` → `"allow"`, `"block"` → `"deny"` 매핑). 현재는 `hookSpecificOutput.permissionDecision` 사용 권장.

**예시 — 위험한 커맨드 차단**:

```bash
#!/bin/bash
# block-rm.sh
COMMAND=$(jq -r '.tool_input.command')

if echo "$COMMAND" | grep -q 'rm -rf'; then
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: "Destructive command blocked by hook"
    }
  }'
else
  exit 0
fi
```

### PermissionRequest

권한 대화상자 표시 직전.

**Matcher**: 도구 이름

**입력 JSON**:

```json
{
  "session_id": "abc123",
  "cwd": "/Users/my-project",
  "permission_mode": "default",
  "hook_event_name": "PermissionRequest",
  "tool_name": "Bash",
  "tool_input": { "command": "rm -rf node_modules" },
  "permission_suggestions": [
    {
      "type": "addRules",
      "rules": [{ "toolName": "Bash", "ruleContent": "rm -rf node_modules" }],
      "behavior": "allow",
      "destination": "localSettings"
    }
  ]
}
```

**Decision control** (`hookSpecificOutput.decision`):

| 필드 | 설명 |
|------|------|
| `behavior` | `"allow"` 또는 `"deny"` |
| `updatedInput` | allow 시: 도구 입력 교체 |
| `updatedPermissions` | allow 시: 권한 업데이트 배열 |
| `message` | deny 시: Claude에 거부 이유 전달 |
| `interrupt` | deny + `true`: Claude 완전 중지 |

**`updatedPermissions` 타입**: `addRules`, `replaceRules`, `removeRules`, `setMode`, `addDirectories`, `removeDirectories`

**`destination`**: `session`, `localSettings`, `projectSettings`, `userSettings`

> **참고**: non-interactive 모드(`-p`)에서는 PermissionRequest가 **발생하지 않음**. 자동화된 권한 결정은 `PreToolUse` 훅 사용.

**예시 — ExitPlanMode 자동 승인**:

```json
{
  "hooks": {
    "PermissionRequest": [
      {
        "matcher": "ExitPlanMode",
        "hooks": [
          {
            "type": "command",
            "command": "echo '{\"hookSpecificOutput\": {\"hookEventName\": \"PermissionRequest\", \"decision\": {\"behavior\": \"allow\"}}}'"
          }
        ]
      }
    ]
  }
}
```

### PermissionDenied

auto 모드 분류기가 도구 호출을 거부했을 때. 수동 거부, PreToolUse 차단, deny rule 매칭 시에는 발생하지 않음.

**Matcher**: 도구 이름

**입력 JSON**:

```json
{
  "hook_event_name": "PermissionDenied",
  "tool_name": "Bash",
  "tool_input": { "command": "sudo rm -rf /" },
  "tool_use_id": "toolu_abc",
  "reason": "Command appears destructive"
}
```

**Decision control**: exit code와 stderr는 무시됨. 유일한 제어:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PermissionDenied",
    "retry": true
  }
}
```

`retry: true` → 모델에 재시도 허용 알림 (거부 자체는 취소 안 됨).

### PostToolUse

도구 성공 실행 후.

**Matcher**: 도구 이름

**입력 JSON**:

```json
{
  "hook_event_name": "PostToolUse",
  "tool_name": "Edit",
  "tool_input": { "file_path": "src/app.ts", "old_string": "...", "new_string": "..." },
  "tool_response": "File edited successfully",
  "tool_use_id": "toolu_abc"
}
```

**Decision control**:

| 필드 | 위치 | 설명 |
|------|------|------|
| `decision` | top-level | `"block"` → Claude에 이유를 전달 (도구는 이미 실행됨) |
| `reason` | top-level | 차단 시 Claude에 표시 |
| `additionalContext` | `hookSpecificOutput` | Claude에 추가 컨텍스트 |
| `updatedMCPToolOutput` | `hookSpecificOutput` | MCP 도구 전용: 도구 출력 교체 |

```json
{
  "decision": "block",
  "reason": "린터 에러 발견",
  "hookSpecificOutput": {
    "hookEventName": "PostToolUse",
    "additionalContext": "ESLint: 3 errors found in src/app.ts"
  }
}
```

**예시 — 파일 편집 후 자동 포맷팅**:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r '.tool_input.file_path' | xargs npx prettier --write"
          }
        ]
      }
    ]
  }
}
```

### PostToolUseFailure

도구 실행 실패 후.

**Matcher**: 도구 이름

**입력 JSON**:

```json
{
  "hook_event_name": "PostToolUseFailure",
  "tool_name": "Bash",
  "tool_input": { "command": "npm test" },
  "tool_use_id": "toolu_abc",
  "error": "Command failed with exit code 1",
  "is_interrupt": false
}
```

**Decision control**: `hookSpecificOutput.additionalContext`만 가능.

### Stop

메인 Claude 에이전트가 응답 완료 시. 사용자 인터럽트에서는 발생 안 됨. API 에러는 `StopFailure` 발생.

**Matcher**: 미지원 (항상 실행)

**입력 JSON**:

```json
{
  "hook_event_name": "Stop",
  "stop_hook_active": false,
  "last_assistant_message": "작업을 완료했습니다."
}
```

**Decision control**:

| 필드 | 설명 |
|------|------|
| `decision` | `"block"` → Claude 정지 방지 |
| `reason` | 차단 시 Claude에 계속해야 할 이유 전달 (필수) |

> **무한 루프 방지**: `stop_hook_active`가 `true`이면 이미 Stop 훅에 의해 계속된 상태. 이때는 `exit 0`으로 정지 허용:

```bash
#!/bin/bash
INPUT=$(cat)
if [ "$(echo "$INPUT" | jq -r '.stop_hook_active')" = "true" ]; then
  exit 0  # 정지 허용
fi
# ... 나머지 훅 로직
```

### StopFailure

API 에러로 턴 종료 시. **출력과 exit code 완전 무시됨**.

**Matcher**: 에러 타입 (`rate_limit`, `authentication_failed`, `billing_error`, `invalid_request`, `server_error`, `max_output_tokens`, `unknown`)

**입력 JSON**:

```json
{
  "hook_event_name": "StopFailure",
  "error": "rate_limit",
  "error_details": "Rate limit exceeded",
  "last_assistant_message": "..."
}
```

### SubagentStart

서브에이전트 스폰 시.

**Matcher**: 에이전트 타입 (`Bash`, `Explore`, `Plan`, 커스텀 에이전트 이름)

**입력 JSON**:

```json
{
  "hook_event_name": "SubagentStart",
  "agent_id": "agent_abc",
  "agent_type": "security-reviewer"
}
```

**Decision control**: 생성 차단 불가. `additionalContext` 반환 시 서브에이전트에 주입됨.

### SubagentStop

서브에이전트 완료 시.

**Matcher**: 에이전트 타입

**입력 JSON**:

```json
{
  "hook_event_name": "SubagentStop",
  "stop_hook_active": false,
  "agent_id": "agent_abc",
  "agent_type": "security-reviewer",
  "agent_transcript_path": "~/.claude/projects/.../subagents/agent-abc.jsonl",
  "last_assistant_message": "보안 감사 완료, 취약점 2건 발견"
}
```

**Decision control**: Stop과 동일 (`decision: "block"` + `reason`).

### TaskCreated

TaskCreate 도구로 태스크 생성 시.

**Matcher**: 미지원

**입력 JSON**:

```json
{
  "hook_event_name": "TaskCreated",
  "task_id": "task_abc",
  "task_subject": "Implement auth module",
  "task_description": "...",
  "teammate_name": "worker-1",
  "team_name": "dev-team"
}
```

**Decision control**: exit 2로 태스크 생성 롤백. `continue: false`로 팀원 완전 중지.

### TaskCompleted

태스크 완료 처리 시 (TaskUpdate 또는 팀원 종료 시 진행 중 태스크 자동 완료).

**Matcher**: 미지원

**입력**: TaskCreated와 동일 필드.

**Decision control**: exit 2로 완료 방지. `continue: false`로 팀원 완전 중지.

### TeammateIdle

Agent Team 팀원이 idle 상태 진입 직전.

**Matcher**: 미지원

**입력 JSON**:

```json
{
  "hook_event_name": "TeammateIdle",
  "teammate_name": "worker-1",
  "team_name": "dev-team"
}
```

**Decision control**: exit 2로 idle 방지 (stderr 피드백, 팀원 계속 작업). `continue: false`로 팀원 완전 중지.

### Notification

Claude Code가 알림 발송 시.

**Matcher**: 알림 타입 (`permission_prompt`, `idle_prompt`, `auth_success`, `elicitation_dialog`)

**입력 JSON**:

```json
{
  "hook_event_name": "Notification",
  "message": "Claude Code needs your attention",
  "title": "Permission Required",
  "notification_type": "permission_prompt"
}
```

**Decision control**: 차단/수정 불가. `additionalContext` 반환 가능.

**예시 — 데스크톱 알림 (macOS)**:

```json
{
  "hooks": {
    "Notification": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "osascript -e 'display notification \"Claude Code needs your attention\" with title \"Claude Code\"'"
          }
        ]
      }
    ]
  }
}
```

### InstructionsLoaded

CLAUDE.md 또는 `.claude/rules/*.md` 파일이 컨텍스트에 로드될 때.

**Matcher**: 로드 이유 (`session_start`, `nested_traversal`, `path_glob_match`, `include`, `compact`)

**입력 JSON**:

```json
{
  "hook_event_name": "InstructionsLoaded",
  "file_path": "/Users/my-project/CLAUDE.md",
  "memory_type": "Project",
  "load_reason": "session_start",
  "globs": ["src/**/*.ts"],
  "trigger_file_path": "/Users/my-project/src/app.ts",
  "parent_file_path": "/Users/my-project/CLAUDE.md"
}
```

| 필드 | 설명 |
|------|------|
| `file_path` | 로드된 파일의 절대 경로 |
| `memory_type` | `"User"`, `"Project"`, `"Local"`, `"Managed"` |
| `load_reason` | 로드 이유 |
| `globs` | frontmatter의 path glob 패턴 (`path_glob_match` 전용) |
| `trigger_file_path` | 이 로드를 트리거한 경로 (lazy load) |
| `parent_file_path` | 부모 instruction 파일 (`include` 로드) |

**Decision control**: 없음. 차단/수정 불가. 관찰 전용.

### ConfigChange

세션 중 설정 파일 변경 감지 시.

**Matcher**: `user_settings`, `project_settings`, `local_settings`, `policy_settings`, `skills`

**입력 JSON**:

```json
{
  "hook_event_name": "ConfigChange",
  "source": "project_settings",
  "file_path": "/Users/my-project/.claude/settings.json"
}
```

**Decision control**: `decision: "block"` → 설정 변경 적용 차단 (`reason` 포함). **단, `policy_settings`는 차단 불가** (로깅용으로만 발생).

### CwdChanged

작업 디렉토리 변경 시. **command 타입만** 지원.

**Matcher**: 미지원 (항상 실행)

**입력 JSON**:

```json
{
  "hook_event_name": "CwdChanged",
  "old_cwd": "/Users/my-project",
  "new_cwd": "/Users/my-project/packages/core"
}
```

**출력**: `watchPaths` 배열로 FileChanged 감시 목록 업데이트 가능.

**특수**: `CLAUDE_ENV_FILE` 접근 가능.

**활용 예시 — direnv 연동**:

```json
{
  "hooks": {
    "CwdChanged": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "direnv export bash >> \"$CLAUDE_ENV_FILE\""
          }
        ]
      }
    ]
  }
}
```

### FileChanged

감시 중인 파일 변경 시. **command 타입만** 지원.

**Matcher**: 감시할 파일명 (리터럴, `|`로 구분). 정규표현식이 아니라 **리터럴 파일명 목록**으로 분할됨.

**입력 JSON**:

```json
{
  "hook_event_name": "FileChanged",
  "file_path": "/Users/my-project/.envrc",
  "event": "change"
}
```

| `event` 값 | 의미 |
|------------|------|
| `"change"` | 파일 수정 |
| `"add"` | 파일 생성 |
| `"unlink"` | 파일 삭제 |

**출력**: `watchPaths` 배열로 동적 감시 목록 업데이트.

**특수**: `CLAUDE_ENV_FILE` 접근 가능.

### WorktreeCreate

`claude --worktree` 또는 `isolation: "worktree"` 서브에이전트 시. **기본 git 동작을 대체함**.

**Matcher**: 미지원

**입력 JSON**:

```json
{
  "hook_event_name": "WorktreeCreate",
  "name": "feature-auth"
}
```

**출력**: 생성된 worktree의 **절대 경로**를 반환해야 함.
- Command 훅: stdout에 경로 출력
- HTTP 훅: `hookSpecificOutput.worktreePath`

> **주의**: 모든 비정상 exit code가 worktree 생성 실패를 유발. `.worktreeinclude`는 이 훅 사용 시 처리되지 않음.

### WorktreeRemove

세션 종료 또는 서브에이전트 완료 시 worktree 제거.

**Matcher**: 미지원

**입력 JSON**:

```json
{
  "hook_event_name": "WorktreeRemove",
  "worktree_path": "/Users/my-project/.git/worktrees/feature-auth"
}
```

**Decision control**: 없음. 제거 차단 불가. 실패는 디버그 모드에서만 로그.

### PreCompact / PostCompact

컨텍스트 압축 전/후.

**Matcher**: `manual` (`/compact` 명령) 또는 `auto` (컨텍스트 윈도우 가득 참)

**PreCompact 입력**:

```json
{
  "hook_event_name": "PreCompact",
  "trigger": "auto",
  "custom_instructions": ""
}
```

**PostCompact 입력**:

```json
{
  "hook_event_name": "PostCompact",
  "trigger": "auto",
  "compact_summary": "대화 요약 내용..."
}
```

**Decision control**: 없음.

### Elicitation

MCP 서버가 도구 실행 중 사용자 입력을 요청할 때.

**Matcher**: MCP 서버 이름

**입력 JSON**:

```json
{
  "hook_event_name": "Elicitation",
  "mcp_server_name": "my-server",
  "message": "Please enter your API key",
  "mode": "form",
  "elicitation_id": "elicit_abc",
  "requested_schema": { "type": "object", "properties": { "api_key": { "type": "string" } } }
}
```

**Decision control** (`hookSpecificOutput`):

| 필드 | 값 | 설명 |
|------|---|------|
| `action` | `accept`, `decline`, `cancel` | 응답 액션 |
| `content` | object | 폼 필드 값 (`accept`만) |

Exit 2 → elicitation 거부.

### ElicitationResult

사용자가 MCP elicitation에 응답 후, 서버 전송 전.

**Matcher**: MCP 서버 이름

**입력 JSON**:

```json
{
  "hook_event_name": "ElicitationResult",
  "mcp_server_name": "my-server",
  "action": "accept",
  "content": { "api_key": "sk-..." },
  "mode": "form",
  "elicitation_id": "elicit_abc"
}
```

**Decision control**: `hookSpecificOutput`로 action/content 오버라이드 가능. Exit 2 → action이 `decline`으로 변경.

### SessionEnd

세션 종료 시.

**Matcher**: 종료 이유 (`clear`, `resume`, `logout`, `prompt_input_exit`, `bypass_permissions_disabled`, `other`)

**입력 JSON**:

```json
{
  "hook_event_name": "SessionEnd",
  "reason": "prompt_input_exit"
}
```

**Decision control**: 없음. 종료 차단 불가.

> **기본 타임아웃**: 1.5초 (매우 짧음). `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`로 오버라이드 가능.

---

## Hook Handler 설정 필드

### 공통 필드 (모든 타입)

| 필드 | 필수 | 설명 |
|------|------|------|
| `type` | 예 | `"command"`, `"http"`, `"prompt"`, `"agent"` |
| `if` | 아니오 | Permission rule syntax 필터 (도구 이벤트만) |
| `timeout` | 아니오 | 초 단위. 기본값: command 600, prompt 30, agent 60 |
| `statusMessage` | 아니오 | 훅 실행 중 표시되는 커스텀 스피너 메시지 |
| `once` | 아니오 | `true`면 세션당 1회만 실행 후 제거 (스킬 전용, 에이전트 아님) |

### Command Hook 전용 필드

| 필드 | 필수 | 설명 |
|------|------|------|
| `command` | 예 | 실행할 쉘 커맨드 |
| `async` | 아니오 | `true`면 백그라운드 실행 (논블로킹) |
| `shell` | 아니오 | `"bash"` (기본) 또는 `"powershell"` (Windows) |

### HTTP Hook 전용 필드

| 필드 | 필수 | 설명 |
|------|------|------|
| `url` | 예 | POST 요청 URL |
| `headers` | 아니오 | HTTP 헤더 (key-value). 값에 `$VAR_NAME` / `${VAR_NAME}` 환경변수 보간 지원 |
| `allowedEnvVars` | 아니오 | 보간 허용 환경변수 목록. 미등록 변수는 빈 문자열로 대체 |

**HTTP 응답 처리**:

| 상태 | 동작 |
|------|------|
| 2xx + 빈 body | 성공 (exit 0 등가) |
| 2xx + plain text | 성공, 텍스트가 컨텍스트에 추가 |
| 2xx + JSON body | 성공, 표준 JSON 출력으로 파싱 |
| non-2xx | 비차단 에러, 실행 계속 |
| 연결 실패/타임아웃 | 비차단 에러, 실행 계속 |

> **중요**: HTTP 훅은 상태 코드만으로는 차단 불가. 차단하려면 2xx + JSON body에 decision 필드 포함 필요.

### Prompt Hook 전용 필드

| 필드 | 필수 | 설명 |
|------|------|------|
| `prompt` | 예 | 모델에 보낼 프롬프트. `$ARGUMENTS`로 훅 입력 JSON 주입 |
| `model` | 아니오 | 사용할 모델 (기본: 빠른 모델) |

**응답 스키마** (LLM이 반환):

```json
{
  "ok": true,
  "reason": "설명 (ok가 false일 때 필수)"
}
```

- `ok: true` → 작업 진행
- `ok: false` → 작업 차단, `reason`이 Claude에 피드백

**지원 이벤트** (9개): `PermissionRequest`, `PostToolUse`, `PostToolUseFailure`, `PreToolUse`, `Stop`, `SubagentStop`, `TaskCompleted`, `TaskCreated`, `UserPromptSubmit`

### Agent Hook 전용 필드

| 필드 | 필수 | 설명 |
|------|------|------|
| `prompt` | 예 | 검증할 내용을 설명하는 프롬프트. `$ARGUMENTS` 사용 가능 |
| `model` | 아니오 | 사용할 모델 (기본: 빠른 모델) |

- Read, Grep, Glob 등 도구 접근 가능
- 최대 50턴
- 기본 타임아웃: 60초
- 동일한 `ok`/`reason` 응답 포맷
- 동일한 9개 이벤트 지원

**Prompt vs Agent 선택 기준**:
- **Prompt**: 훅 입력 데이터만으로 판단 가능할 때 (빠르고 저렴)
- **Agent**: 파일 시스템 상태 확인이 필요할 때 (코드 검증, 테스트 확인 등)

---

## 비동기 훅 (Async)

`"async": true` 설정 시 백그라운드 실행. **command 타입만 지원**.

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "async": true,
            "command": "./scripts/log-command.sh"
          }
        ]
      }
    ]
  }
}
```

**동작**:
- 훅이 백그라운드에서 시작, Claude는 즉시 계속 진행
- 동일한 JSON 입력을 stdin으로 받음
- **도구 호출 차단이나 결정 반환 불가** (이미 작업 진행됨)
- 출력은 **다음 대화 턴**에서 `systemMessage` 또는 `additionalContext`로 전달
- 완료 알림은 기본 숨김 (`--verbose` 또는 `Ctrl+O`로 활성화)
- 기본 타임아웃: 동기 훅과 동일 (10분)
- 각 실행은 별도 프로세스 (중복 제거 없음)

**제한**:
- command 타입만 async 지원
- 차단/결정 반환 불가
- 출력이 다음 턴까지 지연됨
- idle 상태면 출력 전달 대기

---

## 환경변수

| 변수 | 설명 | 사용 가능 이벤트 |
|------|------|----------------|
| `$CLAUDE_PROJECT_DIR` | 프로젝트 루트 디렉토리 | 모든 훅 |
| `${CLAUDE_PLUGIN_ROOT}` | 플러그인 설치 디렉토리 | 플러그인 훅 |
| `${CLAUDE_PLUGIN_DATA}` | 플러그인 영속 데이터 디렉토리 | 플러그인 훅 |
| `$CLAUDE_CODE_REMOTE` | 원격 웹 환경에서 `"true"` 설정 | 모든 훅 |
| `$CLAUDE_ENV_FILE` | 환경변수 영속화 파일 경로 | SessionStart, CwdChanged, FileChanged만 |

**`CLAUDE_ENV_FILE` 활용**: `export` 문을 파일에 기록하면 이후 Bash 명령에서 해당 환경변수가 적용됨:

```bash
#!/bin/bash
# SessionStart hook: 프로젝트별 환경변수 설정
echo 'export NODE_ENV=development' >> "$CLAUDE_ENV_FILE"
echo 'export DATABASE_URL=postgresql://localhost/mydb' >> "$CLAUDE_ENV_FILE"
```

### 스크립트 경로 참조

스크립트 경로에는 `$CLAUDE_PROJECT_DIR`을 사용하여 작업 디렉토리와 무관하게 참조:

```json
{
  "type": "command",
  "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check-style.sh"
}
```

> **따옴표 필수**: 공백이 포함된 경로를 처리하기 위해 `"$CLAUDE_PROJECT_DIR"` 전체를 따옴표로 감쌈.

---

## Skill/Agent Frontmatter에서의 훅

스킬과 에이전트의 YAML frontmatter에 직접 정의 가능. 해당 컴포넌트 활성 중에만 실행되고, 완료 시 정리됨.

```yaml
---
name: secure-operations
description: Perform operations with security checks
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/security-check.sh"
  PostToolUse:
    - matcher: "Edit|Write"
      hooks:
        - type: command
          command: "./scripts/run-linter.sh"
  Stop:
    - hooks:
        - type: command
          command: "./scripts/cleanup.sh"
---
```

- 모든 이벤트 지원
- 에이전트의 `Stop` 훅은 자동으로 `SubagentStop`으로 변환됨
- `once: true` → 세션당 1회 실행 후 제거 (스킬 전용)

> **Plugin 제한**: Plugin 에이전트에서는 `hooks` frontmatter가 **무시됨** → `.claude/agents/`에 복사해야 함.

---

## `/hooks` 메뉴

```
/hooks
```

모든 설정된 훅을 이벤트별로 탐색하는 읽기 전용 브라우저:
- 각 이벤트의 훅 수 표시
- Matcher 드릴다운
- 핸들러 상세 정보 (타입, 소스, 커맨드/URL/프롬프트)
- 소스 레이블: `User`, `Project`, `Local`, `Plugin`, `Session`, `Built-in`

> **읽기 전용**: 추가/수정/삭제는 settings JSON 직접 편집 또는 Claude에 요청.

---

## 훅 비활성화

```json
{
  "disableAllHooks": true
}
```

- 모든 훅 일괄 비활성화 (개별 비활성화 불가, 삭제만 가능)
- 관리자가 managed settings에서 훅을 설정한 경우, user/project/local 레벨의 `disableAllHooks`로는 managed 훅 비활성화 불가
- managed 레벨에서만 managed 훅 비활성화 가능
- 설정 파일 직접 편집 시 file watcher가 자동 감지

---

## 실전 예시 모음

### 보호 파일 편집 차단

```bash
#!/bin/bash
# .claude/hooks/protect-files.sh
INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
PROTECTED_PATTERNS=(".env" "package-lock.json" ".git/")
for pattern in "${PROTECTED_PATTERNS[@]}"; do
  if [[ "$FILE_PATH" == *"$pattern"* ]]; then
    echo "Blocked: $FILE_PATH matches protected pattern '$pattern'" >&2
    exit 2
  fi
done
exit 0
```

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/protect-files.sh"
          }
        ]
      }
    ]
  }
}
```

> **스크립트 실행 권한**: `chmod +x .claude/hooks/protect-files.sh` 필수.

### Bash 커맨드 로깅

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "jq -r '.tool_input.command' >> ~/.claude/command-log.txt"
          }
        ]
      }
    ]
  }
}
```

### 설정 변경 감사 로그

```json
{
  "hooks": {
    "ConfigChange": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "jq -c '{timestamp: now | todate, source: .source, file: .file_path}' >> ~/claude-config-audit.log"
          }
        ]
      }
    ]
  }
}
```

### Prompt Hook으로 작업 완료 검증

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "prompt",
            "prompt": "Check if all tasks are complete. If not, respond with {\"ok\": false, \"reason\": \"what remains to be done\"}."
          }
        ]
      }
    ]
  }
}
```

### Agent Hook으로 테스트 통과 검증

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "agent",
            "prompt": "Verify that all unit tests pass. Run the test suite and check the results. $ARGUMENTS",
            "timeout": 120
          }
        ]
      }
    ]
  }
}
```

### HTTP Hook으로 외부 서비스 연동

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "hooks": [
          {
            "type": "http",
            "url": "http://localhost:8080/hooks/tool-use",
            "headers": {
              "Authorization": "Bearer $MY_TOKEN"
            },
            "allowedEnvVars": ["MY_TOKEN"]
          }
        ]
      }
    ]
  }
}
```

### DB 읽기 전용 에이전트 (PreToolUse 검증)

```yaml
---
name: db-reader
description: Execute read-only database queries.
tools: Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          if: "Bash(psql *)"
          command: "./scripts/validate-readonly-query.sh"
---

You are a database analyst with read-only access.
```

### 세션 종료 시 정리 (짧은 타임아웃 주의)

```json
{
  "hooks": {
    "SessionEnd": [
      {
        "matcher": "clear",
        "hooks": [
          {
            "type": "command",
            "command": "rm -f /tmp/claude-scratch-*.txt"
          }
        ]
      }
    ]
  }
}
```

> SessionEnd 기본 타임아웃은 **1.5초**. 무거운 작업은 `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` 또는 `timeout` 필드로 조절.

---

## 디버깅

### 트랜스크립트 뷰 (`Ctrl+O`)

각 훅의 1줄 요약 표시:
- 성공: 조용함
- 차단 에러: stderr 표시
- 비차단 에러: `<hook name> hook error: <stderr 첫 줄>`

### 디버그 로그

```bash
claude --debug-file /tmp/claude.log
```

다른 터미널에서:

```bash
tail -f /tmp/claude.log
```

세션 중에 `/debug` 명령으로도 활성화 가능.

더 자세한 매칭 정보: `CLAUDE_CODE_DEBUG_LOG_LEVEL=verbose`

### 수동 테스트

```bash
echo '{"tool_name":"Bash","tool_input":{"command":"ls"}}' | ./my-hook.sh
echo $?  # Exit code 확인
```

---

## 자주 빠지는 함정 정리

| 함정 | 설명 |
|------|------|
| Exit code 1로 차단 시도 | **Exit 2만 차단**. Exit 1은 비차단 에러로 작업 진행됨 |
| Exit 2 + JSON 혼용 | Exit 2일 때 stdout JSON은 **무시됨**. 둘 중 하나만 사용 |
| 쉘 프로파일의 echo 출력 | `~/.zshrc`의 무조건 echo → JSON 파싱 실패. `[[ $- == *i* ]]` 가드 필요 |
| Stop 훅 무한 루프 | `stop_hook_active` 체크 안 하면 Claude가 영원히 멈추지 않음 |
| PermissionRequest + `-p` 모드 | non-interactive 모드에서는 발생 안 됨. `PreToolUse` 사용 |
| `if` 필드를 비도구 이벤트에 사용 | **훅이 절대 실행 안 됨**. 도구 이벤트(5개)에서만 유효 |
| SessionEnd 타임아웃 초과 | 기본 1.5초. 무거운 정리 작업은 `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`로 조절 |
| `mcp__memory` matcher (정확 문자열) | `mcp__memory__.*` 처럼 `.*` 필수. `.*` 없으면 정확 매칭이 되어 아무것도 안 잡힘 |
| `allow` 반환으로 deny rule 우회 기대 | 훅의 `allow`는 권한 프롬프트 생략만. deny rule은 여전히 적용됨 |
| Plugin 에이전트에서 hooks frontmatter | **무시됨**. `.claude/agents/`에 복사 필요 |
| 복수 PreToolUse 훅의 `updatedInput` 충돌 | 병렬 실행이라 마지막 완료 훅이 이김 (비결정적). 같은 도구 입력 수정 훅은 1개만 |
| `policy_settings` ConfigChange 차단 시도 | 차단 **불가**. 엔터프라이즈 설정은 항상 적용됨 |
| PostToolUse로 작업 취소 기대 | 도구는 이미 실행됨. `decision: "block"`은 Claude에 피드백만 전달 |
| async 훅으로 차단 시도 | async는 결정 반환 불가. 차단 필요하면 동기 훅 사용 |
| stdout에 JSON 외 텍스트 혼재 | stdout은 **순수 JSON만** 가능. 디버그 출력은 stderr로 |
| `defer` 결정을 일반 모드에서 사용 | `-p` 플래그 (non-interactive) + 단일 도구 호출에서만 작동 |

---

## 권한 모드와의 관계

- `PreToolUse` 훅은 **권한 모드 체크보다 먼저** 실행됨
- 훅이 `permissionDecision: "deny"`를 반환하면 `bypassPermissions`나 `--dangerously-skip-permissions`에서도 **차단됨**
- 반대로 `"allow"`는 deny rule을 우회하지 **않음**
- **결론**: 훅은 제한을 강화할 수 있지만, 완화할 수는 없음

---

## 전체 이벤트 한눈에 보기

| 이벤트 | 차단 | Matcher 대상 | 지원 타입 | 특수 기능 |
|--------|------|-------------|----------|----------|
| `SessionStart` | ✗ | source | command만 | stdout→컨텍스트, CLAUDE_ENV_FILE |
| `InstructionsLoaded` | ✗ | load_reason | cmd/http | 관찰 전용 |
| `UserPromptSubmit` | ✓ | (없음) | 4종 모두 | stdout→컨텍스트, sessionTitle |
| `PreToolUse` | ✓ | tool_name | 4종 모두 | permissionDecision, updatedInput, if |
| `PermissionRequest` | ✓ | tool_name | 4종 모두 | updatedPermissions, interrupt |
| `PermissionDenied` | ✗ | tool_name | cmd/http | retry: true만 |
| `PostToolUse` | ✗ | tool_name | 4종 모두 | updatedMCPToolOutput |
| `PostToolUseFailure` | ✗ | tool_name | 4종 모두 | additionalContext |
| `Notification` | ✗ | notification_type | cmd/http | — |
| `SubagentStart` | ✗ | agent_type | cmd/http | additionalContext→서브에이전트 주입 |
| `SubagentStop` | ✓ | agent_type | 4종 모두 | decision: block |
| `TaskCreated` | ✓ | (없음) | 4종 모두 | exit 2→롤백 |
| `TaskCompleted` | ✓ | (없음) | 4종 모두 | exit 2→완료 방지 |
| `Stop` | ✓ | (없음) | 4종 모두 | stop_hook_active, decision: block |
| `StopFailure` | ✗ | error_type | cmd/http | 출력 완전 무시 |
| `TeammateIdle` | ✓ | (없음) | cmd/http | exit 2→계속 작업 |
| `ConfigChange` | ✓ | config_source | cmd/http | policy_settings 차단 불가 |
| `CwdChanged` | ✗ | (없음) | command만 | watchPaths, CLAUDE_ENV_FILE |
| `FileChanged` | ✗ | 파일명(리터럴) | command만 | watchPaths, CLAUDE_ENV_FILE |
| `WorktreeCreate` | ✓ | (없음) | cmd/http | stdout→경로 반환 |
| `WorktreeRemove` | ✗ | (없음) | cmd/http | 디버그 로그만 |
| `PreCompact` | ✗ | trigger | cmd/http | — |
| `PostCompact` | ✗ | trigger | cmd/http | compact_summary |
| `Elicitation` | ✓ | MCP서버명 | cmd/http | action/content |
| `ElicitationResult` | ✓ | MCP서버명 | cmd/http | action/content 오버라이드 |
| `SessionEnd` | ✗ | reason | cmd/http | 기본 타임아웃 1.5초 |

---

## 알려진 이슈

> 아래는 GitHub 이슈 및 커뮤니티 보고를 기반으로 정리한 **알려진 버그/제한사항**입니다.
> 버전이 올라가며 해결될 수 있으므로, 링크된 이슈에서 최신 상태를 확인하세요.

### 동작 관련

| 이슈 | 심각도 | 설명 | 워크어라운드 |
|------|--------|------|-------------|
| **False "Hook Error" 표시** ([#34713](https://github.com/anthropics/claude-code/issues/34713)) | 높음 | 훅이 exit 0(성공)으로 완료되어도 "hook error" 라벨이 표시되어 Claude가 **조기 턴 종료**하는 경우가 있음. stderr에 출력이 있으면 발생 확률 급증 | 의도적 차단(exit 2)이 아닌 한 **stderr에 쓰지 말 것**. 디버그 출력이 필요하면 파일로 리다이렉트 (`2>/tmp/hook-debug.log`) |
| **Agent 타입 훅 고장** ([#22637](https://github.com/anthropics/claude-code/issues/22637)) | 높음 | `type: "agent"` 훅이 `"Messages are required for agent hooks"` 에러로 실패. Claude Code가 settings.json 재직렬화 시 `prompt` 필드를 누락하는 것이 원인 | `type: "command"` 또는 `type: "prompt"` 사용. agent 타입은 안정화 전까지 회피 |
| **PreToolUse + additionalContext → 턴 종료** ([#30899](https://github.com/anthropics/claude-code/issues/30899)) | 중간 | PreToolUse에서 `additionalContext`를 반환한 후 도구가 실패하면 모델 턴이 즉시 종료됨 | PreToolUse에서는 `permissionDecision`/`updatedInput` 중심으로 사용하고, `additionalContext`는 PostToolUse에서 반환 |
| **Plugin hooks 미로딩** ([#16288](https://github.com/anthropics/claude-code/issues/16288)) | 중간 | 플러그인의 `hooks.json`에 정의된 훅이 발동되지 않음 | `~/.claude/settings.json`에 훅을 직접 복사하여 등록 |
| **Stop 훅 + `type: "prompt"` 불안정** ([#37559](https://github.com/anthropics/claude-code/issues/37559)) | 중간 | `type: "prompt"`인 Stop 훅에서 JSON 검증 에러 발생 | Stop 훅에는 `type: "command"` 사용 |
| **WorktreeCreate 훅 행** ([#27963](https://github.com/anthropics/claude-code/issues/27963)) | 중간 | WorktreeCreate 훅이 exit 1로 종료 시 무한 행 | git hooks를 비활성화 (`git config core.hooksPath /dev/null`) 또는 훅 스크립트에서 반드시 exit 0/2만 반환 |
| **PreToolUse exit code가 서브에이전트에서 무시** ([#40580](https://github.com/anthropics/claude-code/issues/40580)) | 중간 | 서브에이전트 컨텍스트에서 PreToolUse의 exit code가 정상 적용되지 않을 수 있음 | 서브에이전트에서 차단이 필요하면 추가 검증 로직 구현 |

### 플랫폼 관련

| 이슈 | 심각도 | 설명 | 워크어라운드 |
|------|--------|------|-------------|
| **Windows에서 쉘 훅 행** ([#34457](https://github.com/anthropics/claude-code/issues/34457)) | 높음 | Git Bash/MSYS2 환경에서 command 타입 훅이 5분 이상 행. 쉘 프로세스 종료 감지 실패가 원인 | `cmd.exe`를 쉘로 사용하거나 WSL2에서 Claude Code 실행 |

### 동작 특성 (버그는 아니지만 주의 필요)

- **동일 핸들러 자동 중복 제거**: command는 command string 기준, HTTP는 URL 기준으로 중복 판정
- **모든 매칭 훅은 병렬 실행**: 실행 순서 보장 없음. 같은 도구의 `updatedInput`을 여러 훅이 반환하면 비결정적
- **async 훅의 결과는 무시됨**: `async: true`인 훅의 exit code와 stdout은 결정에 반영되지 않음

---

## Best Practices (커뮤니티 검증 패턴)

### 훅 타입 선택

```
type: "command"  ← 가장 안정적 (모든 이벤트에서 작동, 버그 보고 최소)
type: "http"     ← 외부 연동에 적합 (안정적이나 네트워크 의존)
type: "prompt"   ← 일부 이벤트에서 불안정 (#37559). 단순 추가 컨텍스트에만 사용
type: "agent"    ← 가장 불안정 (#22637). 안정화 전까지 회피 권장
```

**규칙**: 확실한 이유 없으면 `type: "command"`를 기본으로 사용.

### 안정성 패턴

```bash
#!/usr/bin/env bash
# ✅ GOOD: 안정적인 훅 스크립트 패턴

# set -e 사용 금지 (예기치 않은 exit 1 → 에러 취급)
# set -e  ← 절대 쓰지 말 것

# stderr 출력 최소화 (false "hook error" 방지)
exec 2>/tmp/hook-debug-$(date +%s).log

# JSON 입력 읽기
input=$(cat)
tool_name=$(echo "$input" | jq -r '.tool_name // empty')

# 핵심 로직
if [[ "$tool_name" == "Bash" ]]; then
  command=$(echo "$input" | jq -r '.tool_input.command // empty')
  if echo "$command" | grep -q "rm -rf /"; then
    exit 2  # 차단
  fi
fi

# 기본: 통과
exit 0
```

**핵심 규칙들**:
- **`set -e` 사용 금지**: 예기치 않은 명령 실패가 exit 1을 유발 → "hook error"로 표시됨
- **stderr 리다이렉트**: `exec 2>/tmp/hook-debug.log`로 stderr를 파일로 보냄
- **`|| true` 패턴**: 포맷터/린터 등 실패 가능한 명령 뒤에 `|| true` 추가

```bash
# PostToolUse에서 포맷터 실행 (실패해도 훅 중단 안 됨)
prettier --write "$file" 2>/dev/null || true
```

### 보안 패턴

```bash
# ✅ 쉘 변수는 반드시 따옴표 처리 (injection 방지)
file_path=$(echo "$input" | jq -r '.tool_input.file_path // empty')
if [[ -f "$file_path" ]]; then  # ← 따옴표 필수
  echo "File exists"
fi

# ❌ 따옴표 없으면 공백/특수문자가 포함된 경로에서 injection 가능
if [[ -f $file_path ]]; then  # ← 위험
  echo "File exists"
fi
```

### 비동기 훅 사용 기준

```
async: true  → 로깅, 알림, 메트릭 전송 등 부수 효과에만 사용
async: false → 차단/수정/결정이 필요한 모든 경우 (기본값)
```

`async: true`로 설정된 훅의 exit code와 JSON 출력은 **완전히 무시**됩니다.

### 배포 전 수동 테스트

```bash
# 훅 스크립트를 실제 입력으로 테스트
echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf /"}}' | ./my-hook.sh
echo "Exit code: $?"

# JSON 출력 검증
echo '{"tool_name":"Write","tool_input":{"file_path":"test.ts"}}' | ./my-hook.sh | jq .
```

**항상 배포 전에 수동 테스트하세요.** 훅이 예기치 않은 exit code를 반환하면 Claude의 동작이 중단되거나 예측 불가능해집니다.

### 성능 가이드라인

- **훅은 빠르게 유지**: 동기 훅은 Claude의 실행을 **블로킹**함. 느린 훅 = 느린 Claude
- 외부 API 호출이 필요하면 `async: true` 또는 `type: "http"` 사용
- 파일 I/O가 많은 작업은 백그라운드 프로세스로 분리:

```bash
# 무거운 작업은 백그라운드로
(heavy_analysis "$file" > /tmp/result.log 2>&1 &)
exit 0
```

---

## 핵심 요약

1. **Exit 2가 유일한 차단 수단** (대부분 이벤트). Exit 1은 비차단.
2. **Exit 0 + JSON** 또는 **Exit 2 + stderr** 중 하나만 사용. 혼용 금지.
3. **stdout은 순수 JSON만**. 쉘 프로파일 echo 출력에 주의.
4. **Matcher는 이벤트별로 대상 필드가 다름**. 도구 이벤트 → tool_name, SessionStart → source 등.
5. **`if` 필드는 도구 이벤트 5개에서만 작동**. 다른 이벤트에 쓰면 훅이 절대 실행 안 됨.
6. **훅은 제한 강화만 가능**, 완화 불가. deny rule은 `allow` 반환으로 우회 안 됨.
7. **Stop 훅에서 `stop_hook_active` 체크 필수**. 안 하면 무한 루프.
8. **SessionEnd 타임아웃은 1.5초**. 정리 작업은 빠르게 또는 타임아웃 조절.
9. **Prompt/Agent 훅은 9개 이벤트만 지원**. 나머지는 command/http만.
10. **Plugin 에이전트의 hooks frontmatter는 무시됨**. `.claude/agents/`로 복사 필요.
