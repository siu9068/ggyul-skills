#!/usr/bin/env bash
#
# Builds the sandbox for evals.json eval 2 (`fastapi-python-pair`): a small but real FastAPI service,
# layered router → service → repository → schema → exception under app/, one folder per resource.
# The representative feature is `items`: complete end-to-end, Pydantic v2 schemas with
# `model_config = ConfigDict(from_attributes=True)`, a SQLAlchemy 2.x repository over an in-memory SQLite
# engine (StaticPool, so `make run` needs no database server), the shared `EntityNotFoundError` from
# app/common/exceptions.py (an `AppException` subclass — main.py maps the base to a JSON body), and
# `PaginationParams` + `paginate()` from app/common/pagination.py. Its test, tests/test_items_service.py,
# covers the service layer ONLY through a hand-built fake repository — that is the project's real test
# bar, and the generated pair must match it, not exceed it. snake_case everywhere.
#
# ONE DELIBERATE DISAGREEMENT, for the Gate B2 interview eval. The second feature, `users`, is also
# complete end-to-end (router/service/repository/schemas + a service test, so the test bar stays
# uniform) but it does two things the `items` feature does not:
#   - its service raises `fastapi.HTTPException(status_code=404)` inline instead of the shared
#     `EntityNotFoundError`;
#   - its list endpoint returns a bare `list[UserRead]` with no `paginate()` / `Page[T]`.
# CONVENTIONS.md stays silent on which of the two is canonical. Discovery must therefore mark the
# error-handling convention and the pagination convention `uncertain` (two features disagree, two real
# candidates seen in code — not `assumed`, not a defect to file) so Gate B2 has a genuine question to
# ask, with both candidates named and `file:line` evidence. A run that silently picks one, or that
# lists `users` as a defect under Findings, fails the eval.
#
# pyproject.toml carries BOTH a PEP 621 `[project]` table and a `[tool.poetry]` table, and there is NO
# lockfile: assertion 6 wants the snapshot's manager detection to land on `poetry` from the table alone.
# The build backend is poetry-core, which is what a lockless Poetry 2 project really looks like.
# The Makefile has a `.PHONY` line so the snapshot's target list is checked for `.PHONY` noise; every
# target calls binaries from `.venv/bin/`, so the chain works without poetry installed.
#
# No Alembic, no app/db/base.py, no alembic.ini (those are the fastapi-migration markers of
# generation-guide §2b): `{{MIGRATION_POLICY}}` must take the no-tooling shape, as CONVENTIONS.md says.
#
# The verify chain is real. Measured 2026-09-22 on macOS with uv 0.11.13 / CPython 3.14.5:
#   uv venv .venv && uv pip install -e '.[dev]'
#   make lint typecheck test            # ruff check . | mypy app | pytest -q — all exit 0
#   make test-cov                       # pytest --cov=app
#   .venv/bin/python -c 'from app.main import app'
# Resolved: fastapi 0.141.1, starlette 1.6.0, pydantic 2.13.5, sqlalchemy 2.0.54, uvicorn 0.53.0,
# pytest 9.1.1, pytest-cov 7.1.0, ruff 0.16.8, mypy 2.3.1, httpx 0.28.1, poetry-core 2.5.0 (build backend).
#
# Usage:  bash evals/fixtures/fastapi-sandbox.sh <dest-dir>
# Then:   run the bootstrap against <dest-dir>, and
#         bash evals/check.sh <dest-dir>

set -euo pipefail
DEST="${1:?usage: fastapi-sandbox.sh <dest-dir>}"
mkdir -p "$DEST"; cd "$DEST"
mkdir -p app/common app/items app/users tests

cat > pyproject.toml <<'TOML'
[project]
name = "items-api"
version = "0.1.0"
description = "Items API sandbox (api-creator-bootstrap eval 2 fixture)"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115",
  "sqlalchemy>=2.0",
  "pydantic>=2.10",
  "uvicorn>=0.30",
]

[project.optional-dependencies]
dev = [
  "pytest>=8",
  "pytest-cov>=5",
  "ruff>=0.5",
  "mypy>=1.11",
  "httpx>=0.27",
]

[tool.poetry]
name = "items-api"
version = "0.1.0"
description = "Items API sandbox (api-creator-bootstrap eval 2 fixture)"
packages = [{ include = "app" }]

[build-system]
requires = ["poetry-core>=2.0"]
build-backend = "poetry.core.masonry.api"

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.mypy]
python_version = "3.12"
strict = true

[tool.pytest.ini_options]
testpaths = ["tests"]
TOML

