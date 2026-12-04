# Phase 4: Config / env

Fail fast: read every variable once at boot, report every problem in one message, exit 1.
`Stage` keeps stage strings in one enum. Files under the api root unless marked
**repo root**.

## One env file, at the repo root

There is exactly one `.env`, at the **repo root**, in both layouts. Never `apps/api/.env`.
The api, the migration CLI, the tests and `docker-compose.yml` all need the same `DB_*`
and the same ports; a second file drifts into "it builds but it won't connect". In a
monorepo the web app appends its own keys to the same file.

One file means one namespace, so no bare framework names: **`API_PORT`, never `PORT`**
(Next.js reads `PORT` and would move the web container off 3000). Same for `HOST`,
`SECRET`, `DEBUG`.

Nothing finds the file by default. Three places load it, all required:

| Where | Path it loads | Why |
|---|---|---|
| `src/config.rs` | standalone `concat!(env!("CARGO_MANIFEST_DIR"), "/.env")`, monorepo `"/../../.env"` | `cargo run -p api` / `cargo test`, any cwd |
| `migration/src/main.rs` | standalone `"/../.env"`, monorepo `"/../../../.env"` (persistence.md) | the migration CLI never goes through `Settings` |
| `docker-compose.yml` | `env_file: [{ path: .env, required: false }]` (infra.md) | containers get variables, not the file |

`CARGO_MANIFEST_DIR` is the crate's directory **on the build machine**, baked in at
compile time. That is what makes the path independent of the cwd. In the Docker image the
path does not exist, `dotenvy` returns an error, the code ignores it (`let _ =`), and the
container reads only its environment. That is the intended behaviour, not a bug.

Variables already set in the process win over the file (`dotenvy::from_path` does not
overwrite), so compose's `environment:` block still overrides per service. That is how
`STAGE: docker` and `DB_HOST: db` reach the container.

## `.env.example` (repo root, committed)

```dotenv
STAGE=local
API_PORT=9999
# Browser origins that may call the api, comma-separated, no trailing slash (the Next.js dev server).
CORS_ORIGINS=http://localhost:3000
# DB_PORT is what host processes (cargo run, cargo test, the migration CLI) dial;
# DB_PORT_HOST is where compose publishes postgres. Keep them equal; change both when 5432 is taken.
DB_HOST=localhost
DB_PORT=5432
DB_PORT_HOST=5432
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=app
RUST_LOG=info
```

`CORS_ORIGINS` is a comma-separated list of browser origins, each exactly
`scheme://host[:port]` (what the browser sends in `Origin`), for example
`CORS_ORIGINS=http://localhost:3000,https://admin.example.com`. A trailing slash, a path or
`*` is reported as a problem at boot, because it would never match a browser request. Unset
or empty means no origin is allowed, which is right for an api no browser calls; the
example value is the Next.js dev server. Deployed stages list their real web origins.

`RUST_LOG` is read by `tracing_subscriber::EnvFilter` (observability.md), not by
`Settings`. `DB_PORT_HOST` is read only by compose. Inside the compose network the app
service overrides `DB_HOST: db, DB_PORT: 5432` (infra.md), so neither port number in
`.env` reaches the container.

The real `.env` is created from this file in phase 10, before the first step that needs
the database. Do not create it here, and never invent secrets.

## `.gitignore` (repo root)

Standalone:
```gitignore
/target
.env*
!.env.example
*.rs.bak
```

Monorepo (the Cargo `target/` sits under `apps/api`, and pnpm adds `node_modules/`):
```gitignore
target/
node_modules/
.env*
!.env.example
*.rs.bak
```

If a `.gitignore` already exists, append the missing lines and keep the rest. Check with
`git check-ignore -q .env.example` (exit 1 = correctly not ignored) and
`git check-ignore -q .env` (exit 0).

## src/stage.rs

