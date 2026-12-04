# axum-domain-module templates

## Placeholders

Placeholders: `{{domain}}` snake_case module, `{{Domain}}` PascalCase, `{{DOMAIN}}` UPPER_SNAKE,
`{{path}}` kebab-case URL segment, `{{label}}` Korean noun. `{{field}}: {{Type}}` stands for one line
per input field, in input order, with `{{fieldLabel}}` its Korean label and `{{fieldCamel}}` its
camelCase wire key. `{{uniq}}` / `{{UNIQ}}` / `{{uniqLabel}}` is the unique field. Substitute every
placeholder, including the ones inside `format!` strings.

The templates are the **not soft-deletable, one unique field, admin + client** case (the verified
`coupon` domain). After each file, the deltas for soft-deletable and for no unique field.

### `mod.rs`

```rust
pub mod admin;
pub mod client;
pub mod dto;
pub mod entity;
pub mod repository;
pub mod service;
```

Drop `admin` or `client` when that interface was not requested.

### `entity.rs`: the table model

SeaORM 2.0 format. `#[sea_orm::model]` above the derive is required: without it the build fails with
``cannot find type `Relation` in this scope`` (1.x-style entities do not compile). It generates
`Relation` and `ModelEx`, so do not write `enum Relation` by hand.

```rust
use sea_orm::entity::prelude::*;

/// Table `{{domain}}`. Not soft-deletable, so `{{uniq}}` has a plain unique constraint (in the migration).
#[sea_orm::model]
#[derive(Clone, Debug, PartialEq, Eq, DeriveEntityModel)]
#[sea_orm(table_name = "{{domain}}")]
pub struct Model {
    #[sea_orm(primary_key)]
    pub id: i64,
    pub {{field}}: {{Type}},
    pub created_at: DateTimeUtc,
    pub updated_at: DateTimeUtc,
}

impl ActiveModelBehavior for ActiveModel {}
```

Soft-deletable: add `pub deleted_at: Option<DateTimeUtc>,` after `updated_at`, and the doc comment
becomes ``/// Table `{{domain}}`. Soft-deletable: a row with `deleted_at` set is gone for every query in
/// `repository.rs`. The partial unique index on `{{uniq}}` lives in the migration.`` No unique field:
drop the sentence about the unique constraint or index.

`///` on the entity is developer documentation (English is fine): entities are not `ToSchema`.

### `repository.rs`: every query

```rust
use sea_orm::{
    ActiveModelTrait, ColumnTrait, DatabaseConnection, DbErr, EntityTrait, PaginatorTrait,
    QueryFilter, QueryOrder, QuerySelect, Set,
};

use super::entity::{ActiveModel, Column, Entity, Model};

/// Every query on `{{domain}}`.
pub struct {{Domain}}Repository {
    db: DatabaseConnection,
}

impl {{Domain}}Repository {
    pub fn new(db: DatabaseConnection) -> Self {
        {{Domain}}Repository { db }
    }

    pub async fn list(&self, limit: u64, offset: u64) -> Result<(Vec<Model>, u64), DbErr> {
        let total = Entity::find().count(&self.db).await?;
        let rows = Entity::find()
            .order_by_desc(Column::Id)
            .limit(limit)
            .offset(offset)
            .all(&self.db)
            .await?;
        Ok((rows, total))
    }

    pub async fn find_by_id(&self, id: i64) -> Result<Option<Model>, DbErr> {
        Entity::find().filter(Column::Id.eq(id)).one(&self.db).await
    }

    /// `created_at` / `updated_at` come from the column defaults.
    pub async fn insert(&self, {{field}}: {{Type}}) -> Result<Model, DbErr> {
        let row = ActiveModel {
            {{field}}: Set({{field}}),
            ..Default::default()
        };
        row.insert(&self.db).await
    }
}
```

Soft-deletable: every query starts from `Self::active()` instead of `Entity::find()`, and the
repository gains the base query and the soft delete. The doc comment becomes `/// Every query on
`{{domain}}`. Soft-deleted rows are filtered here, so callers never see them.`

```rust
use chrono::Utc;
use sea_orm::{
    ActiveModelTrait, ColumnTrait, DatabaseConnection, DbErr, EntityTrait, PaginatorTrait,
    QueryFilter, QueryOrder, QuerySelect, Select, Set,
};

    /// The base query for everything below: rows that are not soft-deleted.
    fn active() -> Select<Entity> {
        Entity::find().filter(Column::DeletedAt.is_null())
    }

    pub async fn soft_delete(&self, row: Model) -> Result<Model, DbErr> {
        let now = Utc::now();
        let mut row: ActiveModel = row.into();
        row.deleted_at = Set(Some(now));
        row.updated_at = Set(now);
        row.update(&self.db).await
    }
```

