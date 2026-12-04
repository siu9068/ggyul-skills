# Phase 9 · Common module (§8)

Cross-cutting DTOs/helpers under `<api root>/src/common/` (`apps/api/` in monorepo mode,
the repo root standalone — layout.md). Domain modules
import these.

## dtos/pagination.dto.ts (§8.1)

```ts
import { ApiProperty } from '@nestjs/swagger';
import { Expose, Type } from 'class-transformer';
import { IsInt, IsOptional, Max, Min } from 'class-validator';

export class PaginationDto {
  @IsInt() @IsOptional() @Min(1) @Max(100) @Type(() => Number)
  limit = 15;

  @IsInt() @IsOptional() @Min(0) @Type(() => Number)
  offset = 0;
}

export class PaginationMetaDto {
  @ApiProperty({ description: '페이지 크기' }) @Expose() limit!: number;
  @ApiProperty({ description: '오프셋' })     @Expose() offset!: number;
  @ApiProperty({ description: '전체 개수' })  @Expose() total!: number;
}

// List wrapper — each domain subclasses and types `data`.
export abstract class PaginatedResDto {
  @Expose() @Type(() => PaginationMetaDto)
  pagination!: PaginationMetaDto;
}
```

Usage in a service — build an **instance**, never a plain literal (global
`excludeAll` blanks literals to `{}`, §4/§8.1):

```ts
return plainToInstance(ClientUserListResDto, {
  data: users,
  pagination: { limit, offset, total },
});
```

## decorators/transform.ts (§8.2)

```ts
// querystring 'true'/'false' → boolean; a @Transform callback (NOT a decorator), so camelCase
export const stringToBoolean = <T>({ value }: { value: T }): T | boolean => {
  if (typeof value !== 'string') return value;
  const v = value.toLowerCase();
  return v === 'true' ? true : v === 'false' ? false : value;
};
```

## Wire-case rule (§8.3) — no transform layer

Request and response bodies are **camelCase** on the wire; the DTO property IS
the wire key, so there is no case-conversion layer. snake_case appears only at the
DB column, handled by `SnakeNamingStrategy`. Don't add a boundary transform unless
an external consumer genuinely requires snake_case wire (then you must plug all
four leak paths the guide lists).

## Gate

`PaginationDto`, `PaginationMetaDto`, `PaginatedResDto`, and the transform
helper exist; the list wrapper is abstract for domains to extend; DTOs use
`@Expose()`.
