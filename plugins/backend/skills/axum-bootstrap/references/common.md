# Phase 9: Common

Pagination types and the two validating extractors every domain uses. Under the api
root's `src/common/`. This phase ends with the first full compile.

## src/common/mod.rs

```rust
pub mod extract;
pub mod pagination;
```

## src/common/pagination.rs

```rust
use serde::{Deserialize, Serialize};
use utoipa::{IntoParams, ToSchema};
use validator::Validate;

/// `?limit=&offset=` for every list endpoint. Read it with `ValidatedQuery<PaginationQuery>`.
#[derive(Debug, Deserialize, Validate, IntoParams)]
#[serde(rename_all = "camelCase")]
#[into_params(parameter_in = Query)]
pub struct PaginationQuery {
    /// 페이지 크기 (1~100)
    #[serde(default = "default_limit")]
    #[validate(range(min = 1, max = 100, message = "limit은 1 이상 100 이하여야 합니다"))]
    #[param(minimum = 1, maximum = 100, default = 15)]
    pub limit: u64,
    /// 건너뛸 개수
    #[serde(default)]
    #[param(minimum = 0, default = 0)]
    pub offset: u64,
}

fn default_limit() -> u64 {
    15
}

#[derive(Debug, Serialize, ToSchema)]
#[serde(rename_all = "camelCase")]
pub struct PaginationMeta {
    /// 페이지 크기
    pub limit: u64,
    /// 오프셋
    pub offset: u64,
    /// 전체 개수
    pub total: u64,
}

// List response: `{ "pagination": {...}, "data": [...] }`.
#[derive(Debug, Serialize, ToSchema)]
#[serde(rename_all = "camelCase")]
pub struct Paginated<T> {
    /// 페이지 정보
    pub pagination: PaginationMeta,
    /// 목록
    pub data: Vec<T>,
}

impl<T> Paginated<T> {
    pub fn new(data: Vec<T>, query: &PaginationQuery, total: u64) -> Self {
        Paginated {
            pagination: PaginationMeta {
                limit: query.limit,
                offset: query.offset,
                total,
            },
            data,
        }
    }
}
```

`Paginated<T>` is generic, so a domain returns `Paginated<ClientUserRes>` without a new
struct (its component name is `Paginated_ClientUserRes`, G9). `GET /api/v1/user` on an
empty table answers `{"pagination":{"limit":15,"offset":0,"total":0},"data":[]}`
(measured). `?limit=1000` is a `VALIDATION_FAILED` 400.

## src/common/extract.rs

```rust
use axum::Json;
use axum::extract::{FromRequest, FromRequestParts, Query, Request};
use axum::http::request::Parts;
use serde::de::DeserializeOwned;
use validator::{Validate, ValidationErrors, ValidationErrorsKind};

use crate::error::AppError;

/// `Json<T>` + `T::validate()`. A malformed body and a rule violation both become an `AppError` 400.
pub struct ValidatedJson<T>(pub T);

impl<T, S> FromRequest<S> for ValidatedJson<T>
where
    T: DeserializeOwned + Validate,
    S: Send + Sync,
{
    type Rejection = AppError;

    async fn from_request(req: Request, state: &S) -> Result<Self, Self::Rejection> {
        let Json(value) = Json::<T>::from_request(req, state)
            .await
            .map_err(|rejection| AppError::bad_request("INVALID_BODY", rejection.body_text()))?;
        value.validate().map_err(validation_error)?;
        Ok(ValidatedJson(value))
    }
}

/// `Query<T>` + `T::validate()`, same error handling as [`ValidatedJson`].
pub struct ValidatedQuery<T>(pub T);

impl<T, S> FromRequestParts<S> for ValidatedQuery<T>
where
    T: DeserializeOwned + Validate,
    S: Send + Sync,
{
    type Rejection = AppError;

    async fn from_request_parts(parts: &mut Parts, state: &S) -> Result<Self, Self::Rejection> {
        let Query(value) = Query::<T>::from_request_parts(parts, state)
            .await
            .map_err(|rejection| AppError::bad_request("INVALID_QUERY", rejection.body_text()))?;
        value.validate().map_err(validation_error)?;
        Ok(ValidatedQuery(value))
    }
}

/// One `"field: message"` line per failed rule, sorted so the response is stable. A field inside
/// a `#[validate(nested)]` struct or list is named by its path: `address.city`, `items[1].name`.
fn validation_error(errors: ValidationErrors) -> AppError {
    let mut messages = Vec::new();
    collect_messages(&errors, "", &mut messages);
    messages.sort();
    AppError::Validation(messages)
}

fn collect_messages(errors: &ValidationErrors, prefix: &str, messages: &mut Vec<String>) {
    for (field, kind) in errors.errors() {
        let path = if prefix.is_empty() {
            field.to_string()
        } else {
            format!("{prefix}.{field}")
        };
        match kind {
            ValidationErrorsKind::Field(errors) => {
                for error in errors {
                    match &error.message {
                        Some(message) => messages.push(format!("{path}: {message}")),
                        None => messages.push(format!("{path}: {}", error.code)),
                    }
                }
            }
            ValidationErrorsKind::Struct(errors) => collect_messages(errors, &path, messages),
            ValidationErrorsKind::List(items) => {
                for (index, errors) in items {
                    collect_messages(errors, &format!("{path}[{index}]"), messages);
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Validate)]
    struct Item {
        #[validate(length(min = 1, message = "비어 있습니다"))]
        name: String,
    }

    #[derive(Validate)]
    struct Order {
        #[validate(email(message = "이메일 형식이 아닙니다"))]
        email: String,
        #[validate(nested)]
        items: Vec<Item>,
    }

    #[test]
    fn nested_errors_are_reported_with_their_path() {
        let order = Order {
            email: "x".to_string(),
            items: vec![
                Item {
                    name: "ok".to_string(),
                },
                Item {
                    name: String::new(),
                },
            ],
        };

        let AppError::Validation(messages) = validation_error(order.validate().unwrap_err()) else {
            panic!("expected a validation error");
        };

        assert_eq!(
            messages,
            [
                "email: 이메일 형식이 아닙니다",
                "items[1].name: 비어 있습니다"
            ]
        );
    }
}
```

Handlers take `ValidatedJson(body): ValidatedJson<CreateUserReq>` and
`ValidatedQuery(page): ValidatedQuery<PaginationQuery>` in place of axum's `Json` /
`Query`, so every 400 has the `ErrorBody` shape. Validation messages are Korean and live
on the DTO (`#[validate(email(message = "이메일 형식이 아닙니다"))]`).

- **G15:** validator's `email` rejects surrounding spaces; it does not trim. A service
  that normalizes input (the `user` service lowercases the email) does it after
  validation, on an already valid value.
- `validation_error` walks `ValidationErrors::errors()`, not `field_errors()`. The latter
  returns top-level fields only, so a rule broken inside a `#[validate(nested)]` struct or
  list answered `VALIDATION_FAILED` with an empty `message` array. The first project built
  on this convention hit it when its first DTO nested; the unit test above keeps it fixed.

## Gate (first compile)

All of `src/` now exists. From the api root:

```bash
cargo build
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test --lib            # the config and validation unit tests: 3 passed
```

All four exit 0 with no domain registered (verified on the empty skeleton). A
`fmt --check` diff means a block was retyped instead of copied: run `cargo fmt` and
compare with the reference. A clippy hit on a reference block is a stop; report it rather
than adding `#[allow]`.