Rules for any query added later: there is no `before_save` hook, so **every update sets
`updated_at = Set(Utc::now())` itself**. Column methods (`Column::X.eq(..)`) come from `ColumnTrait`;
a bare `Expr::col(..).eq(..)` needs `use sea_orm::ExprTrait`. With more than six fields, `insert`
would trip `clippy::too_many_arguments`: take `new: ActiveModel` instead and let the service build it
with `Set(..)`.

### `service.rs`: use-cases and domain rules

```rust
use sea_orm::{DatabaseConnection, SqlErr};

use super::entity::Model;
use super::repository::{{Domain}}Repository;
use crate::common::pagination::PaginationQuery;
use crate::error::AppError;

/// {{Domain}} use-cases. Domain rules and their error codes live here; SQL lives in the repository.
pub struct {{Domain}}Service {
    repo: {{Domain}}Repository,
}

impl {{Domain}}Service {
    pub fn new(db: &DatabaseConnection) -> Self {
        {{Domain}}Service {
            repo: {{Domain}}Repository::new(db.clone()),
        }
    }

    pub async fn list(&self, page: &PaginationQuery) -> Result<(Vec<Model>, u64), AppError> {
        Ok(self.repo.list(page.limit, page.offset).await?)
    }

    pub async fn get(&self, id: i64) -> Result<Model, AppError> {
        self.repo
            .find_by_id(id)
            .await?
            .ok_or_else(|| AppError::not_found("{{DOMAIN}}_NOT_FOUND", "{{label}}을(를) 찾을 수 없습니다"))
    }

    /// `{{uniq}}` is unique (among rows that are not soft-deleted, when the table is soft-deletable).
    /// The insert itself is the check, so two concurrent creates cannot both pass.
    pub async fn create(&self, {{field}}: {{Type}}) -> Result<Model, AppError> {
        // Normalize before the insert, e.g. for an email: `let {{field}} = {{field}}.to_lowercase();`
        match self.repo.insert({{field}}).await {
            Ok(row) => Ok(row),
            Err(err) if matches!(err.sql_err(), Some(SqlErr::UniqueConstraintViolation(_))) => Err(
                AppError::conflict("{{DOMAIN}}_{{UNIQ}}_TAKEN", "이미 사용 중인 {{uniqLabel}}입니다"),
            ),
            Err(err) => Err(err.into()),
        }
    }
}
```

Pick 을 or 를 to fit `{{label}}`. Normalization (lowercasing an email, upper-casing a code) happens
here, before the insert and before a lookup. For an `email` field, only change case: the validator
already rejects surrounding spaces, so there is nothing to trim.

No unique field: `create` is `Ok(self.repo.insert(..).await?)`, its doc comment goes, and the import
is `use sea_orm::DatabaseConnection;` (an unused `SqlErr` fails clippy). Several unique fields: one
`{{DOMAIN}}_ALREADY_EXISTS` code for all of them, because `SqlErr` does not say which column clashed.

Soft-deletable with admin: add

```rust
    pub async fn delete(&self, id: i64) -> Result<(), AppError> {
        let row = self.get(id).await?;
        self.repo.soft_delete(row).await?;
        Ok(())
    }
```

### `dto.rs`: request and response types

`///` on a `ToSchema` type or field is published as its OpenAPI description, so it is **Korean,
written for the API reader**. Notes for developers go in `//` comments.

```rust
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use utoipa::ToSchema;
use validator::Validate;

use super::entity::Model;

// Wire keys are camelCase on every DTO; snake_case exists only in the database.
// `///` on a ToSchema type or field is published as its OpenAPI description: write it in Korean
// for the API reader, and keep notes for developers in `//` comments like this one.

#[derive(Debug, Deserialize, Validate, ToSchema)]
#[serde(rename_all = "camelCase")]
pub struct Create{{Domain}}Req {
    /// {{fieldLabel}}
    #[validate(length(min = 1, message = "{{fieldLabel}}을(를) 입력해야 합니다"))]
    pub {{field}}: {{Type}},
}

// What the client app sees: no timestamps, no soft-delete state.
#[derive(Debug, Serialize, ToSchema)]
#[serde(rename_all = "camelCase")]
pub struct Client{{Domain}}Res {
    /// {{label}} ID
    pub id: i64,
    /// {{fieldLabel}}
    pub {{field}}: {{Type}},
}

impl From<Model> for Client{{Domain}}Res {
    fn from(row: Model) -> Self {
        Client{{Domain}}Res {
            id: row.id,
            {{field}}: row.{{field}},
        }
    }
}

