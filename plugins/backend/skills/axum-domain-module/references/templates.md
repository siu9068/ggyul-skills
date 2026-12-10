# axum-domain-module templates

## Placeholders

Placeholders: `{{domain}}` snake_case module, `{{Domain}}` PascalCase, `{{DOMAIN}}` UPPER_SNAKE,
`{{path}}` kebab-case URL segment, `{{label}}` Korean noun. `{{field}}: {{Type}}` stands for one line
per input field, in input order, with `{{fieldLabel}}` its Korean label and `{{fieldCamel}}` its
camelCase wire key. `{{uniq}}` / `{{UNIQ}}` / `{{uniqLabel}}` is the unique field. Substitute every
placeholder, including the ones inside `format!` strings.

The templates are the **one unique field, admin + client** case. `repository.rs` and `entity.rs`
are shown not soft-deletable with the soft-delete delta after them; `admin.rs` is shown with the
`delete` handler a soft-deletable domain has, and says what to drop otherwise. After each file,
the deltas for soft-deletable, no unique field and one interface only.

### `mod.rs`

```rust
pub mod admin;
pub mod admin_dto;
pub mod admin_service;
pub mod client;
pub mod client_dto;
pub mod client_service;
pub mod entity;
pub mod repository;
```

Drop the three `admin*` or the three `client*` lines when that interface was not requested. Add
`pub mod service;` when the shared `service.rs` is written and `pub mod types;` when a field is an
enum.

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

### `types.rs`: the domain's enums

Written only when a field has `"type": "enum"`. One enum per such field: `{{Enum}}` is
`<Domain><Field>` in PascalCase (`CouponStatus`), `{{enumLabel}}` its Korean label, and
`{{Variant}}` stands for one PascalCase line per value (`sold_out` becomes `SoldOut`).

```rust
use sea_orm::entity::prelude::*;
use serde::{Deserialize, Serialize};
use utoipa::ToSchema;

// Stored as text and sent on the wire with the same snake_case spelling.
/// {{enumLabel}}
#[derive(
    Clone, Copy, Debug, PartialEq, Eq, EnumIter, DeriveActiveEnum, Serialize, Deserialize, ToSchema,
)]
#[sea_orm(
    rs_type = "String",
    db_type = "String(StringLen::None)",
    rename_all = "snake_case"
)]
#[serde(rename_all = "snake_case")]
pub enum {{Enum}} {
    {{Variant}},
}
```

The two `rename_all` lines keep one spelling everywhere: `CouponStatus::SoldOut` is `sold_out` in the
column and in JSON. `///` here is the OpenAPI description, so it is Korean.

Every other file treats the enum like any field type: `use super::types::{{Enum}};` in `entity.rs`,
`repository.rs` and the DTO files, `pub status: {{Enum}}` in the entity and the DTOs, no
`#[validate]`. In `tests/{{domain}}.rs` the value is `{{Enum}}::{{Variant}}` in the service test
(import `api::domains::{{domain}}::types::{{Enum}}`) and the snake_case string in JSON.

Measured on the golden `coupon` domain with `status: ["active", "sold_out"]` (2026-12-05, sea-orm
2.0.4, utoipa 6.0.0): the column is `character varying` holding `sold_out`; the document has
`CouponStatus` as `{"type":"string","enum":["active","sold_out"]}` and the DTO field as a `$ref` to
it; `"status": "nope"` answers 400 `INVALID_BODY` with ``unknown variant `nope`, expected `active` or
`sold_out` ``. fmt, clippy and the tests passed.

### `repository.rs`: every query