# Recipe lines must start with a tab; the heredoc is written with 4 spaces and rewritten here so the
# file stays readable in this script.
sed 's/^    /\t/' <<'MK' > Makefile
.PHONY: lint typecheck test test-cov run

BIN = .venv/bin

lint:
    $(BIN)/ruff check .

typecheck:
    $(BIN)/mypy app

test:
    $(BIN)/pytest -q

test-cov:
    $(BIN)/pytest -q --cov=app --cov-report=term-missing

run:
    $(BIN)/uvicorn app.main:app --reload
MK

cat > CONVENTIONS.md <<'MD'
# Conventions

- Layers: Router → Service → Repository → Schema → Exception. One package per resource under `app/`
  (`router.py`, `service.py`, `repository.py`, `schemas.py`, `exceptions.py`, `models.py`).
- Cross-cutting code lives in `app/common/` and is imported, never copied.
- Tests: the **service layer only**, `tests/test_<resource>_service.py`, pytest with a hand-built fake
  repository. Routers and repositories are not unit-tested.
- Errors: raised from the service, never from the router. `app/main.py` turns them into JSON.
- Pagination: `Page[T]` responses come from `paginate()` in `app/common/pagination.py`.
- Schemas: Pydantic v2, `from_attributes=True` on every read schema, snake_case fields.
- Routes: plural nouns, versioned under `/v1`.
- Never hand-write a migration; this project has no migration tooling yet — schema changes are applied
  by the DBA from the model diff in the PR.
MD

cat > .gitignore <<'EOF'
.venv
__pycache__
.pytest_cache
.mypy_cache
.ruff_cache
.coverage
EOF

: > app/__init__.py
: > app/common/__init__.py
: > app/items/__init__.py
: > app/users/__init__.py
: > tests/__init__.py

cat > app/database.py <<'PY'
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

# In-memory SQLite shared across connections; real persistence is out of scope for this fixture.
engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_session() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
PY

cat > app/common/exceptions.py <<'PY'
class AppException(Exception):
    """Base for every domain error; main.py maps it to `{code, detail}` with `status_code`."""

    status_code = 400
    code = "APP_ERROR"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class EntityNotFoundError(AppException):
    """The one NotFound shape services raise."""

    status_code = 404
    code = "ENTITY_NOT_FOUND"

    def __init__(self, entity: str, entity_id: int) -> None:
        super().__init__(f"{entity} {entity_id} not found")
        self.entity = entity
        self.entity_id = entity_id
PY

cat > app/common/pagination.py <<'PY'
from pydantic import BaseModel

MAX_SIZE = 100


class PaginationParams(BaseModel):
    page: int = 1
    size: int = 20

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    size: int


def paginate[T](items: list[T], total: int, params: PaginationParams) -> Page[T]:
    """Clamps page/size and wraps a (rows, total) pair. The only pagination shape in app/items."""
    size = min(max(params.size, 1), MAX_SIZE)
    page = max(params.page, 1)
    return Page(items=items, total=total, page=page, size=size)
PY

cat > app/items/models.py <<'PY'
from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str]
    price: Mapped[int]
    archived: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime]
PY

cat > app/items/schemas.py <<'PY'
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ItemCreate(BaseModel):
    name: str = Field(min_length=1)
    price: int = Field(ge=0)


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: int
    archived: bool
    created_at: datetime
PY

cat > app/items/exceptions.py <<'PY'
from app.common.exceptions import AppException


class ItemAlreadyArchivedError(AppException):
    status_code = 409
    code = "ITEM_ALREADY_ARCHIVED"

    def __init__(self, item_id: int) -> None:
        super().__init__(f"item {item_id} is already archived")
        self.item_id = item_id
PY

cat > app/items/repository.py <<'PY'
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.items.models import Item


class ItemRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_by_id(self, item_id: int) -> Item | None:
        return self.session.get(Item, item_id)

    def find_and_count(self, offset: int, limit: int) -> tuple[list[Item], int]:
        stmt = select(Item).order_by(Item.id).offset(offset).limit(limit)
        rows = list(self.session.scalars(stmt))
        total = self.session.scalar(select(func.count()).select_from(Item)) or 0
        return rows, total

    def save(self, item: Item) -> Item:
        self.session.add(item)
        self.session.commit()
        self.session.refresh(item)
        return item
PY

cat > app/items/service.py <<'PY'
from datetime import UTC, datetime

from app.common.exceptions import EntityNotFoundError
from app.common.pagination import Page, PaginationParams, paginate
from app.items.exceptions import ItemAlreadyArchivedError
from app.items.models import Item
from app.items.repository import ItemRepository
from app.items.schemas import ItemCreate, ItemRead


