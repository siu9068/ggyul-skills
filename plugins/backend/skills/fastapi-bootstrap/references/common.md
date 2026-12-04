# Phase 9 · Common schemas and pagination

Two small modules every domain builds on: the camelCase base model with the generic
list wrapper, and the pagination query dependency.

## app/common/schemas.py

```python
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Base for every request and response schema.

    Python stays snake_case, the wire stays camelCase. populate_by_name lets services
    construct these with Python field names while FastAPI serializes responses using
    the aliases — so neither side has to compromise and the OpenAPI document
    describes the keys the API actually emits.
    """

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class PageMeta(CamelModel):
    limit: int
    offset: int
    total: int


class PaginatedResponse[T](CamelModel):
    """Envelope for every list endpoint: {"data": [...], "pagination": {...}}.

    Generic over the item schema, so a domain writes
    PaginatedResponse[ClientUserRes] as a return annotation and gets a correct
    OpenAPI schema — no per-domain subclass to declare and keep in sync.
    """

    data: list[T]
    pagination: PageMeta
```

The PEP 695 `[T]` syntax needs Python 3.12, which phase 1 already requires.

Because request schemas inherit `CamelModel` too, `populate_by_name=True` means a
request body is accepted with either `firstName` or `first_name`. That is
deliberate leniency on input and strictness on output — the documented shape is
always the camelCase one.

## app/common/pagination.py

```python
from dataclasses import dataclass
from typing import Annotated

from fastapi import Query


@dataclass
class PaginationParams:
    """Shared list query parameters, used as `Annotated[PaginationParams, Depends()]`.

    A dataclass rather than a Pydantic model because FastAPI expands a dataclass
    dependency into flat query parameters — `?limit=20&offset=0` — and documents each
    one separately, which is what a list endpoint should look like.
    """

    limit: Annotated[int, Query(ge=1, le=100, description="페이지 크기")] = 20
    offset: Annotated[int, Query(ge=0, description="건너뛸 개수")] = 0
```

`le=100` is a real ceiling, not decoration. Without it, one `?limit=1000000` request
loads the entire table into memory and serializes it — the cheapest denial of service
a public list endpoint offers.

Offset pagination is the default because it is what an admin table with page numbers
needs. When a domain later grows an infinite-scroll feed over a large table, that
endpoint should take a cursor instead; do not retrofit the shared type for it, add
the cursor parameters to that endpoint.

## Usage from a domain

```python
async def list_users(
    session: AsyncSession, page: PaginationParams
) -> PaginatedResponse[ClientUserRes]:
    ...
    return PaginatedResponse[ClientUserRes](
        data=[ClientUserRes.model_validate(row) for row in rows],
        pagination=PageMeta(limit=page.limit, offset=page.offset, total=total),
    )
```

The service returns the fully built envelope rather than a tuple the router unpacks.
Keeping the shape in one place is what lets every list endpoint in the project look
identical to the frontend.

## Gate

`CamelModel`, `PageMeta`, and the generic `PaginatedResponse[T]` exist in
`app/common/schemas.py`, and `PaginationParams` in `app/common/pagination.py`.
`PaginatedResponse` must be generic — if a domain has to subclass it to name its item
type, the parameterisation is wrong.
