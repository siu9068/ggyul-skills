---
name: project-docs-version
description: >-
  project-docs로 만든 프로젝트 문서 세트(docs/project-docs)를 릴리스 같은 시점에서 끊어 지금 세트를 v1으로 동결 보관하고, 그 시점부터 v2로 이어 쓰게 한다. "문서 v2로 나눠줘".
  동결본은 docs/project-docs/versions/v1에 보드, html, md가 그대로 남고 다시 고치지 않는다. 현재 세트에서
  저장소와 릴리스 태그, 결함 및 변경 이력, PR과 CI 기록, 릴리스 노트는 체크포인트 이후 기록만 담도록 다시 쓰고, 근거 코드가 바뀐 문서도 함께 갱신한다. 다시 쓴 문서만 버전 칸이 v2가 된다.
  트리거: "/project-docs-version", "v1.1.0 릴리스 기준으로 문서 버전 끊어줘", "지금 문서 세트 v1으로 보관하고 v2 시작해", "릴리스마다 문서 세트 따로 관리하고 싶어",
  "문서 체크포인트 잡아줘". 문서가 아직 없거나 전체 재작성이면 project-docs 경유.
  Do NOT use for: 코드 변경 반영(project-docs-update), 자동 갱신 켜고 끄기(project-docs-setup), git 태그 만들기나 릴리스 배포, CHANGELOG 작성, 캔버스 버전 기록.
argument-hint: "[새 버전 이름] [--at <커밋 또는 태그>] [--out 폴더]"
allowed-tools:
  - Read
  - Bash
  - Skill
  - AskUserQuestion
---

# Project Docs: Version

문서 세트는 버전 없이 계속 쓸 수 있다. 릴리스 단위로 문서를 따로 남기고 싶을 때만 이 스킬로 체크포인트를 둔다.
체크포인트를 두면 그때까지의 세트는 동결되고, 그 시점부터 새 버전이 이어서 기록된다.

`ROOT`는 레포 루트, `BASE`는 이 스킬 옆의 `../project-docs`다. `OUT`은 [공통 경로 규칙](../project-docs/references/output.md)에 따라 정한다. 모두 절대경로다.
`DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다.

## 1. 준비

`OUT/docs-state.json`이 없으면 `VERSION BLOCKED 문서 없음, /project-docs 먼저`로 끝낸다.
[Markdown 검토](../project-docs/references/markdown.md)의 `PD status`로 미발행, 재발행과 승인 대기가 없는지 확인한다. `DS verify`와 `DS lint`가 통과하고 현재 원본의 HTML과 Markdown이 최신인지 확인한다. 오류가 있으면 동결하지 않고 `VERSION BLOCKED <이유>`로 보고한다.
`DS config`로 지금 버전을 본다. 버전 관리를 안 쓰던 세트면 지금 세트가 v1으로 동결된다.

체크포인트 지점:

| 요청 | 지점 |
|---|---|
| 태그나 커밋을 말했다 ("v1.1.0 기준") | 그 태그나 커밋. `git -C <ROOT> rev-parse <값>`이 실패하면 `VERSION BLOCKED 지점 없음` |
| 말하지 않았다 | HEAD |

동결본은 현재 폴더의 문서를 그대로 복사한다. 지정한 커밋은 현재 브랜치 이력에 있어야 한다. 그 지점까지의 이력에 현재 버전 시작 커밋 `since`와 각 문서의 작성 커밋 `written`이 포함돼야 한다. 버전 시작 전이면 `since` 검사를 생략하고, 이전 상태 파일에 `written`이 없으면 `commit`을 본다.
이후 변경을 반영한 문서가 있으면 동결을 중단하고 해당 문서 번호를 보고한다. 과거 버전이 필요하면 해당 태그의 별도 작업 폴더에서 문서를 생성한 뒤 동결한다. 현재 문서 폴더를 덮어쓰지 않는다.

새 버전 이름은 인자로 오면 그 값, 아니면 지금 버전 다음 번호(v1 다음 v2)다. 영문, 숫자, 밑줄로 시작하고 이후에는 마침표와 하이픈도 쓸 수 있다.

## 2. 확인

보여 줄 것: 동결할 버전과 보관 폴더, 새 버전, 체크포인트 지점(커밋 7자리와 태그), 새 버전에서 다시 쓰는 문서(00, 09, 10, 11, 25와, 지점 뒤 근거 코드가 바뀐 문서).
"이대로 v1을 동결하고 v2를 시작할까요?"를 묻고 이번 턴의 답을 기다린다. 동결본은 덮어쓰지 않으므로 잘못 끊으면 폴더를 손으로 지워야 한다.
사용자에게 물을 수 없는 실행이면 `VERSION ABORTED 확인받을 수 없는 실행`. 거절하면 `VERSION ABORTED 사용자 거절`.

## 3. 체크포인트

동결 대상의 검토 실패, 보드별 근거 누락이나 검토 후 변경이 있으면 동결하지 않는다. 지정한 지점의 원본을 기준으로 [정확성 검토](../project-docs/references/accuracy.md)를 마친 뒤 재개한다. 현재 HEAD 기준의 증거를 과거 릴리스의 증거로 옮기지 않는다.

```bash
DS checkpoint --version <새 버전> --at <지점>
```

`CHECKPOINT OK`가 아니면 출력 그대로 `VERSION BLOCKED <이유>`. 이미 같은 이름의 동결본이 있으면 여기서 막힌다.
다음 발행 때 Python이 각 문서 보드의 버전 칸에 그 문서를 마지막으로 쓴 버전을 적는다. 체크포인트 직후에는 모두 이전 버전이고, 4에서 다시 쓴 문서만 새 버전이 된다.
내용이 그대로인 문서에 새 버전 번호를 붙이면 같은 내용이 개정 이력 없이 두 버전 번호로 남는다. CSV 문서 관리에서 지적받는 지점이다.

## 4. 새 버전 기록 시작

`project-docs-update --out <OUT>`을 Skill 도구로 부른다. Skill 호출이 없으면 [../project-docs-update/SKILL.md](../project-docs-update/SKILL.md)를 읽고 따른다.
`DS plan --existing`이 기존 세트에 있는 00, 09, 10, 11, 25를 "버전 시작"으로 내고, 그 문서들은 체크포인트 이후 기록만 담도록 다시 쓰인다.
코드나 대상 릴리스가 바뀌었으면 해당 문서와 그 사용처도 모두 검토한다. 예를 들어 릴리스 변경과 버전 전환이 겹치면 설치 적격성 평가와 인증서의 빌드 정보도 대조한다.
`UPDATE OK` 또는 `UPDATE NOOP`면 성공이다. 그 밖의 경우에도 동결본과 버전 전환은 끝난 것이다. 그 줄을 보고에 넣고 `VERSION PARTIAL`로 끝낸다. 재개할 때는 새 체크포인트를 만들지 않고 갱신만 다시 실행한다.

## 출력

```text
project-docs-version: docs/project-docs
동결: v1  docs/project-docs/versions/v1  (72e0f41..f98a77c, v1.1.0)
현재: v2  시작 f98a77c
다시 쓴 문서: 00, 09, 10, 11, 25, 그 밖에 근거가 바뀐 문서  (UPDATE OK 문서 n개 갱신)
열람: docs/project-docs/html/index.html  이전 버전: docs/project-docs/versions/v1/html/index.html
VERSION OK v1 동결, v2 시작
```

종료 줄은 `VERSION OK|PARTIAL|ABORTED|BLOCKED <요약>` 하나다. 커밋하지 않는다.