// What the admin console sees. `deletedAt` is left out: soft-deleted rows are never listed.
#[derive(Debug, Serialize, ToSchema)]
#[serde(rename_all = "camelCase")]
pub struct Admin{{Domain}}Res {
    /// {{label}} ID
    pub id: i64,
    /// {{fieldLabel}}
    pub {{field}}: {{Type}},
    /// 등록일
    pub created_at: DateTime<Utc>,
    /// 수정일
    pub updated_at: DateTime<Utc>,
}

impl From<Model> for Admin{{Domain}}Res {
    fn from(row: Model) -> Self {
        Admin{{Domain}}Res {
            id: row.id,
            {{field}}: row.{{field}},
            created_at: row.created_at,
            updated_at: row.updated_at,
        }
    }
}
```

The validation attribute per field follows the Field types table; a field with no rule gets no
`#[validate]`. Add `#[schema(example = ...)]` when the format is not self-evident. Only write the
response struct of a requested interface; without admin, the `chrono` import goes unless a field
is a `DateTimeUtc`.

### `admin.rs`: admin handlers and their routes

```rust
use axum::Json;
use axum::extract::{Path, State};
use axum::http::StatusCode;
use utoipa_axum::router::OpenApiRouter;
use utoipa_axum::routes;

use super::dto::{Admin{{Domain}}Res, Create{{Domain}}Req};
use super::service::{{Domain}}Service;
use crate::common::extract::{ValidatedJson, ValidatedQuery};
use crate::common::pagination::{Paginated, PaginationQuery};
use crate::error::{AppError, ErrorBody};
use crate::state::AppState;

/// Admin routes, mounted under `/api/v1` by `router_groups.rs`.
pub fn routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new()
        .routes(routes!(list, create))
        .routes(routes!(delete))
}

#[utoipa::path(
    get,
    path = "/admin/{{path}}",
    tag = "{{label}}",
    summary = "{{label}} 목록 조회",
    params(PaginationQuery),
    responses(
        (status = 200, body = Paginated<Admin{{Domain}}Res>),
        (status = 400, body = ErrorBody, description = "VALIDATION_FAILED, INVALID_QUERY"),
    ),
)]
async fn list(
    State(state): State<AppState>,
    ValidatedQuery(page): ValidatedQuery<PaginationQuery>,
) -> Result<Json<Paginated<Admin{{Domain}}Res>>, AppError> {
    let (rows, total) = {{Domain}}Service::new(&state.db).list(&page).await?;
    let data = rows.into_iter().map(Admin{{Domain}}Res::from).collect();
    Ok(Json(Paginated::new(data, &page, total)))
}

#[utoipa::path(
    post,
    path = "/admin/{{path}}",
    tag = "{{label}}",
    summary = "{{label}} 등록",
    request_body = Create{{Domain}}Req,
    responses(
        (status = 201, body = Admin{{Domain}}Res),
        (status = 400, body = ErrorBody, description = "VALIDATION_FAILED, INVALID_BODY"),
        (status = 409, body = ErrorBody, description = "{{DOMAIN}}_{{UNIQ}}_TAKEN"),
    ),
)]
async fn create(
    State(state): State<AppState>,
    ValidatedJson(req): ValidatedJson<Create{{Domain}}Req>,
) -> Result<(StatusCode, Json<Admin{{Domain}}Res>), AppError> {
    let row = {{Domain}}Service::new(&state.db).create(req.{{field}}).await?;
    Ok((StatusCode::CREATED, Json(row.into())))
}

#[utoipa::path(
    delete,
    path = "/admin/{{path}}/{id}",
    tag = "{{label}}",
    summary = "{{label}} 삭제",
    params(("id" = i64, Path, description = "{{label}} ID")),
    responses(
        (status = 204),
        (status = 404, body = ErrorBody, description = "{{DOMAIN}}_NOT_FOUND"),
    ),
)]
async fn delete(
    State(state): State<AppState>,
    Path(id): Path<i64>,
) -> Result<StatusCode, AppError> {
    {{Domain}}Service::new(&state.db).delete(id).await?;
    Ok(StatusCode::NO_CONTENT)
}
```

Not soft-deletable: drop the `delete` handler, its `.routes(routes!(delete))`, and `Path` from the
import. No unique field: drop the 409 line.

### `client.rs`: client handlers and their routes

