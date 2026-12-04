# Convention Audit

## 개요

프로젝트의 AI 코딩 컨벤션 파일(AGENTS.md, CLAUDE.md, .cursorrules 등)을 기준으로 실제 코드가 규칙을 준수하는지 감사하고, 위반 사항을 리포트한 뒤 사용자 승인 후 자동 수정까지 수행하는 스킬.

## 사용 방법

수동 호출: `convention audit`, `컨벤션 감사`, `컨벤션 검사`, `규칙 준수 확인`

## 주요 기능

- **멀티 SaaS 지원**: AGENTS.md (OpenCode, Codex CLI), CLAUDE.md (Claude Code), .cursorrules (Cursor), copilot-instructions.md (GitHub Copilot), .windsurfrules (Windsurf), .clinerules (Cline/Roo Code)
- **자동/수동 감지 선택**: 프로젝트 루트에서 컨벤션 파일 자동 탐색 또는 사용자 지정 경로
- **하이브리드 스캔**: 변경된 파일만 (git diff) + 전체 디렉토리 스캔 모두 지원
- **3단계 규칙 검증**:
  - 패턴 규칙 — Grep/AST-grep 자동화
  - 구조 규칙 — 디렉토리/파일 구조 검증
  - 의미 규칙 — LLM 분석 기반 자연어 규칙 검증
- **승인 후 수정**: 위반 리포트 → 사용자 승인 → 자동 수정 → 재검증

## 구조

```
convention-audit/
├── SKILL.md                          # 핵심 워크플로우 (6단계)
├── README.md                         # 한국어 설명 (이 파일)
└── references/
    └── convention-files.md           # SaaS별 컨벤션 파일 형식, 위치, 파싱 전략
```

## 위반 심각도

| 심각도 | 기준 |
|--------|------|
| CRITICAL | 금지 패턴이 코드에 존재 (명시적 ❌ 또는 "금지" 규칙 위반) |
| HIGH | 필수 패턴이 누락 (명시적 ✅ 또는 "필수" 규칙 미준수) |
| MEDIUM | 구조적 컨벤션 불일치 (디렉토리, 네이밍, 조직) |
| LOW | 의미 규칙 잠재적 위반 (LLM 판단, 오탐 가능) |
