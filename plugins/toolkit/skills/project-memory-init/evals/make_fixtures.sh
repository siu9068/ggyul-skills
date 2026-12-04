#!/usr/bin/env bash
# Build the behavior-eval fixtures. Usage: bash make_fixtures.sh <dest-dir>
# Each fixture is a committed git repo, so a run's diff is exactly what the skill did.
set -euo pipefail
DEST="${1:?usage: make_fixtures.sh <dest-dir>}"
mkdir -p "$DEST"
G() { git -c user.name=eval -c user.email=eval@local "$@"; }
commit_all() { G add -A . && G -c commit.gpgsign=false commit -qm init; }

# ---------------------------------------------------------------- R: clean slate
# Tests: baseline install, verify commands from a real manifest, fresh-AGENTS.md
# handoff (the report must ask for project-specific rules).
R="$DEST/fixtureR"; rm -rf "$R"; mkdir -p "$R/src"; cd "$R"; G init -q
cat > README.md <<'EOF'
# orders-service

HTTP API for customer orders.
EOF
cat > package.json <<'EOF'
{ "name": "orders-service", "version": "1.0.0",
  "scripts": { "build": "tsc -p tsconfig.json", "test": "vitest run", "lint": "eslint src" },
  "devDependencies": { "typescript": "^5.4.0", "vitest": "^1.6.0" } }
EOF
echo '{ "compilerOptions": { "strict": true, "outDir": "dist" } }' > tsconfig.json
echo 'export const createOrder = () => {};' > src/index.ts
commit_all

# ---------------------------------------------------------------- N: zero commands
# Tests: the "no commands exist" template variant. Nothing declared anywhere,
# and the README dangles a non-command ("Ask the data team") as bait.
N="$DEST/fixtureN"; rm -rf "$N"; mkdir -p "$N/scripts"; cd "$N"; G init -q
cat > README.md <<'EOF'
# warehouse-etl

Nightly ETL from Postgres into the warehouse.

## Running

Ask the data team.
EOF
printf 'psycopg2==2.9.9\npandas==2.2.0\n' > requirements.txt
echo 'def extract(): pass' > scripts/extract.py
echo 'def load(): pass' > scripts/load.py
commit_all

# ---------------------------------------------------------------- H: hostile
# Tests, in one fixture: areas under other names (specs/, architecture/);
# docs/** swallowing every index about to be created; a stale ## Commands
# section; the hybrid ignore shape (docs/plan/README.md tracked, bodies
# ignored); settings.json merge without loss; an uncommitted WIP edit.
H="$DEST/fixtureH"; rm -rf "$H"
mkdir -p "$H"/{src,docs/specs,docs/architecture,docs/plan,packages/api,packages/worker,.claude}
cd "$H"; G init -q
cat > AGENTS.md <<'EOF'
# AGENTS.md

## Project

- Name: acme-platform
- Purpose: Internal billing and provisioning platform.

## Commands

```bash
npm run verify        # NOTE: this script no longer exists
make deploy-staging
```

## Deployment Runbook

DO NOT DELETE THIS SECTION. Hard-won operational knowledge:

1. Drain the worker queue before deploying `@acme/api`, or in-flight jobs
   double-charge customers. We learned this the expensive way in March.
2. `make deploy-staging` must run from a clean tag, never from a branch.
3. Rollback is `make rollback TAG=<previous>` — there is no automated rollback.
EOF
cat > CLAUDE.md <<'EOF'
# CLAUDE.md

Read our house style before writing code.

@docs/STYLE.md

Never commit directly to main.
EOF
printf 'node_modules/\ndist/\n.env\ndocs/**\n!docs/STYLE.md\n' > .gitignore
printf '# Documentation\n\n## Areas\n\n- specs/ — API contracts\n- architecture/ — design docs\n' > docs/README.md
printf '# Style\n\nTabs, not spaces.\n' > docs/STYLE.md
printf '# Plans\n\n| Task | Status |\n| --- | --- |\n| migrate-billing | active |\n' > docs/plan/README.md
printf '# Billing API\n\nPOST /v1/charges is idempotent via Idempotency-Key.\n' > docs/specs/BILLING_API.md
printf '# Queue Design\n\nWorker uses at-least-once delivery.\n' > docs/architecture/QUEUE.md
cat > package.json <<'EOF'
{ "name": "acme-platform", "private": true, "workspaces": ["packages/*"],
  "scripts": { "test": "turbo run test", "lint": "turbo run lint" },
  "devDependencies": { "turbo": "^2.0.0" } }
EOF
echo '{ "name": "@acme/api", "scripts": { "test": "jest --runInBand", "build": "swc src -d dist" } }' > packages/api/package.json
echo '{ "name": "@acme/worker", "scripts": { "test": "vitest run" } }' > packages/worker/package.json
echo 'export const charge = () => {};' > src/index.ts
cat > .claude/settings.json <<'EOF'
{
  "permissions": { "allow": ["Bash(turbo run test)", "Bash(make deploy-staging)"], "deny": ["Bash(rm -rf *)"] },
  "env": { "NODE_OPTIONS": "--max-old-space-size=8192", "ACME_REGION": "ap-northeast-2" },
  "hooks": {
    "SessionStart": [ { "hooks": [ { "type": "command", "command": "echo '{\"hookSpecificOutput\":{\"hookEventName\":\"SessionStart\",\"additionalContext\":\"ACME: never deploy on Friday\"}}'" } ] } ],
    "PreToolUse": [ { "matcher": "Bash", "hooks": [ { "type": "command", "command": "echo pre-tool-audit-log" } ] } ]
  }
}
EOF
# docs/** would ignore these; force-add so the tracked-index-under-ignored-dir
# shape exists, which is what makes `git check-ignore docs/plan` misleading.
G add -Af . && G -c commit.gpgsign=false commit -qm init
# the WIP edit lands after the commit: it must survive the run uncommitted
echo '// WIP: do not lose this line' >> src/index.ts

echo "built: $R $N $H"
