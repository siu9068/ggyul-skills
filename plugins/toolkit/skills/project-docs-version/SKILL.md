---
name: project-docs-version
description: >-
  project-docs로 만든 프로젝트 문서 세트(docs/project-docs)를 릴리스 같은 시점에서 끊어 지금 세트를 v1으로 동결 보관하고, 그 시점부터 v2로 이어 쓰게 한다. "문서 v2로 나눠줘".
  동결본은 docs/project-docs/versions/v1에 보드, html, md가 그대로 남고 다시 고치지 않는다. 현재 세트는 버전 칸이 v2로 바뀌고,
  저장소와 릴리스 태그, 결함 및 변경 이력, PR과 CI 기록, 릴리스 노트는 체크포인트 이후 기록만 담도록 다시 쓴다. 나머지 명세 문서는 내용을 이어 간다.
  트리거: "/project-docs-version", "v1.1.0 릴리스 기준으로 문서 버전 끊어줘", "지금 문서 세트 v1으로 보관하고 v2 시작해", "릴리스마다 문서 세트 따로 관리하고 싶어",
  "문서 체크포인트 잡아줘". 문서가 아직 없거나 전체 재작성이면 project-docs 경유.
  Do NOT use for: 코드 변경 반영(project-docs-update), 자동 갱신 켜고 끄기(project-docs-setup), git 태그 만들기나 릴리스 배포, CHANGELOG 작성, 캔버스 버전 기록.
argument-hint: "[새 버전 이름] [--at <커밋 또는 태그>]"
allowed-tools:
  - Read
  - Bash
  - Skill
  - AskUserQuestion
---

# Project Docs: Version

문서 세트는 버전 없이 계속 쓸 수 있다. 릴리스 단위로 문서를 따로 남기고 싶을 때만 이 스킬로 체크포인트를 둔다.
체크포인트를 두면 그때까지의 세트는 동결되고, 그 시점부터 새 버전이 이어서 기록된다.

`ROOT`는 레포 루트, `BASE`는 `../project-docs`(이 스킬 옆 project-docs 디렉터리), `OUT`은 `<ROOT>/docs/*/docs-state.json`이 있는 폴더(기본 `<ROOT>/docs/project-docs`)다. 모두 절대경로다.
`DS`는 `python3 <BASE>/scripts/docs_state.py --root <ROOT> --out <OUT>`이다.

## 1. 준비

`OUT/docs-state.json`이 없으면 `VERSION BLOCKED 문서 없음, /project-docs 먼저`로 끝낸다.
`DS config`로 지금 버전을 본다. 버전 관리를 안 쓰던 세트면 지금 세트가 v1으로 동결된다.

체크포인트 지점:

| 요청 | 지점 |
|---|---|
| 태그나 커밋을 말했다 ("v1.1.0 기준") | 그 태그나 커밋. `git -C <ROOT> rev-parse <값>`이 실패하면 `VERSION BLOCKED 지점 없음` |
| 말하지 않았다 | HEAD |

동결본은 지금 폴더의 문서를 그대로 복사한다. 지점이 HEAD가 아닌데 그 뒤 커밋을 반영한 문서가 있으면, 동결본에 지점 이후 내용이 섞인다.
이 경우 `DS plan`의 `changed_files`가 비어 있지 않거나 문서 기준 커밋이 지점보다 뒤면 그 사실을 한 줄로 알리고 계속한다.

새 버전 이름은 인자로 오면 그 값, 아니면 지금 버전 다음 번호(v1 다음 v2)다.

## 2. 확인

보여 줄 것: 동결할 버전과 보관 폴더, 새 버전, 체크포인트 지점(커밋 7자리와 태그), 새 버전에서 다시 쓰는 문서(00, 09, 10, 11, 25).
"이대로 v1을 동결하고 v2를 시작할까요?"를 묻고 이번 턴의 답을 기다린다. 동결본은 덮어쓰지 않으므로 잘못 끊으면 폴더를 손으로 지워야 한다.
사용자에게 물을 수 없는 실행이면 `VERSION ABORTED 확인받을 수 없는 실행`. 거절하면 `VERSION ABORTED 사용자 거절`.

## 3. 체크포인트

```bash
DS checkpoint --version <새 버전> --at <지점>
DS stamp
```

`CHECKPOINT OK`가 아니면 출력 그대로 `VERSION BLOCKED <이유>`. 이미 같은 이름의 동결본이 있으면 여기서 막힌다.
`DS stamp`가 현재 보드의 문서 버전 칸을 새 버전으로 바꾼다.

## 4. 새 버전 기록 시작

`project-docs-update`를 Skill 도구로 부른다. Skill 호출이 없으면 [../project-docs-update/SKILL.md](../project-docs-update/SKILL.md)를 읽고 따른다.
`DS plan`이 00, 09, 10, 11, 25를 "버전 시작"으로 내고, 그 문서들은 체크포인트 이후 기록만 담도록 다시 쓰인다.
`UPDATE OK`가 아니어도 동결본과 버전 전환은 끝난 것이다. 그 줄을 보고에 넣는다.

## 출력

```text
project-docs-version: docs/project-docs
동결: v1  docs/project-docs/versions/v1  (72e0f41..f98a77c, v1.1.0)
현재: v2  시작 f98a77c
다시 쓴 문서: 00, 09, 10, 11, 25  (UPDATE OK 문서 5개 갱신)
열람: docs/project-docs/html/index.html  이전 버전: docs/project-docs/versions/v1/html/index.html
VERSION OK v1 동결, v2 시작
```

종료 줄은 `VERSION OK|ABORTED|BLOCKED <요약>` 하나다. 커밋하지 않는다.
