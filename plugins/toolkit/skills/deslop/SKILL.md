---
name: deslop
description: >-
  Strips AI slop from documents already on disk, recursively ("AI slop 정리"). Use when asked to
  remove AI slop or the AI-generated feel from existing document files or folders on disk ("docs
  폴더 AI 티 제거해줘", "이 md 파일들 사람이 쓴 것처럼 고쳐줘", "AI slop 정리"), sweeping prose documents (md, mdx, txt,
  rst, adoc) recursively. Not for writing new documents (deslop-style loads on its own), not for a
  pasted text snippet with no file (use humanizer), not for UI/design slop (use hallmark or
  design-review), not for source-code style.
allowed-tools:
  - Read
  - Grep
  - Glob
  - Edit
  - Write
  - Bash
  - Skill
  - AskUserQuestion
---

# deslop: 기존 문서의 AI 슬롭 일괄 제거

파일이나 폴더 단위로 문서를 스캔해서 AI 티가 나는 패턴을 찾고, 사용자
확인 후 사람 글로 재작성하고, 다시 스캔해서 검증하는 파이프라인이다.
새 문서를 쓸 때의 스타일 규칙은 deslop-style 스킬이 담당하고, 이 스킬은
그 규칙을 이미 존재하는 파일에 적용하는 절차만 담는다.

각 단계는 게이트를 통과해야 다음으로 넘어간다.

## 0. 범위 확정

- 대상 경로를 확정한다. 폴더면 재귀 탐색. 경로가 주어지지 않았으면
  물어보거나, 합리적 기본값(현재 저장소의 문서 폴더나 README)이 명백하면
  그걸 쓰고 명시한다.
- 확장자 기본값: `md mdx txt rst adoc`. 사용자가 다른 타입을 지목하면 추가.
- 제외: `node_modules`, `.git`, 빌드 산출물, 서드파티 vendored 문서.
- 소스 코드 파일은 범위 밖이다. 문서 문자열이 코드(TSX 등)에 임베드된
  경우는 사용자가 명시적으로 지목했을 때만 다루고, 수정 후 컴파일 체크를
  검증에 추가한다.

## 1. 스캔

스캐너 위치는 설치 방식에 따라 다르다(플러그인 설치본, 유저스코프 설치본, 프로젝트
레포 사본). 아래 resolver로 존재하는 경로를 찾아 `$SCAN`에 담고 실행한다. 어느 CWD에서
호출해도 동작한다:

```bash
for p in "${CLAUDE_PLUGIN_ROOT:-}/skills/deslop/scripts/slop_scan.py" \
         "$HOME/.claude/skills/deslop/scripts/slop_scan.py" \
         "$(git rev-parse --show-toplevel 2>/dev/null)/.claude/skills/deslop/scripts/slop_scan.py" \
         ".claude/skills/deslop/scripts/slop_scan.py" \
         ".codex/skills/deslop/scripts/slop_scan.py" \
         ".agents/skills/deslop/scripts/slop_scan.py"; do
  [ -f "$p" ] && SCAN="$p" && break
done
python3 "$SCAN" <경로...> --json
```

`$CLAUDE_PLUGIN_ROOT`는 Claude Code에서만 설정된다. 비어 있으면 그 줄은 그냥 실패하고
다음 후보로 넘어간다. resolver가 전부 실패하면 지금 읽고 있는 이 SKILL.md의 절대 경로
기준으로 `scripts/slop_scan.py`를 직접 실행한다.

파일별로 점수, 패턴별 적중 수, 장식 글리프 종류 수(`typo_types`), critical
마커(이모지나 장식 불릿 헤딩 같은 확정 신호) 목록이 나온다. 스크립트는 코드펜스
내부와 keep-list(표 플레이스홀더, 출처 대시, 간격 구분자, 백틱으로 감싼 메뉴
경로)를 제외하고 센다.

게이트: 스캔이 대상 전 파일을 커버했는지 확인한다(파일 수 대조). 스캔
불가 파일(인코딩 등)은 목록에 명시하고 수동 처리로 분류한다.

## 2. 리포트

파일별 verdict를 표로 제시한다: clean(신호 없음) / mild(장식 활자 글리프 1종류,
또는 신호 2~3개) / heavy(장식 글리프 2종류 이상, critical 존재, 또는 신호 4개
이상). 키보드에 없는 활자 글리프는 하나만 남아도 mild로 잡히므로, 한 개짜리
em dash나 화살표도 리포트에 뜬다. 각 파일의 대표 적중 패턴을 함께 보여준다.

전 파일이 clean이면 여기서 끝낸다. 고칠 게 없는데 고치지 않는다.

## 3. 확인 게이트 (stop-and-wait)

수정 대상 파일 목록과 예상 변경 종류를 제시하고 사용자 확인을 받는다.
in-place 수정이므로 확인 전에는 어떤 파일도 고치지 않는다. 사용자가
"검사만" 원하면 2단계 리포트가 최종 산출물이다.

비대화형 실행(서브에이전트, cron, headless)에서는 호출 프롬프트에 명시적
자동 승인 지시가 있을 때만 진행하고, 없으면 리포트만 내고 정지한다.

## 4. 재작성

- deslop-style 스킬을 Skill 도구로 로드한다. Skill 호출이 없는 런타임이면
  deslop-style의 SKILL.md와 그 references를 직접 읽어 따른다. 패턴 카탈로그와 keep-list는
  그쪽 references가 원본이고, 여기에 복제본을 두지 않는다.
- 기호 치환(가운뎃점, em dash, 화살표)은
  [references/rewrite-guide.md](references/rewrite-guide.md)의 휴리스틱을
  따른다. 위치에 따라 의미가 달라지는 글리프를 기계적으로 밀면 문서가
  망가진다.
- 어휘, 문장 구조, 내용 패턴은 카탈로그 기준으로 의미를 보존하며 재작성한다.
  사실의 추가나 삭제는 슬롭 제거에 필요한 만큼만. 문서의 주장을 바꾸지 않는다.
- git 저장소 안이면 수정 전 `git status`로 작업 트리 상태를 확인해 두어
  변경분이 diff로 추적되게 한다.

## 5. 검증 게이트

파일마다:

```bash
python3 "$SCAN" <파일> --json   # $SCAN은 1단계 resolver 값. 새 셸이면 resolver 재실행
```

- critical 마커 0, 점수는 수정 전보다 감소해야 한다.
- 조사 고아 검사: `grep -nE ', (을|를|은|는|이|가)( |$)' <파일>` 이 비어야
  한다 (기호 치환이 문장을 끊어먹은 흔적).
- 코드펜스 개수와 표 구조가 수정 전과 동일해야 한다 (diff로 확인).
- 코드 임베드 문서를 다뤘다면 해당 프로젝트의 컴파일/타입 체크를 돌린다.

실패한 파일은 해당 항목만 재수정하고 다시 검증한다. 2회 재시도 후에도
실패하면 그 파일은 중단하고 남은 문제를 사용자에게 보고한다.

## 6. 요약

파일별 수정 전/후 점수 표, 남긴 것(keep-list로 보호된 항목), 수동 확인을
권하는 항목(문체 판단이 갈리는 재작성)을 보고한다.
