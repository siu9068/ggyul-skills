#!/usr/bin/env bash
# 라우팅 eval 샌드박스: 이 세트 + backlog-creator + 경쟁 스킬을 나란히 깔고, 쿼리가 가리키는 연결된 캔버스 사본을 둔다.
# usage: build_sandbox.sh <빈 디렉터리>
set -euo pipefail
BOX="$1"; REPO="$(cd "$(dirname "$0")/../../../../.." && pwd)"
mkdir -p "$BOX/.claude/skills" && cd "$BOX" && git init -q
for s in artifact-sync artifact-sync-init artifact-sync-status artifact-sync-pull artifact-sync-push artifact-sync-export artifact-sync-docs \
         backlog-creator artifact-build artifact-build-ingest artifact-build-verify jira-with-feature-builder feature-builder \
         spec-creator spec-implementer slide-creator skill-ops onboarding-atlas; do
  cp -R "$REPO/plugins/toolkit/skills/$s" .claude/skills/
done
rm -rf .claude/skills/*/evals
D=docs/artifacts/docs-qc
mkdir -p .artifact "$D/project" "$D/md"
cat > .artifact/manifest.json <<'J'
{"version": 1, "artifacts": [{"id": "docs-qc", "url": "https://claude.ai/artifact/EvalFake0001", "title": "Docs QC 기획 산출물",
 "dir": "docs/artifacts/docs-qc", "baseline": {"synced_at": "2026-11-27T00:00:00Z", "files": {}}}]}
J
cat > "$D/project/canvas.json" <<'J'
{"v":3,"title":"Docs QC 기획 산출물","pages":[{"id":"prd","name":"PRD"},{"id":"spec","name":"기능정의서"},{"id":"story","name":"스토리보드"}],
 "boards":{"Main.dc.html":{"title":"PRD 1/1","page":"prd"},"spec-02.dc.html":{"title":"기능정의서 2/3 · F-VER 판정","page":"spec"},
 "story-09.dc.html":{"title":"스토리보드 9/23 · SCR-03 문서 검토","page":"story"}},"order":["Main.dc.html","spec-02.dc.html","story-09.dc.html"],"notes":{}}
J
for b in Main spec-02 story-09; do
  printf '<!doctype html><html><head><script src="./support.js"></script></head><body><x-dc><h1>%s</h1></x-dc><script type="text/x-dc" data-dc-script>class Component extends DCLogic{}</script></body></html>\n' "$b" > "$D/project/$b.dc.html"
done
printf '# Docs QC 기획 산출물\n\n| 보드 | 파일 |\n|---|---|\n| PRD 1/1 | `project/Main.dc.html` |\n| 스토리보드 9/23 · SCR-03 문서 검토 | `project/story-09.dc.html` |\n' > "$D/INDEX.md"
printf '# 스토리보드\n\n## 스토리보드 9/23 · SCR-03 문서 검토\n\n진입 조건: 목록에서 문서명 클릭\n' > "$D/md/story.md"
printf '# PRD\n\n## 목표\nCSR 문서 QC 시간을 줄인다\n' > "$D/md/prd.md"
printf '# 기능정의서\n\n## F-VER 판정\n| ID | 기능 |\n|---|---|\n| F-VER-03 | 이슈 선택 |\n' > "$D/md/spec.md"
printf '# README\n\n이 레포는 Docs QC 프로젝트다.\n' > README.md
printf '# sandbox\nThis is a routing-eval sandbox. Act on the request normally.\n' > CLAUDE.md
git add -A && git -c user.email=e@x -c user.name=eval commit -qm seed
echo "$BOX"