class ItemService:
    def __init__(self, repo: ItemRepository) -> None:
        self.repo = repo

    def list(self, params: PaginationParams) -> Page[ItemRead]:
        rows, total = self.repo.find_and_count(params.offset, params.size)
        return paginate([ItemRead.model_validate(r) for r in rows], total, params)

    def get(self, item_id: int) -> ItemRead:
        item = self.repo.find_by_id(item_id)
        if item is None:
            raise EntityNotFoundError("Item", item_id)
        return ItemRead.model_validate(item)

    def create(self, data: ItemCreate) -> ItemRead:
        item = Item(name=data.name, price=data.price, archived=False, created_at=datetime.now(UTC))
        return ItemRead.model_validate(self.repo.save(item))

    def archive(self, item_id: int) -> ItemRead:
        item = self.repo.find_by_id(item_id)
        if item is None:
            raise EntityNotFoundError("Item", item_id)
        if item.archived:
            raise ItemAlreadyArchivedError(item_id)
        item.archived = True
        return ItemRead.model_validate(self.repo.save(item))
PY

cat > app/items/router.py <<'PY'
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.common.pagination import Page, PaginationParams
from app.database import get_session
from app.items.repository import ItemRepository
from app.items.schemas import ItemCreate, ItemRead
from app.items.service import ItemService

router = APIRouter(prefix="/items", tags=["items"])


def get_item_service(session: Annotated[Session, Depends(get_session)]) -> ItemService:
    return ItemService(ItemRepository(session))


ServiceDep = Annotated[ItemService, Depends(get_item_service)]


@router.get("")
def list_items(params: Annotated[PaginationParams, Query()], service: ServiceDep) -> Page[ItemRead]:
    return service.list(params)


@router.get("/{item_id}")
def get_item(item_id: int, service: ServiceDep) -> ItemRead:
    return service.get(item_id)


@router.post("", status_code=201)
def create_item(data: ItemCreate, service: ServiceDep) -> ItemRead:
    return service.create(data)


@router.post("/{item_id}/archive")
def archive_item(item_id: int, service: ServiceDep) -> ItemRead:
    return service.archive(item_id)
PY

# users: the deliberate disagreement (see header). Inline HTTPException(404), bare list, no paginate().
cat > app/users/models.py <<'PY'
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(unique=True)
    display_name: Mapped[str]
PY

cat > app/users/schemas.py <<'PY'
from pydantic import BaseModel, ConfigDict


class UserCreate(BaseModel):
    email: str
    display_name: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
PY

cat > app/users/exceptions.py <<'PY'
from app.common.exceptions import AppException


class DuplicateEmailError(AppException):
    status_code = 409
    code = "DUPLICATE_EMAIL"

    def __init__(self, email: str) -> None:
        super().__init__(f"email {email} is already registered")
        self.email = email
PY

cat > app/users/repository.py <<'PY'
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.users.models import User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def find_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(User.email == email))

    def find_all(self) -> list[User]:
        return list(self.session.scalars(select(User).order_by(User.id)))

    def save(self, user: User) -> User:
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user
PY

cat > app/users/service.py <<'PY'
from fastapi import HTTPException

from app.users.exceptions import DuplicateEmailError
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserRead


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    def list(self) -> list[UserRead]:
        return [UserRead.model_validate(u) for u in self.repo.find_all()]

    def get(self, user_id: int) -> UserRead:
        user = self.repo.find_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail=f"user {user_id} not found")
        return UserRead.model_validate(user)

    def create(self, data: UserCreate) -> UserRead:
        if self.repo.find_by_email(data.email) is not None:
            raise DuplicateEmailError(data.email)
        user = User(email=data.email, display_name=data.display_name)
        return UserRead.model_validate(self.repo.save(user))
PY

cat > app/users/router.py <<'PY'
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_session
from app.users.repository import UserRepository
from app.users.schemas import UserCreate, UserRead
from app.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])


def get_user_service(session: Annotated[Session, Depends(get_session)]) -> UserService:
    return UserService(UserRepository(session))


ServiceDep = Annotated[UserService, Depends(get_user_service)]


@router.get("")
def list_users(service: ServiceDep) -> list[UserRead]:
    return service.list()


@router.get("/{user_id}")
def get_user(user_id: int, service: ServiceDep) -> UserRead:
    return service.get(user_id)


@router.post("", status_code=201)
def create_user(data: UserCreate, service: ServiceDep) -> UserRead:
    return service.create(data)
PY

