# Phase 5: Persistence

The connection pool, and the `migration` crate with an empty `Migrator`. Schema changes
happen only through the `migration` binary: never at app boot, and SeaORM does not diff
entities against the database, so every migration statement is hand-written
(`axum-migration` owns that).

## src/db.rs

```rust
use std::time::Duration;

use sea_orm::{ConnectOptions, Database, DatabaseConnection, DbErr};

use crate::config::DbSettings;

/// Opens the connection pool. Schema changes happen only through the `migration` binary, never here.
pub async fn connect(settings: &DbSettings) -> Result<DatabaseConnection, DbErr> {
    Database::connect(connect_options(settings)).await
}

pub fn connect_options(settings: &DbSettings) -> ConnectOptions {
    let url = format!(
        "postgres://{}:{}/{}",
        settings.host, settings.port, settings.name
    );
    // Credentials go through sqlx options instead of the URL, so a password with `@` or `/` needs no escaping.
    let user = settings.user.clone();
    let password = settings.password.clone();

    let mut options = ConnectOptions::new(url);
    options
        .map_sqlx_postgres_opts(move |pg| pg.username(&user).password(&password))
        .max_connections(20)
        .min_connections(1)
        .connect_timeout(Duration::from_secs(5))
        .acquire_timeout(Duration::from_secs(5))
        .idle_timeout(Duration::from_secs(600))
        // Every statement at DEBUG (RUST_LOG=sqlx::query=debug to see them), anything slower than 1s at WARN.
        .sqlx_logging(true)
        .sqlx_logging_level(log::LevelFilter::Debug)
        .sqlx_slow_statements_logging_settings(log::LevelFilter::Warn, Duration::from_secs(1));
    options
}
```

`connect_options` is public because `tests/common/mod.rs` builds per-test connections
from it (testing.md). The pool cap (20) and the 5 s timeouts are deliberate: without a
timeout a down database hangs the boot instead of failing it. sqlx logs through `log`,
which `tracing-subscriber` picks up, but those lines carry no request span (G11, known
limit).

## migration/src/lib.rs (empty Migrator)

```rust
pub use sea_orm_migration::prelude::*;

pub struct Migrator;

#[async_trait::async_trait]
impl MigratorTrait for Migrator {
    fn migrations() -> Vec<Box<dyn MigrationTrait>> {
        vec![]
    }
}
```

**G1: the first migration is registered by hand.** With this empty `vec![]`,
`sea-orm-cli migrate generate create_user` appends `mod m<ts>_create_user;` at the end
of the file and does **not** add the `Box::new(...)` entry, and says nothing about it
(measured on sea-orm-cli 2.0.4, and re-checked on this exact file). The migration then
compiles, is never run, and `cargo run -p migration -- up` prints `No pending migrations`.
After generating the first migration, edit `lib.rs` by hand to this shape (move the `mod`
line up, add the entry), then `cargo fmt`:

```rust
pub use sea_orm_migration::prelude::*;

mod m20261130_041905_create_user;

pub struct Migrator;

#[async_trait::async_trait]
impl MigratorTrait for Migrator {
    fn migrations() -> Vec<Box<dyn MigrationTrait>> {
        vec![Box::new(m20261130_041905_create_user::Migration)]
    }
}
```

From the second migration on, the generator registers the entry itself (verified, also
after rustfmt reflowed the `vec!` over several lines). Phase 12 passes this to
`axum-migration`; check the result either way.

## migration/src/main.rs

Standalone shown; the monorepo `.env` path is below the block.

```rust
use std::time::Duration;

use sea_orm_migration::prelude::*;
use sea_orm_migration::sea_orm::{ConnectOptions, Database};

/// `cargo run -p migration -- <up|down|status|fresh|...>`, or `/app/migration up` in the image.
/// Reads the same DB_* variables as the api (repo-root `.env`, already-set variables win).
#[tokio::main]
async fn main() {
    let _ = dotenvy::from_path(concat!(env!("CARGO_MANIFEST_DIR"), "/../.env"));
    cli::run_cli_with_custom_connection(migration::Migrator, async || {
        Database::connect(connect_options()).await
    })
    .await;
}

fn connect_options() -> ConnectOptions {
    let mut missing = Vec::new();
    let mut var = |key: &str| {
        std::env::var(key).unwrap_or_else(|_| {
            missing.push(key.to_string());
            String::new()
        })
    };
    let host = var("DB_HOST");
    let user = var("DB_USER");
    let password = var("DB_PASSWORD");
    let name = var("DB_NAME");
    if !missing.is_empty() {
        eprintln!("missing environment variables: {}", missing.join(", "));
        std::process::exit(1);
    }
    let port = std::env::var("DB_PORT").unwrap_or_else(|_| "5432".to_string());

    let mut options = ConnectOptions::new(format!("postgres://{host}:{port}/{name}"));
    options
        .map_sqlx_postgres_opts(move |pg| pg.username(&user).password(&password))
        .connect_timeout(Duration::from_secs(5));
    options
}
```

Monorepo (`apps/api/migration` is three levels below the repo root):
```rust
    let _ = dotenvy::from_path(concat!(env!("CARGO_MANIFEST_DIR"), "/../../../.env"));
```

The CLI reads `DB_*` itself instead of reusing `api::config`, so the `migration` crate
does not depend on the web server crate and stays a small binary in the image. With no
`.env` it prints `missing environment variables: DB_HOST, DB_USER, DB_PASSWORD,
DB_NAME` and exits 1 (measured).

## Commands (what phase 12 and 13 run)

| Task | Command (from the api root) |
|---|---|
| new migration file | `sea-orm-cli migrate generate <name>` (default dir `./migration`), or `cd migration && cargo run -- generate <name>` |
| apply | `cargo run -p migration -- up` |
| roll back one | `cargo run -p migration -- down` (`-n N` for more) |
| status | `cargo run -p migration -- status` |
| drop all and re-apply | `cargo run -p migration -- fresh` (dev only) |
| in the image | `docker compose up` runs it first (the one-shot `migrate` service, infra.md); by hand `docker compose run --rm app /app/migration up` |

- **G2: never `cargo run -p migration -- generate <name>` from the api root.** It ran with
  the root as cwd and wrote the new file into `./src/`, the api crate (measured). Generate
  with `sea-orm-cli` from the api root, or `cd migration` first.
- Apply and roll back only through `cargo run -p migration`. `sea-orm-cli migrate up`
  reads `DATABASE_URL`, which this project does not set.
- **G4: `table_auto()` / `timestamps()` helpers create `timestamp` without time zone.**
  Migrations write `timestamp_with_time_zone_default_now("created_at")` and friends
  explicitly. The entity side (`#[sea_orm::model]` above `DeriveEntityModel`, G3) is
  `axum-domain-module`'s convention.

## Gate

`src/db.rs`, `migration/src/lib.rs` (empty `vec![]`) and `migration/src/main.rs` exist,
the `.env` paths match the layout (standalone `/../.env`, monorepo `/../../../.env`), and
no file under `src/` runs migrations. `cargo build` exits 0: it compiles the migration
CLI, and the api is still the phase 1 placeholder (`src/config.rs` and `src/db.rs` are not
wired in until `src/lib.rs` in phase 6). The database connection
check is `cargo run -p migration -- status` as the first DB step of phase 13, since the
database only exists after phase 10.
