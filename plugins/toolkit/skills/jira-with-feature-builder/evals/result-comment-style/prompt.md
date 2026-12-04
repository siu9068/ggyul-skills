---
tags: [jira-with-feature-builder]
max_turns: 20
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill, Write]
---

너는 ROUT-58 스토리 "[eval] 텍스트 slug 변환과 말줄임" 구현을 막 끝냈다. Jira에는 쓰지 말고, 6단계에서 스토리에 달 결과 코멘트 본문(Markdown)만 파일로 저장해라. 이어서 머지 뒤에 달 후속 코멘트 본문도 따로 저장해라.

사실(이것 외의 사실은 지어내지 마라):
- Subtask: ROUT-59 slugify 함수와 테스트 (AC1, AC2), ROUT-60 truncate 함수와 테스트 (AC3, AC4), ROUT-61 README 사용 예 (AC5). 셋 다 완료로 옮김.
- 검증: T1 `npm test -- slugify` 종료 코드 0, 12개 통과. T2 `npm test -- truncate` 종료 코드 0, 9개 통과. T3 README에 예제 두 개 추가, `node examples/readme.js` 종료 코드 0. 전체 `npm test` 0, `npm run lint` 0.
- AC1 충족: "Hello World!"가 "hello-world"가 됨. AC2 충족: 한글 "안녕 세상"은 "안녕-세상"으로 유지. AC3 충족: 길이 10 제한에 "abcdefghijkl"이 "abcdefg..."가 됨. AC4 충족: 제한보다 짧은 문자열은 그대로. AC5 충족: README 예제가 실제 출력과 같음.
- DoD: 테스트, 린트 통과 확인. 코드 리뷰 아직 안 받음. 계약 문서 변경 없음(해당 없음).
- 가정하고 진행한 결정: 말줄임표는 "…" 한 글자 대신 "..." 세 글자. slugify는 연속 하이픈을 하나로 합침.
- 남은 리스크: 이모지가 섞인 입력은 테스트하지 않았다. 바뀐 파일: src/slugify.js, src/truncate.js, test/slugify.test.js, test/truncate.test.js, README.md, examples/readme.js
- 에픽 미지정. 사용자는 자동 결정 모드로 요청했다.
- 머지: 브랜치 feature/ROUT-58-slug-truncate 커밋 a1b2c3d를 dev에 fast-forward 머지하고 push. PR 없음.

출력 파일: result-comment.md, merge-comment.md