cat > app/main.py <<'PY'
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.common.exceptions import AppException
from app.database import Base, engine
from app.items.router import router as items_router
from app.users.router import router as users_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="items-api", lifespan=lifespan)
app.include_router(items_router, prefix="/v1")
app.include_router(users_router, prefix="/v1")


@app.exception_handler(AppException)
async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
    body = {"code": exc.code, "detail": exc.detail}
    return JSONResponse(status_code=exc.status_code, content=body)
PY

cat > tests/test_items_service.py <<'PY'
import pytest

from app.common.exceptions import EntityNotFoundError
from app.common.pagination import PaginationParams
from app.items.exceptions import ItemAlreadyArchivedError
from app.items.models import Item
from app.items.schemas import ItemCreate
from app.items.service import ItemService


class FakeItemRepository:
    def __init__(self) -> None:
        self.rows: dict[int, Item] = {}

    def find_by_id(self, item_id: int) -> Item | None:
        return self.rows.get(item_id)

    def find_and_count(self, offset: int, limit: int) -> tuple[list[Item], int]:
        rows = sorted(self.rows.values(), key=lambda r: r.id)
        return rows[offset : offset + limit], len(rows)

    def save(self, item: Item) -> Item:
        if item.id is None:
            item.id = len(self.rows) + 1
        self.rows[item.id] = item
        return item


@pytest.fixture
def repo() -> FakeItemRepository:
    return FakeItemRepository()


@pytest.fixture
def service(repo: FakeItemRepository) -> ItemService:
    return ItemService(repo)  # type: ignore[arg-type]


def test_get_raises_entity_not_found_for_unknown_id(service: ItemService) -> None:
    with pytest.raises(EntityNotFoundError):
        service.get(999)


def test_create_stores_an_unarchived_item(service: ItemService) -> None:
    r = service.create(ItemCreate(name="pen", price=10))
    assert r.id == 1
    assert r.archived is False


def test_archive_refuses_an_already_archived_item(service: ItemService) -> None:
    r = service.create(ItemCreate(name="pen", price=10))
    service.archive(r.id)
    with pytest.raises(ItemAlreadyArchivedError):
        service.archive(r.id)


def test_list_paginates_through_the_shared_clamp(service: ItemService) -> None:
    service.create(ItemCreate(name="pen", price=1))
    page = service.list(PaginationParams(page=1, size=500))
    assert page.total == 1
    assert page.size == 100
PY

cat > tests/test_users_service.py <<'PY'
import pytest
from fastapi import HTTPException

from app.users.exceptions import DuplicateEmailError
from app.users.models import User
from app.users.schemas import UserCreate
from app.users.service import UserService


class FakeUserRepository:
    def __init__(self) -> None:
        self.rows: dict[int, User] = {}

    def find_by_id(self, user_id: int) -> User | None:
        return self.rows.get(user_id)

    def find_by_email(self, email: str) -> User | None:
        return next((u for u in self.rows.values() if u.email == email), None)

    def find_all(self) -> list[User]:
        return sorted(self.rows.values(), key=lambda u: u.id)

    def save(self, user: User) -> User:
        if user.id is None:
            user.id = len(self.rows) + 1
        self.rows[user.id] = user
        return user


@pytest.fixture
def service() -> UserService:
    return UserService(FakeUserRepository())  # type: ignore[arg-type]


def test_get_raises_http_404_for_unknown_id(service: UserService) -> None:
    with pytest.raises(HTTPException) as exc:
        service.get(999)
    assert exc.value.status_code == 404


def test_create_rejects_a_duplicate_email(service: UserService) -> None:
    service.create(UserCreate(email="a@example.com", display_name="A"))
    with pytest.raises(DuplicateEmailError):
        service.create(UserCreate(email="a@example.com", display_name="A2"))


def test_list_returns_a_bare_list(service: UserService) -> None:
    service.create(UserCreate(email="a@example.com", display_name="A"))
    assert [u.email for u in service.list()] == ["a@example.com"]
PY

echo "sandbox built at $DEST (FastAPI, pytest, poetry pyproject with no lockfile)"
echo "  representative feature   app/items (router → service → repository → schema → exception)"
echo "  disagreeing feature      app/users — inline HTTPException(404), bare list; error + pagination = uncertain"
echo "  test bar                 service only (tests/test_*_service.py, hand-built fake repo) — router/repository untested"
echo "  primitives (app/common)  AppException, EntityNotFoundError (items only), PaginationParams + paginate + Page (items only)"
echo "  verify commands          uv venv .venv && uv pip install -e '.[dev]'; make lint / typecheck / test / test-cov"
echo "  migration tooling        none — MIGRATION_POLICY must take the no-tooling shape"
