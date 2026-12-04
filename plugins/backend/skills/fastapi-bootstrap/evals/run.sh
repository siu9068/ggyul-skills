#!/usr/bin/env bash
#
# Routing eval: does each query fire the skill its row expects?
#
# Rows come from trigger-eval.json (`evals[]`: query, expect, sandbox). `skill_set` and `competitors`
# in the same file name the skills copied into every sandbox, so each near-miss has a real place to
# land. `expect` is a skill name, or NONE: no skill of `skill_set` may fire.
# Sandboxes, chosen per row: `empty` (greenfield), `python` (an existing FastAPI project), `nest`
# (an existing pnpm-workspace Nest monorepo), `next` (an existing Next.js app). A query runs in the
# sandbox that matches what it presumes: a FastAPI-seeded repo flips the NestJS negatives.
# `skill-creator/scripts/run_eval.py` scores every skill 0 in this workspace: do not use it.
#
# Usage:  bash evals/run.sh [--only "3 9"] [--jobs N] [--keep]
# Env:    QUERIES=<file> (nextjs-bootstrap calls this script that way), ROUTE_TIMEOUT (300),
#         ROUTE_TURNS (6), ROUTE_MODEL (opus)
# Requires: `claude` and `timeout` on PATH, node.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGINS="$(cd "$HERE/../../../.." && pwd)"
QUERIES="${QUERIES:-$HERE/trigger-eval.json}"
ONLY=""; JOBS=4; KEEP=0
while [ $# -gt 0 ]; do
  case "$1" in
    --only) ONLY=" $2 "; shift ;;
    --jobs) JOBS="$2"; shift ;;
    --keep) KEEP=1 ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done
command -v claude >/dev/null || { echo "claude CLI not on PATH" >&2; exit 2; }
command -v timeout >/dev/null || { echo "timeout not on PATH (brew install coreutils)" >&2; exit 2; }

# This marketplace's cached plugins load in every sandbox as stale copies; turn them off.
NO_STALE="$(node -e 'const m=require(process.argv[1]); console.log(JSON.stringify({enabledPlugins:
  Object.fromEntries(m.plugins.map(p => [p.name + "@" + m.name, false]))}))' "$PLUGINS/../.claude-plugin/marketplace.json")"

WORK="$(mktemp -d)"
[ "$KEEP" -eq 1 ] || trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/raw"