```rust
use sea_orm::{
    ActiveModelTrait, ColumnTrait, ConnectionTrait, DbErr, EntityTrait, PaginatorTrait,
    QueryFilter, QueryOrder, QuerySelect, Set,
};

use super::entity::{ActiveModel, Column, Entity, Model};

/// Every query on `{{domain}}`.
/// Each function takes `db`: the pool, or a transaction the service opened.
pub struct {{Domain}}Repository;

impl {{Domain}}Repository {
    pub async fn list(
        db: &impl ConnectionTrait,
        limit: u64,
        offset: u64,
    ) -> Result<(Vec<Model>, u64), DbErr> {
        let total = Entity::find().count(db).await?;
        let rows = Entity::find()
            .order_by_desc(Column::Id)
            .limit(limit)
            .offset(offset)
            .all(db)
            .await?;
        Ok((rows, total))
    }

    pub async fn find_by_id(db: &impl ConnectionTrait, id: i64) -> Result<Option<Model>, DbErr> {
        Entity::find().filter(Column::Id.eq(id)).one(db).await
    }

    /// `created_at` / `updated_at` come from the column defaults.
    pub async fn insert(db: &impl ConnectionTrait, {{field}}: {{Type}}) -> Result<Model, DbErr> {
        let row = ActiveModel {
            {{field}}: Set({{field}}),
            ..Default::default()
        };
        row.insert(db).await
    }
}
```

Soft-deletable: every query starts from `Self::active()` instead of `Entity::find()`, and the
repository gains the base query and the soft delete. The first doc comment line becomes `/// Every
query on `{{domain}}`. Soft-deleted rows are filtered here, so callers never see them.`

```rust
use chrono::Utc;
use sea_orm::{
    ActiveModelTrait, ColumnTrait, ConnectionTrait, DbErr, EntityTrait, PaginatorTrait,
    QueryFilter, QueryOrder, QuerySelect, Select, Set,
};

    /// The base query for everything below: rows that are not soft-deleted.
    fn active() -> Select<Entity> {
        Entity::find().filter(Column::DeletedAt.is_null())
    }

    pub async fn soft_delete(db: &impl ConnectionTrait, row: Model) -> Result<Model, DbErr> {
        let now = Utc::now();
        let mut row: ActiveModel = row.into();
        row.deleted_at = Set(Some(now));
        row.updated_at = Set(now);
        row.update(db).await
    }
```

Rules for any query added later: every function takes `db: &impl ConnectionTrait` first and holds
no connection of its own, so it runs on the pool or inside a transaction alike. There is no
`before_save` hook, so **every update sets
`updated_at = Set(Utc::now())` itself**. Column methods (`Column::X.eq(..)`) come from `ColumnTrait`;
a bare `Expr::col(..).eq(..)` needs `use sea_orm::ExprTrait`. With more than six fields, `insert`
would trip `clippy::too_many_arguments`: take `new: ActiveModel` instead and let the service build it
with `Set(..)`.

### `client_service.rs`, `admin_service.rs`: one service per interface

Admin and client each get their own service, because what they may do and what they see diverge.
A service returns its interface's response DTOs. Never branch on the caller inside a service: a rule
only one interface has lives in that interface's service.

`client_service.rs`

```rust
use sea_orm::DatabaseConnection;

use super::client_dto::Client{{Domain}}Res;
use super::repository::{{Domain}}Repository;
use crate::common::pagination::{Paginated, PaginationQuery};
use crate::error::AppError;

/// What the client app does with {{domain}}. Rules and error codes live here; SQL lives in the repository.
pub struct Client{{Domain}}Service {
    db: DatabaseConnection,
}

impl Client{{Domain}}Service {
    pub fn new(db: &DatabaseConnection) -> Self {
        Client{{Domain}}Service { db: db.clone() }
    }

    pub async fn list(
        &self,
        page: &PaginationQuery,
    ) -> Result<Paginated<Client{{Domain}}Res>, AppError> {
        let (rows, total) = {{Domain}}Repository::list(&self.db, page.limit, page.offset).await?;
        let data = rows.into_iter().map(Client{{Domain}}Res::from).collect();
        Ok(Paginated::new(data, page, total))
    }

    pub async fn get(&self, id: i64) -> Result<Client{{Domain}}Res, AppError> {
        let row = {{Domain}}Repository::find_by_id(&self.db, id)
            .await?
            .ok_or_else(|| AppError::not_found("{{DOMAIN}}_NOT_FOUND", "{{label}}을(를) 찾을 수 없습니다"))?;
        Ok(row.into())
    }
}
```

`admin_service.rs`

