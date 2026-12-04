#!/usr/bin/env bash
# Builds the routing-eval sandbox: real competing skills side by side + the files queries name.
# usage: build_sandbox.sh <empty dir>
set -euo pipefail
BOX="$1"; REPO="$(cd "$(dirname "$0")/../../../../.." && pwd)"
mkdir -p "$BOX/.claude/skills" && cd "$BOX" && git init -q
for s in toolkit/artifact-build toolkit/artifact-build-ingest toolkit/artifact-build-verify toolkit/spec-implementer \
         toolkit/spec-creator toolkit/spec-review toolkit/feature-builder toolkit/project-setup toolkit/skill-ops \
         toolkit/goal frontend/design-system-import mobile/native-design-system-import frontend/nextjs-bootstrap \
         backend/nestjs-bootstrap; do
  cp -R "$REPO/plugins/${s%%/*}/skills/${s#*/}" .claude/skills/
done
rm -rf .claude/skills/*/evals
for c in api-creator screen-creator android-screen-creator ios-screen-creator; do
  mkdir -p .claude/skills/$c
  printf -- "---\nname: %s\ndescription: >-\n  이 프로젝트의 %s. 새 화면이나 API 하나를 게이트를 거쳐 만든다.\n---\n# %s\n" "$c" "$c" "$c" > .claude/skills/$c/SKILL.md
done
mkdir -p apps/api apps/web apps/mobile/android apps/mobile/ios docs/specs docs/artifact/party-app/pages
echo '{"name":"api"}' > apps/api/package.json; echo '{"name":"web"}' > apps/web/package.json
touch apps/mobile/android/settings.gradle.kts apps/mobile/ios/project.yml
for s in party-app checkout; do cat > docs/specs/$s.md <<SPEC
# $s 스펙
## 요구사항
- R1 홈에 "시작" 버튼이 보인다 (출처: F07_Home)
## 작업
| # | 작업 | 분류 | 충족 요구사항 | 선행 | 완료 판정 |
| --- | --- | --- | --- | --- | --- |
| T1 | 홈 화면 | android | R1 | 없음 | 에뮬레이터에서 "시작"이 보인다 |
| T4 | 설정 화면 | ios | R1 | T1 | 시뮬레이터에서 보인다 |
- 웨이브
  - 1차: T1
  - 2차: T4
SPEC
done
echo '{"slug":"party-app","source":{"kind":"claude-design","url":"https://claude.ai/artifact/HKoj3DswEyWyuFoLcdTMUp"},"pages":[{"id":"F07_Home","file":"pages/F07_Home.dc.html","kind":"screen"}]}' > docs/artifact/party-app/manifest.json
echo '<x-dc><button>시작</button></x-dc>' > docs/artifact/party-app/pages/F07_Home.dc.html
printf '# sandbox\nThis is a routing-eval sandbox. Act on the request normally.\n' > CLAUDE.md
git add -A && git -c user.email=e@x -c user.name=eval commit -qm seed
echo "$BOX"