```rust
/// Where the process runs. Every stage-dependent decision (docs, log format) reads this enum,
/// so stage strings never spread through the code.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stage {
    Local,
    Docker,
    Test,
    Dev,
    Staging,
    Prod,
}

impl Stage {
    pub fn parse(value: &str) -> Option<Stage> {
        match value {
            "local" => Some(Stage::Local),
            "docker" => Some(Stage::Docker),
            "test" => Some(Stage::Test),
            "dev" => Some(Stage::Dev),
            "staging" => Some(Stage::Staging),
            "prod" => Some(Stage::Prod),
            _ => None,
        }
    }

    /// A developer's machine or its compose stack: Swagger UI is mounted.
    pub fn is_local_like(self) -> bool {
        matches!(self, Stage::Local | Stage::Docker | Stage::Test)
    }
}
```

`Test` is what `tests/common/mod.rs` sets (testing.md), so tests see `/docs` and the
OpenAPI JSON. `Dev` and `Staging` are deployed stages and behave like `Prod`.

## src/config.rs

Standalone shown. Monorepo changes one line, the `.env` path (below the block).

```rust
use std::collections::HashMap;
use std::fmt;

use axum::http::{HeaderValue, Uri};

use crate::stage::Stage;

/// Every setting the api reads from the environment. Nothing else calls `std::env::var`.
#[derive(Clone)]
pub struct Settings {
    pub stage: Stage,
    pub api_port: u16,
    /// Browser origins allowed to call the api with credentials (lib.rs, `cors`).
    pub cors_origins: Vec<HeaderValue>,
    pub db: DbSettings,
}

#[derive(Clone)]
pub struct DbSettings {
    pub host: String,
    pub port: u16,
    pub user: String,
    pub password: String,
    pub name: String,
}

/// All problems found in the environment, reported together so one boot shows every fix.
#[derive(Debug)]
pub struct ConfigError(pub Vec<String>);

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        writeln!(f, "invalid environment ({} problems):", self.0.len())?;
        for problem in &self.0 {
            writeln!(f, "  - {problem}")?;
        }
        Ok(())
    }
}

impl std::error::Error for ConfigError {}

impl Settings {
    /// Loads the repo-root `.env` (if present), then reads the process environment.
    /// Variables already set in the environment win over the file, so compose and k8s can override it.
    pub fn from_env() -> Result<Settings, ConfigError> {
        // Standalone: the repo root is this crate's root. In a monorepo (apps/api) this is "/../../.env".
        let _ = dotenvy::from_path(concat!(env!("CARGO_MANIFEST_DIR"), "/.env"));
        let vars: HashMap<String, String> = std::env::vars().collect();
        Settings::from_vars(&vars)
    }

    pub fn from_vars(vars: &HashMap<String, String>) -> Result<Settings, ConfigError> {
        let mut problems = Vec::new();

        let stage = match vars.get("STAGE") {
            None => {
                problems.push("STAGE is required (local|docker|test|dev|staging|prod)".to_string());
                None
            }
            Some(value) => {
                let stage = Stage::parse(value);
                if stage.is_none() {
                    problems.push(format!(
                        "STAGE must be one of local|docker|test|dev|staging|prod, got {value:?}"
                    ));
                }
                stage
            }
        };
        let api_port = port(vars, "API_PORT", 9999, &mut problems);
        let cors_origins = origins(vars, "CORS_ORIGINS", &mut problems);
        let db = DbSettings {
            host: required(vars, "DB_HOST", &mut problems),
            port: port(vars, "DB_PORT", 5432, &mut problems),
            user: required(vars, "DB_USER", &mut problems),
            password: required(vars, "DB_PASSWORD", &mut problems),
            name: required(vars, "DB_NAME", &mut problems),
        };

        match stage {
            Some(stage) if problems.is_empty() => Ok(Settings {
                stage,
                api_port,
                cors_origins,
                db,
            }),
            _ => Err(ConfigError(problems)),
        }
    }
}

fn required(vars: &HashMap<String, String>, key: &str, problems: &mut Vec<String>) -> String {
    match vars.get(key) {
        Some(value) if !value.is_empty() => value.clone(),
        _ => {
            problems.push(format!("{key} is required"));
            String::new()
        }
    }
}

fn port(
    vars: &HashMap<String, String>,
    key: &str,
    default: u16,
    problems: &mut Vec<String>,
) -> u16 {
    match vars.get(key) {
        None => default,
        Some(value) => value.parse().unwrap_or_else(|_| {
            problems.push(format!("{key} must be a port number, got {value:?}"));
            default
        }),
    }
}

/// Comma-separated origins. Unset or empty allows no cross-origin caller.
fn origins(
    vars: &HashMap<String, String>,
    key: &str,
    problems: &mut Vec<String>,
) -> Vec<HeaderValue> {
    let mut origins = Vec::new();
    let Some(value) = vars.get(key) else {
        return origins;
    };
    for origin in value.split(',').map(str::trim).filter(|o| !o.is_empty()) {
        // Exactly `scheme://host[:port]`, as the browser sends it in `Origin`:
        // a path or a trailing slash would never match.
        let is_origin = origin.parse::<Uri>().is_ok_and(|uri| {
            let (Some(scheme), Some(authority)) = (uri.scheme(), uri.authority()) else {
                return false;
            };
            format!("{scheme}://{authority}") == origin
        });
        match HeaderValue::from_str(origin) {
            Ok(value) if is_origin => origins.push(value),
            _ => problems.push(format!(
                "{key} must be comma-separated origins like http://localhost:3000, got {origin:?}"
            )),
        }
    }
    origins
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reports_every_missing_and_invalid_var_at_once() {
        let vars = HashMap::from([("API_PORT".to_string(), "abc".to_string())]);

        let Err(ConfigError(problems)) = Settings::from_vars(&vars) else {
            panic!("expected a config error");
        };

        assert_eq!(
            problems,
            [
                "STAGE is required (local|docker|test|dev|staging|prod)",
                "API_PORT must be a port number, got \"abc\"",
                "DB_HOST is required",
                "DB_USER is required",
                "DB_PASSWORD is required",
                "DB_NAME is required",
            ]
        );
    }

    #[test]
    fn reads_cors_origins_and_reports_the_ones_that_are_not_origins() {
        let vars = HashMap::from([(
            "CORS_ORIGINS".to_string(),
            "http://localhost:3000, https://app.example.com,http://localhost:3000/,localhost:3000"
                .to_string(),
        )]);
        let mut problems = Vec::new();

        let origins = origins(&vars, "CORS_ORIGINS", &mut problems);

        assert_eq!(
            origins,
            ["http://localhost:3000", "https://app.example.com"]
        );
        assert_eq!(
            problems,
            [
                "CORS_ORIGINS must be comma-separated origins like http://localhost:3000, got \"http://localhost:3000/\"",
                "CORS_ORIGINS must be comma-separated origins like http://localhost:3000, got \"localhost:3000\"",
            ]
        );
    }
}
```

Monorepo, inside `from_env`:
```rust
        // apps/api -> the repo-root .env
        let _ = dotenvy::from_path(concat!(env!("CARGO_MANIFEST_DIR"), "/../../.env"));