```rust
use sea_orm::{DatabaseConnection, SqlErr};

use super::admin_dto::{Admin{{Domain}}Res, Create{{Domain}}Req};
use super::repository::{{Domain}}Repository;
use crate::common::pagination::{Paginated, PaginationQuery};
use crate::error::AppError;

/// What the admin console does with {{domain}}. Rules and error codes live here; SQL lives in the repository.
pub struct Admin{{Domain}}Service {
    db: DatabaseConnection,
}

impl Admin{{Domain}}Service {
    pub fn new(db: &DatabaseConnection) -> Self {
        Admin{{Domain}}Service { db: db.clone() }
    }

    pub async fn list(
        &self,
        page: &PaginationQuery,
    ) -> Result<Paginated<Admin{{Domain}}Res>, AppError> {
        let (rows, total) = {{Domain}}Repository::list(&self.db, page.limit, page.offset).await?;
        let data = rows.into_iter().map(Admin{{Domain}}Res::from).collect();
        Ok(Paginated::new(data, page, total))
    }

    /// `{{uniq}}` is unique (among rows that are not soft-deleted, when the table is soft-deletable).
    /// The insert itself is the check, so two concurrent creates cannot both pass.
    pub async fn create(&self, req: Create{{Domain}}Req) -> Result<Admin{{Domain}}Res, AppError> {
        // Normalize before the insert, e.g. for an email: `let {{field}} = req.{{field}}.to_lowercase();`
        match {{Domain}}Repository::insert(&self.db, req.{{field}}).await {
            Ok(row) => Ok(row.into()),
            Err(err) if matches!(err.sql_err(), Some(SqlErr::UniqueConstraintViolation(_))) => Err(
                AppError::conflict("{{DOMAIN}}_{{UNIQ}}_TAKEN", "이미 사용 중인 {{uniqLabel}}입니다"),
            ),
            Err(err) => Err(err.into()),
        }
    }
}
```

Pick 을 or 를 to fit `{{label}}`, and in the DTO messages to fit `{{fieldLabel}}`. Normalization (lowercasing an email, upper-casing a code) happens
in the service, before the insert and before a lookup. For an `email` field, only change case: the
validator already rejects surrounding spaces, so there is nothing to trim.

The two `list` functions look alike and stay separate: a one-line repository call followed by the
interface's own mapping is not shared logic.

No unique field: `create` is `Ok({{Domain}}Repository::insert(&self.db, ..).await?.into())`, its `///`
doc comment goes (keep the `//` normalize line only when something is normalized), and the import is `use sea_orm::DatabaseConnection;` (an unused `SqlErr` fails clippy).
Several unique fields: one `{{DOMAIN}}_ALREADY_EXISTS` code for all of them, because `SqlErr` does
not say which column clashed. Client only: `create` and its imports move to `client_service.rs`,
returning `Client{{Domain}}Res`.

### `service.rs`: logic both interfaces share (optional)

Written only when the admin and the client service need the same non-trivial logic: a rule, a state
transition, a lookup that raises a domain error. In the default slice that happens once: a
soft-deletable domain with both interfaces, where the client's `get` and the admin's `delete` both
need "find the row or `{{DOMAIN}}_NOT_FOUND`".

```rust
use sea_orm::ConnectionTrait;

use super::entity::Model;
use super::repository::{{Domain}}Repository;
use crate::error::AppError;

// Logic the admin and the client service both need. A one-line repository call is not shared logic
// and stays in each service. `db` is the pool or a transaction.

pub async fn find_or_not_found(db: &impl ConnectionTrait, id: i64) -> Result<Model, AppError> {
    {{Domain}}Repository::find_by_id(db, id)
        .await?
        .ok_or_else(|| AppError::not_found("{{DOMAIN}}_NOT_FOUND", "{{label}}을(를) 찾을 수 없습니다"))
}
```

With it, `client_service.rs` imports `use super::service;` and `get` becomes

```rust
    pub async fn get(&self, id: i64) -> Result<Client{{Domain}}Res, AppError> {
        let row = service::find_or_not_found(&self.db, id).await?;
        Ok(row.into())
    }
```

and `admin_service.rs` imports `use super::service;` and gains

```rust
    pub async fn delete(&self, id: i64) -> Result<(), AppError> {
        let row = service::find_or_not_found(&self.db, id).await?;
        {{Domain}}Repository::soft_delete(&self.db, row).await?;
        Ok(())
    }
```