```rust
use axum::Json;
use axum::extract::{Path, State};
use utoipa_axum::router::OpenApiRouter;
use utoipa_axum::routes;

use super::dto::Client{{Domain}}Res;
use super::service::{{Domain}}Service;
use crate::common::extract::ValidatedQuery;
use crate::common::pagination::{Paginated, PaginationQuery};
use crate::error::{AppError, ErrorBody};
use crate::state::AppState;

/// Client routes, mounted under `/api/v1` by `router_groups.rs`.
pub fn routes() -> OpenApiRouter<AppState> {
    OpenApiRouter::new()
        .routes(routes!(list))
        .routes(routes!(get_one))
}

#[utoipa::path(
    get,
    path = "/{{path}}",
    tag = "{{label}}",
    summary = "{{label}} 목록 조회",
    params(PaginationQuery),
    responses(
        (status = 200, body = Paginated<Client{{Domain}}Res>),
        (status = 400, body = ErrorBody, description = "VALIDATION_FAILED, INVALID_QUERY"),
    ),
)]
async fn list(
    State(state): State<AppState>,
    ValidatedQuery(page): ValidatedQuery<PaginationQuery>,
) -> Result<Json<Paginated<Client{{Domain}}Res>>, AppError> {
    let (rows, total) = {{Domain}}Service::new(&state.db).list(&page).await?;
    let data = rows.into_iter().map(Client{{Domain}}Res::from).collect();
    Ok(Json(Paginated::new(data, &page, total)))
}

#[utoipa::path(
    get,
    path = "/{{path}}/{id}",
    tag = "{{label}}",
    summary = "{{label}} 단건 조회",
    params(("id" = i64, Path, description = "{{label}} ID")),
    responses(
        (status = 200, body = Client{{Domain}}Res),
        (status = 404, body = ErrorBody, description = "{{DOMAIN}}_NOT_FOUND"),
    ),
)]
async fn get_one(
    State(state): State<AppState>,
    Path(id): Path<i64>,
) -> Result<Json<Client{{Domain}}Res>, AppError> {
    let row = {{Domain}}Service::new(&state.db).get(id).await?;
    Ok(Json(row.into()))
}
```

Client only: copy the `create` handler from `admin.rs` with `path = "/{{path}}"` and
`Client{{Domain}}Res`, add `StatusCode` and `ValidatedJson` to the imports, and register it as
`.routes(routes!(list, create))`.

### `tests/{{domain}}.rs`: one service test, one HTTP test

```rust
//! {{Domain}}: one service test against Postgres, one HTTP test through `build_app`.

mod common;

use api::domains::{{domain}}::service::{{Domain}}Service;
use api::error::AppError;
use axum::http::StatusCode;
use common::{get, post_json, send, test_app, test_db};
use serde_json::json;

#[tokio::test]
async fn {{domain}}_service_rejects_a_taken_{{uniq}}() {
    let db = test_db("{{domain}}_service_rejects_a_taken_{{uniq}}").await;
    let service = {{Domain}}Service::new(&db);

    let row = service.create({{value}}).await.unwrap();
    assert_eq!(service.get(row.id).await.unwrap(), row);

    let err = service.create({{value}}).await.unwrap_err();
    assert!(matches!(
        err,
        AppError::Conflict {
            code: "{{DOMAIN}}_{{UNIQ}}_TAKEN",
            ..
        }
    ));
}

#[tokio::test]
async fn {{domain}}_admin_creates_one_the_client_can_read() {
    let app = test_app(test_db("{{domain}}_admin_creates_one_the_client_can_read").await);

    let (status, body) = send(
        &app,
        post_json("/api/v1/admin/{{path}}", json!({ "{{fieldCamel}}": {{value}} })),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    let id = body["id"].clone();

    let (status, body) = send(&app, post_json("/api/v1/admin/{{path}}", json!({ "{{fieldCamel}}": "" }))).await;
    assert_eq!(status, StatusCode::BAD_REQUEST);
    assert_eq!(body["code"], "VALIDATION_FAILED");

    let (status, body) = send(&app, get(&format!("/api/v1/{{path}}/{id}"))).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(body, json!({ "id": id, "{{fieldCamel}}": {{value}} }));
}
```

- `{{value}}` is a sample value per field: a Rust expression in the service test
  (`"rust".to_string()`), a JSON literal in the HTTP test (`"rust"`). The 400 request sends an
  empty string to a `length(min = 1)` field.
- `api` is the package name in the bootstrap's Cargo.toml; use the real one if it differs.
- Variants. Soft-deletable: the service test also calls `service.delete(row.id)`, then asserts
  `get` returns `AppError::NotFound { code: "{{DOMAIN}}_NOT_FOUND", .. }` (and, with a unique field,
  that the same value can be created again). No unique field: assert create + get only and name the
  test `{{domain}}_service_creates_and_gets_one`. No validated field: drop the 400 request. Client
  only: the HTTP test posts to `/api/v1/{{path}}`. Admin only: it reads back through
  `GET /api/v1/admin/{{path}}` (`body["data"][0]`).
