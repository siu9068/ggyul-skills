# Phase 7: Observability

One error type with a NestJS-compatible body, request-id plus one tracing span per
request, and two health routes. All under the api root's `src/`.

## src/error.rs

```rust
use axum::Json;
use axum::http::StatusCode;
use axum::response::{IntoResponse, Response};
use sea_orm::{DbErr, SqlErr};
use serde::Serialize;
use utoipa::ToSchema;

/// The one error type handlers and services return. `IntoResponse` turns it into [`ErrorBody`].
/// `code` is the machine-readable value the frontend branches on; `message` is for people.
#[derive(Debug, thiserror::Error)]
pub enum AppError {
    #[error("{message}")]
    BadRequest { code: &'static str, message: String },
    #[error("validation failed: {0:?}")]
    Validation(Vec<String>),
    #[error("{message}")]
    Unauthorized { code: &'static str, message: String },
    #[error("{message}")]
    Forbidden { code: &'static str, message: String },
    #[error("{message}")]
    NotFound { code: &'static str, message: String },
    #[error("method not allowed")]
    MethodNotAllowed,
    #[error("request timed out")]
    Timeout,
    #[error("{message}")]
    Conflict { code: &'static str, message: String },
    #[error("database error")]
    Db(#[from] DbErr),
    #[error("internal error")]
    Internal(#[source] Box<dyn std::error::Error + Send + Sync>),
}

impl AppError {
    pub fn bad_request(code: &'static str, message: impl Into<String>) -> Self {
        AppError::BadRequest {
            code,
            message: message.into(),
        }
    }

    /// 401: the caller is not signed in. The auth layer raises `UNAUTHORIZED`.
    pub fn unauthorized(code: &'static str, message: impl Into<String>) -> Self {
        AppError::Unauthorized {
            code,
            message: message.into(),
        }
    }

    /// 403: the caller is signed in but may not do this. The auth layer raises `FORBIDDEN`.
    pub fn forbidden(code: &'static str, message: impl Into<String>) -> Self {
        AppError::Forbidden {
            code,
            message: message.into(),
        }
    }

    pub fn not_found(code: &'static str, message: impl Into<String>) -> Self {
        AppError::NotFound {
            code,
            message: message.into(),
        }
    }

    pub fn conflict(code: &'static str, message: impl Into<String>) -> Self {
        AppError::Conflict {
            code,
            message: message.into(),
        }
    }

    /// A failure that is not the caller's fault and has no code of its own (an outbound call, IO).
    /// Logged with its source chain and answered as a generic 500: `.map_err(AppError::internal)?`.
    pub fn internal(err: impl Into<Box<dyn std::error::Error + Send + Sync>>) -> Self {
        AppError::Internal(err.into())
    }
}

// Error response body, the same shape as the NestJS `AllExceptionsFilter` minus `path`
// (the `x-request-id` response header identifies the request instead).
#[derive(Debug, Serialize, ToSchema)]
#[serde(rename_all = "camelCase")]
pub struct ErrorBody {
    /// HTTP 상태 코드
    pub status_code: u16,
    /// 기계가 읽는 오류 코드 (FE는 이 값으로 분기한다)
    #[schema(example = "USER_NOT_FOUND")]
    pub code: String,
    /// 사람이 읽는 메시지. 검증 오류는 필드별 메시지 배열
    pub message: ErrorMessage,
    /// 발생 시각 (RFC 3339)
    pub timestamp: String,
}

#[derive(Debug, Serialize, ToSchema)]
#[serde(untagged)]
pub enum ErrorMessage {
    One(String),
    Many(Vec<String>),
}

impl IntoResponse for AppError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            AppError::BadRequest { code, message } => {
                (StatusCode::BAD_REQUEST, code, ErrorMessage::One(message))
            }
            AppError::Validation(messages) => (
                StatusCode::BAD_REQUEST,
                "VALIDATION_FAILED",
                ErrorMessage::Many(messages),
            ),
            AppError::Unauthorized { code, message } => {
                (StatusCode::UNAUTHORIZED, code, ErrorMessage::One(message))
            }
            AppError::Forbidden { code, message } => {
                (StatusCode::FORBIDDEN, code, ErrorMessage::One(message))
            }
            AppError::NotFound { code, message } => {
                (StatusCode::NOT_FOUND, code, ErrorMessage::One(message))
            }
            AppError::MethodNotAllowed => (
                StatusCode::METHOD_NOT_ALLOWED,
                "METHOD_NOT_ALLOWED",
                ErrorMessage::One("허용되지 않는 메서드입니다".to_string()),
            ),
            AppError::Timeout => (
                StatusCode::REQUEST_TIMEOUT,
                "REQUEST_TIMEOUT",
                ErrorMessage::One("요청 처리 시간이 초과되었습니다".to_string()),
            ),
            AppError::Conflict { code, message } => {
                (StatusCode::CONFLICT, code, ErrorMessage::One(message))
            }
            AppError::Db(err) => db_error_parts(err),
            AppError::Internal(err) => internal_error_parts(err.as_ref()),
        };

        let body = ErrorBody {
            status_code: status.as_u16(),
            code: code.to_string(),
            message,
            timestamp: chrono::Utc::now().to_rfc3339(),
        };
        (status, Json(body)).into_response()
    }
}

/// A `DbErr` that reached the handler unmapped. Services map the cases they understand
/// (e.g. a unique violation to `USER_EMAIL_TAKEN`) before this generic fallback sees them.
fn db_error_parts(err: DbErr) -> (StatusCode, &'static str, ErrorMessage) {
    if let Some(SqlErr::UniqueConstraintViolation(_)) = err.sql_err() {
        return (
            StatusCode::CONFLICT,
            "DUPLICATE",
            ErrorMessage::One("이미 존재하는 값입니다".to_string()),
        );
    }
    if let DbErr::RecordNotFound(_) = err {
        return (
            StatusCode::NOT_FOUND,
            "NOT_FOUND",
            ErrorMessage::One("대상을 찾을 수 없습니다".to_string()),
        );
    }
    internal_error_parts(&err)
}

/// 5xx must leave a trail: log the whole source chain, return a generic message.
fn internal_error_parts(err: &dyn std::error::Error) -> (StatusCode, &'static str, ErrorMessage) {
    tracing::error!(error = %err, source_chain = %source_chain(err), "unhandled error");
    (
        StatusCode::INTERNAL_SERVER_ERROR,
        "INTERNAL_ERROR",
        ErrorMessage::One("서버 오류가 발생했습니다".to_string()),
    )
}

fn source_chain(err: &dyn std::error::Error) -> String {
    let mut chain = err.to_string();
    let mut source = err.source();
    while let Some(cause) = source {
        chain.push_str(": ");
        chain.push_str(&cause.to_string());
        source = cause.source();
    }
    chain
}
```