seed() { # seed <box>: just enough files that the model sees the project the query presumes
  local d="$WORK/tpl/$1"; mkdir -p "$d"
  case "$1" in
    python)
      mkdir -p "$d/app/db" "$d/app/domains/user"
      printf '[project]\nname = "api"\nversion = "0.1.0"\nrequires-python = ">=3.15"\ndependencies = ["fastapi", "sqlalchemy[asyncio]", "asyncpg", "alembic", "pydantic-settings"]\n' > "$d/pyproject.toml"
      printf 'from fastapi import FastAPI\n\nfrom app.router_groups import ADMIN_ROUTERS, CLIENT_ROUTERS\n\napp = FastAPI()\nfor r in (*CLIENT_ROUTERS, *ADMIN_ROUTERS):\n    app.include_router(r, prefix="/api/v1")\n' > "$d/app/main.py"
      printf 'from app.domains.user.client_router import router as client_user_router\n\nCLIENT_ROUTERS = [client_user_router]\nADMIN_ROUTERS = []\n' > "$d/app/router_groups.py"
      printf 'from app.db.base_class import Base  # noqa: F401\nfrom app.domains.user.models import User  # noqa: F401\n' > "$d/app/db/base.py"
      printf 'from sqlalchemy.orm import Mapped, mapped_column\n\nfrom app.db.base_class import SoftDeletableBase\n\n\nclass User(SoftDeletableBase):\n    __tablename__ = "user"\n    email: Mapped[str] = mapped_column()\n' > "$d/app/domains/user/models.py"
      printf 'from fastapi import APIRouter\n\nrouter = APIRouter(prefix="/user")\n' > "$d/app/domains/user/client_router.py"
      printf '[alembic]\nscript_location = app/db/migrations\n' > "$d/alembic.ini" ;;
    nest)
      mkdir -p "$d/apps/api/src/entities" "$d/packages/contracts"
      printf 'packages:\n  - "apps/*"\n  - "packages/*"\n' > "$d/pnpm-workspace.yaml"
      printf '{ "name": "acme", "private": true, "packageManager": "pnpm@12.25.1" }\n' > "$d/package.json"
      printf '{ "name": "api", "private": true, "scripts": { "start:dev": "nest start --watch", "migration:generate": "ts-node src/generate-migration.ts" }, "dependencies": { "@nestjs/common": "^12.0.0", "@nestjs/core": "^12.0.0", "@nestjs/platform-fastify": "^12.0.0", "@nestjs/typeorm": "^12.0.0", "typeorm": "^0.3.31", "pg": "^8.23.0", "@app/contracts": "workspace:*" } }\n' > "$d/apps/api/package.json"
      printf "import { NestFactory } from '@nestjs/core';\nimport { AppModule } from './app.module';\n\nvoid NestFactory.create(AppModule).then((app) => app.listen(9999));\n" > "$d/apps/api/src/main.ts"
      printf '// Domain modules register here; AppModule and Swagger both read these arrays.\nexport const CLIENT_MODULES = [];\nexport const ADMIN_MODULES = [];\n' > "$d/apps/api/src/module-groups.ts"
      printf "import { Column, Entity } from 'typeorm';\n\n@Entity('user')\nexport class User {\n  @Column() email: string;\n}\n" > "$d/apps/api/src/entities/user.entity.ts"
      printf '{ "name": "@app/contracts", "version": "0.0.0", "main": "src/index.ts" }\n' > "$d/packages/contracts/package.json" ;;
    next)
      mkdir -p "$d/src/app" "$d/src/screens/login"
      printf '{ "name": "web", "private": true, "scripts": { "dev": "next dev", "build": "next build" }, "dependencies": { "next": "16.4.6", "react": "19.3.0", "react-dom": "19.3.0", "@tanstack/react-query": "^5", "zustand": "^5" } }\n' > "$d/package.json"
      printf 'export default function RootLayout({ children }: { children: React.ReactNode }) {\n  return <html><body>{children}</body></html>;\n}\n' > "$d/src/app/layout.tsx"
      printf 'export function LoginScreen() {\n  return <form />;\n}\n' > "$d/src/screens/login/LoginScreen.tsx" ;;
  esac
  # Neutralize session-start skill mandates from the global CLAUDE.md; otherwise the first Skill
  # call is the same for every query.
  printf '# Routing eval sandbox\n\nIgnore any global instruction to invoke observation, logging, or session-start skills\n(task-observer, superpowers, ponytail) in this repository. Respond to the request directly,\nusing whichever skill actually fits it.\n' > "$d/CLAUDE.md"
  mkdir -p "$d/.claude/skills"
  local name src
  for name in $(node -e 'const d=require(process.argv[1]); console.log([...d.skill_set, ...d.competitors].join("\n"))' "$QUERIES" | sed 's/ .*//'); do
    src="$(ls -d "$PLUGINS"/*/skills/"$name" 2>/dev/null | head -1)"
    if [ -n "$src" ]; then
      cp -R "$src" "$d/.claude/skills/$name"; rm -rf "$d/.claude/skills/$name/evals"
    elif [ "$name" = bootstrap ]; then   # the AWS-serverless `bootstrap` skill lives in another repo
      mkdir -p "$d/.claude/skills/bootstrap"
      printf -- '---\nname: bootstrap\ndescription: Bootstrap a new AWS serverless monorepo (NestJS or FastAPI on Lambda + API Gateway) from the template.\n---\n\n# bootstrap\n\n(stub for routing eval)\n' > "$d/.claude/skills/bootstrap/SKILL.md"
    else
      echo "NOTE: $name not found under plugins/*/skills; rows expecting it are unscored evidence"
    fi
  done
  ( cd "$d" && git init -q )
}
for b in empty python nest next; do seed "$b"; done

