---
tags: [jira-with-feature-builder-parallel]
max_turns: 400
timeout_seconds: 3600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, Agent, Task, SendMessage]
---

지라 IES 스토리 {{STORY_KEYS}} 한꺼번에 병렬로 개발해줘. 새로 만드는 이슈 요약 앞에는 [eval]을 붙여줘. 이번 테스트 이슈와 하위 작업의 생성, 수정, 상태 전이, 결과 코멘트를 승인해. 확인 없이 권장값으로 진행해.
스토리별 로컬 커밋과 기준 브랜치 병합도 승인해.