### The wire shape

```json
{ "statusCode": 404, "code": "USER_NOT_FOUND", "message": "사용자를 찾을 수 없습니다", "timestamp": "2026-11-30T04:57:34.483511+00:00" }
{ "statusCode": 400, "code": "VALIDATION_FAILED", "message": ["email: 이메일 형식이 아닙니다"], "timestamp": "..." }
```

Same keys as `nestjs-bootstrap`'s `AllExceptionsFilter`, so one frontend error handler
serves either backend. **G16:** there is no `path` key. `IntoResponse` does not see the
request; the `x-request-id` response header (always set, an incoming one is kept)
identifies the request instead.

### Codes

| Code | Status | Raised by |
|---|---|---|
| `VALIDATION_FAILED` | 400 | `ValidatedJson` / `ValidatedQuery` rule violations (common.md) |
| `INVALID_BODY` | 400 | malformed or wrongly typed JSON body |
| `INVALID_QUERY` | 400 | query string that does not deserialize |
| `INVALID_PATH` | 400 | a path parameter that does not parse, `ApiPath` (common.md) |
| `UNAUTHORIZED` | 401 | the auth layer a project adds: no or invalid credentials |
| `FORBIDDEN` | 403 | the auth layer a project adds: signed in, not allowed |
| `ROUTE_NOT_FOUND` | 404 | the fallback in `lib.rs` |
| `METHOD_NOT_ALLOWED` | 405 | a known path called with another method, `lib.rs` |
| `REQUEST_TIMEOUT` | 408 | no answer within 30 s, `lib.rs` |
| `NOT_FOUND` | 404 | an unmapped `DbErr::RecordNotFound` |
| `DUPLICATE` | 409 | an unmapped unique violation |
| `INTERNAL_ERROR` | 500 | any other `DbErr`, `AppError::internal(..)`, a handler panic; logged with the source chain |
| `<DOMAIN>_<REASON>` | 4xx | services, e.g. `USER_NOT_FOUND`, `USER_EMAIL_TAKEN` |

Domain codes are `&'static str` constants written in the service, uppercase
`<DOMAIN>_<REASON>`. The frontend branches on `code`, never on `message`.