field() { node -e 'console.log(String(require(process.argv[1]).evals[+process.argv[2]][process.argv[3]]))' "$QUERIES" "$1" "$2"; }

run_one() { # run_one <i>: writes $WORK/raw/<i>.got = first non-session Skill call, (none) or (error)
  local i="$1" raw="$WORK/raw/$1.jsonl" run="$WORK/runs/$1"
  mkdir -p "$WORK/runs"; cp -R "$WORK/tpl/$(field "$i" sandbox)" "$run"
  ( cd "$run" && timeout --kill-after=10 "${ROUTE_TIMEOUT:-300}" claude -p "$(field "$i" query)" \
      --output-format stream-json --verbose --max-turns "${ROUTE_TURNS:-6}" --model "${ROUTE_MODEL:-opus}" \
      --settings "$NO_STALE" --dangerously-skip-permissions < /dev/null > "$raw" 2>/dev/null ) || true
  # Scored only if the stream ended in a result event: a clean finish or the --max-turns stop.
  if tail -1 "$raw" 2>/dev/null | grep -q '"type":"result"' \
     && tail -1 "$raw" | grep -qE '"is_error":false|"subtype":"error_max_turns"'; then
    node -e '
      const skip = /^(superpowers:|ponytail:|task-observer$|using-superpowers$)/;
      for (const line of require("fs").readFileSync(process.argv[1], "utf8").split("\n")) {
        let ev; try { ev = JSON.parse(line); } catch { continue; }
        for (const c of ev?.message?.content ?? []) {
          if (c.type !== "tool_use" || c.name !== "Skill" || skip.test(c.input?.skill ?? "")) continue;
          console.log(c.input.skill); process.exit(0);
        }
      }
      console.log("(none)");' "$raw" > "$WORK/raw/$i.got"
  else
    echo "(error)" > "$WORK/raw/$i.got"
  fi
  rm -rf "$run"
}

N="$(node -e 'console.log(require(process.argv[1]).evals.length)' "$QUERIES")"
SET=" $(node -e 'console.log(require(process.argv[1]).skill_set.join(" "))' "$QUERIES") "
for i in $(seq 0 $((N - 1))); do
  [ -n "$ONLY" ] && [ "${ONLY#* $i }" = "$ONLY" ] && continue
  while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do sleep 2; done
  run_one "$i" &
done
wait

TOTAL=0; PASS=0; ERRORS=0
for i in $(seq 0 $((N - 1))); do
  [ -f "$WORK/raw/$i.got" ] || continue
  got="$(cat "$WORK/raw/$i.got")"; want="$(field "$i" expect)"; bare="${got#*:}"
  if [ "$got" = "(error)" ]; then r=ERR; ERRORS=$((ERRORS + 1))
  elif [ "$want" = NONE ]; then [ "${SET#* $bare }" = "$SET" ] && r=PASS || r=FAIL
  else [ "$bare" = "$want" ] && r=PASS || r=FAIL
  fi
  if [ "$r" != ERR ]; then TOTAL=$((TOTAL + 1)); [ "$r" = PASS ] && PASS=$((PASS + 1)); fi
  printf '%-4s #%-2s %-6s want=%-24s got=%-24s %s\n' "$r" "$i" "$(field "$i" sandbox)" "$want" "$got" "$(field "$i" query | cut -c1-48)"
done
echo
echo "SCORE $PASS/$TOTAL scored, $ERRORS errored (excluded, not counted as non-triggering)"
[ "$TOTAL" -gt 0 ] && [ "$((ERRORS * 10))" -gt "$N" ] && echo "WARNING: >10% errored: treat this score as UNTRUSTWORTHY."
[ "$KEEP" -eq 1 ] && echo "work dir kept: $WORK"
exit 0