```

`from_vars` takes a map so the unit test never touches the process environment (tests run
in parallel; `std::env::set_var` is `unsafe` in edition 2024 for that reason).

Unknown variables are ignored, so the web app's keys in the shared `.env` never fail the
api's boot. Add a setting by adding a field and one `required(...)` / `port(...)` /
`origins(...)` call;
nothing else in the code reads `std::env::var` (the migration CLI is the one exception,
persistence.md).

What a boot with no `.env` prints (measured), then exit 1:
```
invalid environment (5 problems):
  - STAGE is required (local|docker|test|dev|staging|prod)
  - DB_HOST is required
  - DB_USER is required
  - DB_PASSWORD is required
  - DB_NAME is required
```

## Gate

`src/stage.rs`, `src/config.rs`, repo-root `.env.example` and `.gitignore` exist. Every key
`from_vars` reads (`STAGE`, `API_PORT`, `CORS_ORIGINS`, `DB_HOST`, `DB_PORT`, `DB_USER`,
`DB_PASSWORD`, `DB_NAME`) is in `.env.example`, and every example key is read by `Settings`, compose or
`EnvFilter`. No `apps/api/.env*`, no bare `PORT`/`HOST`/`SECRET`/`DEBUG`.
`git check-ignore -q .env.example` exits 1. The two config unit tests run in phase 9's
first compile.