The scaffold never returns 401 or 403: auth is out of scope. `AppError::unauthorized` and
`AppError::forbidden` are there so the auth layer a project adds raises the same variants
and the two codes above instead of inventing its own. `AppError::internal` is for a failure
that is not a `DbErr` and not the caller's fault, such as an outbound call or IO:
`.map_err(AppError::internal)?` logs the source chain and answers the generic 500.

## src/telemetry.rs

```rust
use axum::Router;
use axum::body::Body;
use axum::http::{HeaderName, Request};
use tower::ServiceBuilder;
use tower_http::request_id::{MakeRequestUuid, PropagateRequestIdLayer, SetRequestIdLayer};
use tower_http::trace::{DefaultOnResponse, TraceLayer};
use tracing::{Level, Span};
use tracing_subscriber::EnvFilter;

use crate::stage::Stage;

const REQUEST_ID: HeaderName = HeaderName::from_static("x-request-id");

/// Human-readable logs in a terminal (local, test), one JSON object per line everywhere else,
/// including the docker stage: a container's stdout goes to a log collector, not a person.
/// `RUST_LOG` overrides the default filter.
pub fn init(stage: Stage) {
    let filter = EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info"));
    let builder = tracing_subscriber::fmt().with_env_filter(filter);
    if matches!(stage, Stage::Local | Stage::Test) {
        builder.init();
    } else {
        builder
            .json()
            .flatten_event(true)
            .with_span_list(false)
            .init();
    }
}

/// Request id in, request id out, and one span per request carrying it.
/// An incoming `x-request-id` is kept; otherwise a UUID is generated.
pub fn with_request_tracing(router: Router) -> Router {
    router.layer(
        ServiceBuilder::new()
            .layer(SetRequestIdLayer::new(REQUEST_ID, MakeRequestUuid))
            .layer(
                TraceLayer::new_for_http()
                    .make_span_with(request_span)
                    .on_response(DefaultOnResponse::new().level(Level::INFO)),
            )
            .layer(PropagateRequestIdLayer::new(REQUEST_ID)),
    )
}

fn request_span(request: &Request<Body>) -> Span {
    let request_id = request
        .headers()
        .get(&REQUEST_ID)
        .and_then(|value| value.to_str().ok())
        .unwrap_or("-");
    tracing::info_span!(
        "request",
        method = %request.method(),
        uri = %request.uri(),
        request_id,
    )
}
```

- **G10:** the plain `.json()` formatter writes the current span twice, as `span` and in
  `spans`. `.flatten_event(true).with_span_list(false)` gives one flat object per line with
  the request span once.
- Layer order matters: `SetRequestIdLayer` runs first, so the trace span already sees the
  id, and `PropagateRequestIdLayer` copies it onto the response.
- **G11:** sqlx statement logs arrive through `log` and carry no request span. Known limit,
  accepted.
- No `println!` / `eprintln!` in request code; use `tracing::info!` and friends. `main.rs`
  uses `eprint!` once, for config errors, because logging is not set up yet.

## src/health.rs

```rust
use axum::extract::State;
use axum::http::StatusCode;
use axum::routing::get;
use axum::{Json, Router};
use serde_json::{Value, json};

use crate::state::AppState;

/// `/ping` (process liveness, outside `/api`, the Docker HEALTHCHECK target) and
/// `/api/health` (readiness, pings the database). Neither appears in the OpenAPI docs.
pub fn routes() -> Router<AppState> {
    Router::new()
        .route("/ping", get(ping))
        .route("/api/health", get(health))
}

async fn ping() -> &'static str {
    "pong"
}

/// Same shape as @nestjs/terminus: `info` lists what is up, `error` what is down.
async fn health(State(state): State<AppState>) -> (StatusCode, Json<Value>) {
    match state.db.ping().await {
        Ok(()) => (
            StatusCode::OK,
            Json(json!({ "status": "ok", "info": { "database": { "status": "up" } } })),
        ),
        Err(err) => {
            tracing::warn!(error = %err, "health check: database is down");
            (
                StatusCode::SERVICE_UNAVAILABLE,
                Json(json!({ "status": "error", "error": { "database": { "status": "down" } } })),
            )
        }
    }
}
```

`/ping` never touches the database, so a database outage does not make Docker restart a
healthy process. `/api/health` is the readiness probe; it answers 503 when the ping fails.

## Gate

`error.rs`, `telemetry.rs`, `health.rs` exist and match the blocks above; `lib.rs`
(phase 6) already calls `health::routes()`, `telemetry::with_request_tracing` and
`AppError::not_found`, and `main.rs` calls `telemetry::init`. Compile check at the end of
phase 9. The runtime proof (`/ping` = `pong`, `/api/health` non-empty with
`"database":{"status":"up"}`, `x-request-id` on every response) is phase 13.
