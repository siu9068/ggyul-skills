---
name: artifact-sync-export
description: >-
  Claude Design 캔버스를 열람용 HTML(오프라인으로 열리는 zip)과 캔버스 페이지별 PDF로 docs/artifacts에 내려받아 덮어쓴다. "캔버스 PDF 다시 뽑아줘".
  사용자의 로그인된 브라우저(ego-browser)로 캔버스를 열어 내보내기 메뉴의 Entire project (.zip)과 모든 아트보드(.pdf)를 받는다.
  html/은 통째로 바꾸고 pdf/ 아래 페이지별 PDF는 최신 1개만 둔다. 작업 원본 project/와 동기화 기준은 건드리지 않는다.
  트리거: "/artifact-sync-export", "캔버스 PDF 아카이브 다시 뽑아줘", "스토리보드 페이지만 PDF로 받아줘", "아티팩트 열람용 html 최신으로 받아줘",
  "PRD 캔버스 오프라인으로 볼 수 있게 내려줘". pull이 끝날 때 자동으로 불리므로 변경을 받는 일은 artifact-sync-pull, 전체 흐름은 artifact-sync 경유.
  Do NOT use for: 마크다운을 PDF로 만드는 일(make-pdf), 슬라이드 덱 PDF, Claude Docs 문서 내보내기, 아티팩트가 아닌 웹페이지 저장.
argument-hint: "[id] [--only html|pdf] [--pages prd,story]"
allowed-tools:
  - Read
  - Bash
---

# Artifact Sync: Export

먼저 [../artifact-sync/references/layout.md](../artifact-sync/references/layout.md)를 읽는다.

캔버스의 `.dc.html`은 Design 런타임 없이는 렌더되지 않는다. 그래서 열람용 HTML과 PDF는 로컬에서 만들 수 없다.
캔버스 화면의 내보내기 메뉴로만 받는다. 브라우저 조작은 `export_canvas.py`가 정해진 순서로 한다. 이 스킬이 직접 클릭 순서를 짜지 않는다.

## 1. 준비

대상 id와 URL을 manifest에서 정한다(layout.md). `<dir>/project/canvas.json`이 없으면 `EXPORT SKIPPED <id> html=SKIPPED pdf=0/0 project 없음, pull 먼저`.
`command -v ego-browser`가 비면 `EXPORT SKIPPED <id> html=SKIPPED pdf=0/0 ego-browser 없음`. 연결 문제는 스크립트가 실패 이유로 알려준다.

## 2. 실행

```bash
python3 <SCRIPTS>/export_canvas.py <url> <ROOT>/<dir> <TMP>/export [--only html|pdf] [--pages <id,...>]
```

10분까지 걸릴 수 있다(보드 45개, PDF 6개에 4분 정도). 스크립트가 하는 일은 다음과 같다.

- 각 캔버스 페이지를 연다. 첫 보드의 내보내기 메뉴를 열고 `모든 아트보드(.pdf)`를 받는다. 실패한 페이지는 한 번 더 시도한다.
  메뉴에 적힌 보드 수가 그 페이지의 보드 수와 다르면 다른 페이지를 내보내는 중이라 그 페이지는 실패로 둔다.
- 첫 페이지에서 `Entire project (.zip)`을 받는다. 압축을 풀기 전에 위험한 경로(`..`, 절대경로)와 빠진 보드 파일을 검사한다.
- claude.ai가 "이 아티팩트가 파일을 다운로드하도록 허용하시겠습니까?"를 띄우면, 파일 이름이 기대한 내보내기 파일일 때만 그 한 번을
  "파일 저장"으로 허용한다. 영구 허용 설정은 누르지 않는다. 이름이 다르면 그 단계를 실패로 둔다.
- 끝나면 단독 보기를 닫고 브라우저 작업 공간을 닫는다.

스크립트의 마지막 줄 `EXPORT ...`가 결과다. 실패 이유에 붙은 버튼 목록이 비어 있으면(`[]`) 화면이 덜 뜬 것이다.
실패한 페이지만 `--only pdf --pages <id>`로 한 번 더 돌린다. 목록에 버튼이 있는데도 실패했으면 캔버스 UI가 바뀐 것이다.
그 목록을 보고에 넣고 다시 시도하지 않는다.

## 3. 결과 확인

`OK`나 `PARTIAL`이면 `ls -la <ROOT>/<dir>/pdf`와 `ls <ROOT>/<dir>/html | head`로 파일이 생겼는지 확인하고 크기를 보고한다.
열람 방법을 한 줄 덧붙인다: `cd <dir>/html && python3 -m http.server` 뒤 `http://localhost:8000/<보드>.dc.html`.
파일로 바로 열면 브라우저가 스크립트를 막아 빈 화면이 나올 수 있다.

## 출력

```text
artifact-sync-export: docs-qc
html/  50개 항목 (Entire project, 보드 45개)
pdf/   prd.pdf 4.7MB, flow.pdf 5.8MB, spec.pdf 6.4MB, story.pdf 24.8MB, final.pdf 11.0MB, ds.pdf 11.8MB
열람: cd docs/artifacts/docs-qc/html && python3 -m http.server
EXPORT OK docs-qc html=OK pdf=6/6
```

종료 줄은 스크립트가 낸 `EXPORT OK|PARTIAL|SKIPPED <id> html=<..> pdf=<n>/<m> <이유>` 그대로다.