Soft-deletable with admin only: there is no client `get`, so nothing is shared. Write the lookup
inline in `delete` (the `find_by_id(..).ok_or_else(..)` lines of the client `get` above) and no
`service.rs`.

### Transactions

A use-case that writes more than once runs in one transaction. The service opens it and passes it
to every repository call in place of `&self.db`; nothing else changes:

```rust
use sea_orm::TransactionTrait;

    /// Both rows are written or neither. An early `?` drops `txn` without a commit, which rolls back.
    pub async fn create_pair(&self, first: {{Type}}, second: {{Type}}) -> Result<(), AppError> {
        let txn = self.db.begin().await?;
        {{Domain}}Repository::insert(&txn, first).await?;
        {{Domain}}Repository::insert(&txn, second).await?;
        txn.commit().await?;
        Ok(())
    }
```

Measured on the golden `user` domain (2026-12-05): when the second insert hit the unique index, the
first row was gone afterwards; when both passed, both were there. This is an example of the shape,
not part of the default slice: write a transaction only for a use-case that needs one. A row of
another domain is written through that domain's repository with the same `&txn`
(`crate::domains::<other>::repository::<Other>Repository`), never through its service. A shared
function in `service.rs` takes `db`, so it joins the transaction the same way.

### `client_dto.rs`, `admin_dto.rs`: request and response types per interface

`///` on a `ToSchema` type or field is published as its OpenAPI description, so it is **Korean,
written for the API reader**. Notes for developers go in `//` comments.

`client_dto.rs`

```rust
use serde::Serialize;
use utoipa::ToSchema;

use super::entity::Model;

// Wire keys are camelCase on every DTO; snake_case exists only in the database.
// `///` on a ToSchema type or field is published as its OpenAPI description: write it in Korean
// for the API reader, and keep notes for developers in `//` comments like this one.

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
```

`admin_dto.rs`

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
`#[validate]`. Add `#[schema(example = ...)]` when the format is not self-evident. The request type
sits in the file of the interface that owns the create endpoint: client only, `Create{{Domain}}Req`
and its `Deserialize` / `Validate` imports move to `client_dto.rs`. A type both interfaces send or
receive unchanged is still declared once per file, so each interface can change its own.

### `admin.rs`: admin handlers and their routes

A handler reads the input, calls its interface's service and wraps the result. Nothing else.

```rust
use axum::Json;
use axum::extract::State;
use axum::http::StatusCode;
use utoipa_axum::router::OpenApiRouter;
use utoipa_axum::routes;

use super::admin_dto::{Admin{{Domain}}Res, Create{{Domain}}Req};
use super::admin_service::Admin{{Domain}}Service;
use crate::common::extract::{ApiPath, ValidatedJson, ValidatedQuery};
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
    operation_id = "admin_list_{{domain}}",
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
    let page = Admin{{Domain}}Service::new(&state.db).list(&page).await?;
    Ok(Json(page))
}

#[utoipa::path(
    post,
    operation_id = "admin_create_{{domain}}",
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
    let created = Admin{{Domain}}Service::new(&state.db).create(req).await?;
    Ok((StatusCode::CREATED, Json(created)))
}

#[utoipa::path(
    delete,
    operation_id = "admin_delete_{{domain}}",
    path = "/admin/{{path}}/{id}",
    tag = "{{label}}",
    summary = "{{label}} 삭제",
    params(("id" = i64, Path, description = "{{label}} ID")),
    responses(
        (status = 204),
        (status = 400, body = ErrorBody, description = "INVALID_PATH"),
        (status = 404, body = ErrorBody, description = "{{DOMAIN}}_NOT_FOUND"),
    ),
)]
async fn delete(
    State(state): State<AppState>,
    ApiPath(id): ApiPath<i64>,
) -> Result<StatusCode, AppError> {
    Admin{{Domain}}Service::new(&state.db).delete(id).await?;
    Ok(StatusCode::NO_CONTENT)
}
```

Not soft-deletable: drop the `delete` handler, its `.routes(routes!(delete))`, and `ApiPath` from the
import. No unique field: drop the 409 line.

