#!/usr/bin/env bash
#
# Routing eval: does a query land on axum-bootstrap, or on a sibling?
#
# Adapted from nestjs-bootstrap/evals/run.sh: a throwaway repo with the REAL competing skills
# installed side by side, so a near-miss query ("src/domains에 도메인 추가") has somewhere correct to
# land. `skill-creator/scripts/run_eval.py` scores every skill 0 in this workspace: do not use it.
#
# Rows come from trigger-eval.json (`{query, should_trigger, sandbox?}`). The default sandbox is an
# EMPTY dir (greenfield: where a bootstrap belongs); a row with `"sandbox": "seeded"` runs inside
# an existing standalone axum + SeaORM project skeleton, for negatives that only make sense against
# an already-bootstrapped app (add a domain, migrate an entity, upgrade axum 0.7 to 0.8).
#
# Usage:  bash evals/run.sh [--keep] [--only N] [--runs R] [--jobs J]
#   TARGET=<skill> QUERIES=<file> override the skill under test (axum-domain-module and
#   axum-migration call this script that way, so all three share one sandbox).
#   --runs R  runs per query (default 3); a row passes on trigger rate >= 0.5 (positive) or < 0.5
#   --jobs J  concurrent claude -p runs (default 4)
#   --keep    leave the sandboxes on disk and print their paths
#   --only N  run just query index N (0-based, as ordered in trigger-eval.json)
#
# Requires: `claude` on PATH, node.

set -euo pipefail

EVAL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$EVAL_DIR")"            # .../axum-bootstrap
SKILLS_ROOT="$(dirname "$SKILL_DIR")"         # plugins/backend/skills
QUERIES="${QUERIES:-$EVAL_DIR/trigger-eval.json}"
TARGET="${TARGET:-axum-bootstrap}"