### `client.rs`: client handlers and their routes

```rust
use axum::Json;
use axum::extract::State;
use utoipa_axum::router::OpenApiRouter;
use utoipa_axum::routes;

use super::client_dto::Client{{Domain}}Res;
use super::client_service::Client{{Domain}}Service;
use crate::common::extract::{ApiPath, ValidatedQuery};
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
    operation_id = "client_list_{{domain}}",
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
    let page = Client{{Domain}}Service::new(&state.db).list(&page).await?;
    Ok(Json(page))
}

#[utoipa::path(
    get,
    operation_id = "client_get_{{domain}}",
    path = "/{{path}}/{id}",
    tag = "{{label}}",
    summary = "{{label}} 단건 조회",
    params(("id" = i64, Path, description = "{{label}} ID")),
    responses(
        (status = 200, body = Client{{Domain}}Res),
        (status = 400, body = ErrorBody, description = "INVALID_PATH"),
        (status = 404, body = ErrorBody, description = "{{DOMAIN}}_NOT_FOUND"),
    ),
)]
async fn get_one(
    State(state): State<AppState>,
    ApiPath(id): ApiPath<i64>,
) -> Result<Json<Client{{Domain}}Res>, AppError> {
    let found = Client{{Domain}}Service::new(&state.db).get(id).await?;
    Ok(Json(found))
}
```

Client only: copy the `create` handler from `admin.rs` with `path = "/{{path}}"`,
`operation_id = "client_create_{{domain}}"`,
`Client{{Domain}}Res` and `Client{{Domain}}Service`, import
`use super::client_dto::{Client{{Domain}}Res, Create{{Domain}}Req};`, add `StatusCode` and
`ValidatedJson` to the imports, and register it as `.routes(routes!(list, create))`.

### `tests/{{domain}}.rs`: one service test, one HTTP test

```rust
//! {{Domain}}: one service test against Postgres, one HTTP test through `build_app`.

mod common;

use api::domains::{{domain}}::admin_dto::Create{{Domain}}Req;
use api::domains::{{domain}}::admin_service::Admin{{Domain}}Service;
use api::domains::{{domain}}::client_service::Client{{Domain}}Service;
use api::error::AppError;
use axum::http::StatusCode;
use common::{get, post_json, send, test_app, test_db};
use serde_json::json;

#[tokio::test]
async fn {{domain}}_service_rejects_a_taken_{{uniq}}() {
    let db = test_db("{{domain}}_service_rejects_a_taken_{{uniq}}").await;
    let admin = Admin{{Domain}}Service::new(&db);
    let req = || Create{{Domain}}Req {
        {{field}}: {{value}},
    };

    let created = admin.create(req()).await.unwrap();
    let found = Client{{Domain}}Service::new(&db)
        .get(created.id)
        .await
        .unwrap();
    assert_eq!(found.{{field}}, created.{{field}});

    let err = admin.create(req()).await.unwrap_err();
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
- Variants. Soft-deletable: the service test also calls `admin.delete(created.id)`, then asserts
  the client `get` returns `AppError::NotFound { code: "{{DOMAIN}}_NOT_FOUND", .. }` (and, with a
  unique field, that the same value can be created again). No unique field: assert create + get
  only and name the test `{{domain}}_service_creates_and_gets_one`. No validated field: drop the 400
  request.
- Client only: both tests use `Client{{Domain}}Service` and `client_dto` (one import line each, the
  variable is `client`), and the HTTP test posts to `/api/v1/{{path}}`.
- Admin only: there is no `get`. The service test reads back through
  `admin.list(&PaginationQuery { limit: 15, offset: 0 })` (import
  `api::common::pagination::PaginationQuery`), and after a soft delete asserts that list is empty
  instead of the `NotFound`; drop the `AppError` import when nothing matches on it. The HTTP test
  reads `GET /api/v1/admin/{{path}}` and asserts `body["data"][0]["id"]` and each input field one by
  one: the admin row also carries `createdAt` and `updatedAt`, so there is no exact-JSON assertion.
- One interface only: name the HTTP test `{{domain}}_http_creates_one_and_reads_it_back`.