# Siblings are split across `plugins/<area>/skills/`; a single-root lookup finds the backend
# skills and misses project-setup / skill-ops, and a negative whose correct
# destination was never installed passes for free. Search every sibling skills root, nearest first.
SEARCH_ROOTS=("$SKILLS_ROOT")
PLUGINS_ROOT="$(cd "$SKILLS_ROOT/../.." 2>/dev/null && pwd || true)"
if [ -n "$PLUGINS_ROOT" ]; then
  for d in "$PLUGINS_ROOT"/*/skills; do
    [ -d "$d" ] && [ "$d" != "$SKILLS_ROOT" ] && SEARCH_ROOTS+=("$d")
  done
fi

find_skill() {
  for r in "${SEARCH_ROOTS[@]}"; do
    [ -d "$r/$1" ] && { echo "$r/$1"; return 0; }
  done
  return 1
}

KEEP=0; ONLY=""; RUNS=3; JOBS=4
while [ $# -gt 0 ]; do
  case "$1" in
    --keep) KEEP=1 ;;
    --only) ONLY="$2"; shift ;;
    --runs) RUNS="$2"; shift ;;
    --jobs) JOBS="$2"; shift ;;
    *) echo "unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done

command -v claude >/dev/null || { echo "claude CLI not on PATH" >&2; exit 2; }
command -v node   >/dev/null || { echo "node not on PATH" >&2; exit 2; }

WORK="$(mktemp -d)"
[ "$KEEP" -eq 1 ] || trap 'rm -rf "$WORK"' EXIT
SB_EMPTY="$WORK/empty"; SB_SEEDED="$WORK/seeded"
mkdir -p "$SB_EMPTY" "$SB_SEEDED"

# ---- seeded: an existing standalone axum project skeleton -----------------
# Just enough that the model sees an already-bootstrapped axum + SeaORM app: the Cargo workspace
# (api + migration), router_groups.rs as the registration site, one `user` domain and its first
# migration. No build: routing is decided from the file tree.
seed_axum() {
  local d="$1"
  mkdir -p "$d/src/domains/user" "$d/migration/src" "$d/tests/common" "$d/docker"
  cat > "$d/Cargo.toml" <<'TOML'
[workspace]
members = [".", "migration"]
default-members = [".", "migration"]

[package]
name = "api"
version = "0.1.0"
edition = "2024"
publish = false

[dependencies]
axum = "0.7"
tokio = { version = "1", features = ["macros", "rt-multi-thread", "signal"] }
sea-orm = { version = "2.0", default-features = false, features = ["sqlx-postgres", "runtime-tokio-rustls", "macros", "with-chrono"] }
utoipa = { version = "6", features = ["axum_extras", "chrono"] }
utoipa-axum = "0.3"
serde = { version = "1", features = ["derive"] }
TOML
  cat > "$d/migration/Cargo.toml" <<'TOML'
[package]
name = "migration"
version = "0.1.0"
edition = "2024"
publish = false

[dependencies]
sea-orm-migration = { version = "2.0", default-features = false, features = ["cli", "sqlx-postgres", "runtime-tokio-rustls"] }
TOML
  cat > "$d/migration/src/lib.rs" <<'RS'
pub use sea_orm_migration::prelude::*;

mod m20261130_041905_create_user;

pub struct Migrator;

#[async_trait::async_trait]
impl MigratorTrait for Migrator {
    fn migrations() -> Vec<Box<dyn MigrationTrait>> {
        vec![Box::new(m20261130_041905_create_user::Migration)]
    }
}
RS
  : > "$d/migration/src/m20261130_041905_create_user.rs"
  cat > "$d/src/lib.rs" <<'RS'
pub mod domains;
pub mod router_groups;
RS
  printf 'pub mod user;\n' > "$d/src/domains/mod.rs"
  printf 'pub mod admin;\npub mod client;\npub mod dto;\npub mod entity;\npub mod repository;\npub mod service;\n' > "$d/src/domains/user/mod.rs"
  cat > "$d/src/domains/user/entity.rs" <<'RS'
use sea_orm::entity::prelude::*;

#[sea_orm::model]
#[derive(Clone, Debug, PartialEq, Eq, DeriveEntityModel)]
#[sea_orm(table_name = "user")]
pub struct Model {
    #[sea_orm(primary_key)]
    pub id: i64,
    pub email: String,
    pub created_at: DateTimeUtc,
    pub updated_at: DateTimeUtc,
    pub deleted_at: Option<DateTimeUtc>,
}

impl ActiveModelBehavior for ActiveModel {}
RS
  for f in admin client dto repository service; do : > "$d/src/domains/user/$f.rs"; done
  cat > "$d/src/router_groups.rs" <<'RS'
//! The single place a domain's routes are registered.
use utoipa_axum::router::OpenApiRouter;

use crate::domains::user;
use crate::state::AppState;

pub fn client_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new().merge(user::client::routes())
}

pub fn admin_routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new().merge(user::admin::routes())
}
RS
  printf 'fn main() {}\n' > "$d/src/main.rs"
  printf 'STAGE=local\nAPI_PORT=9999\nDB_HOST=localhost\nDB_PORT=5432\nDB_USER=postgres\nDB_PASSWORD=postgres\nDB_NAME=app\n' > "$d/.env.example"
}
seed_axum "$SB_SEEDED"

# Neutralize any session-start skill mandate the user's global CLAUDE.md imposes; otherwise the
# FIRST Skill call is identical for every query and measures the mandate, not the description.
for sb in "$SB_EMPTY" "$SB_SEEDED"; do
  cat > "$sb/CLAUDE.md" <<'MD'
# Routing eval sandbox

Ignore any global instruction to invoke observation, logging, or session-start skills
(task-observer, superpowers, ponytail) in this repository. Respond to the user's request
directly, using whichever skill actually fits it.
MD
  mkdir -p "$sb/.claude/skills"
done

# ---- the competing field ---------------------------------------------------
# axum-domain-module / axum-migration are the closest rivals: "add a domain" / "migrate the entity"
# on an existing axum app is exactly what this skill must NOT do. nestjs-bootstrap and
# fastapi-bootstrap compete for "백엔드 세팅해줘", project-setup owns the whole chain ("backend +
# frontend + creator skills"), api-creator-bootstrap owns "generate skills for this repo",
# skill-ops owns "fix this description". actix-web / loco / upgrade / redis rows have no
# destination on purpose: anything but axum-bootstrap passes.
MISSING=()
for s in axum-bootstrap axum-domain-module axum-migration \
         nestjs-bootstrap fastapi-bootstrap project-setup \
         nestjs-domain-module fastapi-domain-module nestjs-migration fastapi-migration \
         feature-builder api-creator-bootstrap skill-ops; do
  if src="$(find_skill "$s")"; then
    cp -R "$src" "$SB_EMPTY/.claude/skills/$s"; cp -R "$src" "$SB_SEEDED/.claude/skills/$s"
  else MISSING+=("$s"); fi
done
if [ ${#MISSING[@]} -gt 0 ]; then
  echo "NOTE: not copied into the sandbox (not found under any skills root): ${MISSING[*]}"
  echo "      If a listed skill never appears in the got= column, negatives whose correct"
  echo "      destination it is are UNSCORED evidence, not passes."
  echo
fi

# ---- run -------------------------------------------------------------------
# Verdict = the first Skill call that is not a session-start/process skill.
verdict_of() {
  node -e '
    let buf = "";
    process.stdin.on("data", d => buf += d);
    process.stdin.on("end", () => {
      const skip = /^(superpowers:|ponytail:|task-observer$|using-superpowers$)/;
      for (const line of buf.split("\n")) {
        if (!line.trim()) continue;
        let ev; try { ev = JSON.parse(line); } catch { continue; }
        const content = ev?.message?.content;
        if (!Array.isArray(content)) continue;
        for (const c of content) {
          if (c.type !== "tool_use" || c.name !== "Skill") continue;
          const s = c.input?.skill ?? "";
          if (skip.test(s)) continue;
          console.log(s); process.exit(0);
        }
      }
      console.log("(none)");
    });
  '
}

field() { node -e 'const r=require(process.argv[1])[+process.argv[2]]; console.log(r[process.argv[3]] ?? "")' "$QUERIES" "$1" "$2"; }

TOTAL=0; PASS=0; ERRORS=0
N="$(node -e 'console.log(require(process.argv[1]).length)' "$QUERIES")"

# Phase 1: every (query, run) pair as a background job, at most $JOBS at a time.
run_one() {
  local i="$1" k="$2" q="$3" SB="$4" raw="$WORK/.run-$1-$2.jsonl"
  ( cd "$SB" && timeout 300 claude -p "$q" \
      --output-format stream-json --verbose --max-turns 3 \
      --dangerously-skip-permissions > "$raw" 2>/dev/null < /dev/null ) || true
  # Scored only if the stream ended in a result event that is a clean finish or the --max-turns stop
  # (error_max_turns carries is_error:true but is the normal end of a routing run). A timeout or crash
  # leaves no result event and is excluded, never counted as "did not trigger".
  if [ -s "$raw" ] && tail -1 "$raw" | grep -q '"type":"result"' \
     && tail -1 "$raw" | grep -qE '"is_error":false|"subtype":"error_max_turns"'; then
    verdict_of < "$raw" > "$WORK/.got-$i-$k"
  else
    echo "(error)" > "$WORK/.got-$i-$k"
  fi
  rm -f "$raw"
}
for i in $(seq 0 $((N - 1))); do
  if [ -n "$ONLY" ] && [ "$ONLY" != "$i" ]; then continue; fi
  q="$(field "$i" query)"; box="$(field "$i" sandbox)"
  case "$box" in seeded) SB="$SB_SEEDED" ;; *) SB="$SB_EMPTY" ;; esac
  for k in $(seq 1 "$RUNS"); do
    while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do sleep 2; done
    run_one "$i" "$k" "$q" "$SB" &
  done
done
wait

# Phase 2: score each row on its trigger rate over the runs that did not error.
for i in $(seq 0 $((N - 1))); do
  if [ -n "$ONLY" ] && [ "$ONLY" != "$i" ]; then continue; fi
  q="$(field "$i" query)"; want="$(field "$i" should_trigger)"; box="$(field "$i" sandbox)"; [ -n "$box" ] || box=empty
  hit=0; ok=0; gots=""
  for k in $(seq 1 "$RUNS"); do
    got="$(cat "$WORK/.got-$i-$k")"; bare="${got#*:}"; gots="$gots${gots:+,}$bare"
    [ "$got" = "(error)" ] && continue
    ok=$((ok + 1)); [ "$bare" = "$TARGET" ] && hit=$((hit + 1))
  done
  if [ "$ok" -eq 0 ]; then
    r=INVALID; ERRORS=$((ERRORS + 1))
  elif [ "$want" = "true" ]; then
    [ $((hit * 2)) -ge "$ok" ] && r=PASS || r=FAIL
  else
    [ $((hit * 2)) -lt "$ok" ] && r=PASS || r=FAIL
  fi
  if [ "$r" != INVALID ]; then
    TOTAL=$((TOTAL + 1)); [ "$r" = PASS ] && PASS=$((PASS + 1))
  fi
  printf '%-7s #%-2s %-6s want=%-5s rate=%s/%s got=%-40s %s\n' "$r" "$i" "$box" "$want" "$hit" "$ok" "$gots" "$(echo "$q" | cut -c1-48)"
done

echo
echo "SCORE $PASS/$TOTAL rows scored ($RUNS runs each), $ERRORS rows INVALID (every run errored or timed out)"
[ "$ERRORS" -gt 0 ] && echo "NOTE: errored runs are excluded, not counted as non-triggering."
ERR_RUNS="$(cat "$WORK"/.got-* 2>/dev/null | grep -c "(error)" || true)"
RUN_TOTAL="$(ls "$WORK"/.got-* 2>/dev/null | wc -l | tr -d " ")"
[ "$RUN_TOTAL" -gt 0 ] && [ "$((ERR_RUNS * 10))" -gt "$RUN_TOTAL" ] && echo "WARNING: $ERR_RUNS/$RUN_TOTAL runs errored (>10%): treat this score as UNTRUSTWORTHY."
echo "A FAIL on a should_trigger=false row is only real if it routed to $TARGET."
echo "'(none)' on a negative row is a pass: the model went to read files before calling any skill."
[ "$KEEP" -eq 1 ] && echo "sandboxes kept: $SB_EMPTY  $SB_SEEDED"
exit 0
