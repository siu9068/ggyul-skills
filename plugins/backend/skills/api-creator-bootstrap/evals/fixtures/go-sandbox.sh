#!/usr/bin/env bash
#
# Builds the sandbox for evals.json eval 3 (`go-gin-pair`): a small Go + Gin service with one
# representative feature (orders) that goes handler → service → repository → DTO/model → errors, a
# `Repository` interface with an in-memory implementation (no database), a GORM soft-delete field on the
# model (`DeletedAt gorm.DeletedAt` — gorm is a real, light dependency here: three indirect modules),
# typed sentinel errors + an `AppError` that `errors.Is` sees through, a `pagination.Params` + `Clamp()`
# primitive, and a table-driven `service_test.go` driven by a hand-rolled mock repository (no testify,
# no gomock). Tests cover the service layer only — that is the project's real bar, and the generated
# pair must record it rather than raise it.
#
# Committed rather than improvised per run, for the same reason the NestJS fixture is: the eval's
# expected output ("mock strategy = interface + hand-rolled mock", "verify = go vet/test/build",
# "Makefile target list has no .PHONY entry") is only checkable against a fixed sandbox.
#
# The verify chain is real: `make vet`, `make test`, `make cover`, `make build` all exit 0 on a fresh
# build. `make lint` runs `golangci-lint run`, which is NOT vendored and may be absent on the host —
# the Makefile says so; discovery must record it as the project's lint command, not invent another.
# No migration tooling (CONVENTIONS.md says schema changes are applied by hand): `{{MIGRATION_POLICY}}`
# must take the no-tooling shape and never name a plugin skill.
#
# go.sum is committed below (generated once with `go mod tidy` in golang:1.23 and pasted in), so the
# script needs no network and no toolchain to build the sandbox, and a later `go mod tidy` is a no-op.
#
# Verify chain when go is not on PATH (docker, from inside <dest-dir>):
#   docker run --rm -v "$PWD":/src -w /src -e GOFLAGS=-mod=mod -e GOCACHE=/tmp/gocache golang:1.23 \
#     sh -c 'go mod tidy && go vet ./... && go test ./... && go build -o /tmp/server ./cmd/server'
#
# Usage:  bash evals/fixtures/go-sandbox.sh <dest-dir>
# Then:   run the bootstrap against <dest-dir>, and
#         bash evals/check.sh <dest-dir>

set -euo pipefail
DEST="${1:?usage: go-sandbox.sh <dest-dir>}"
mkdir -p "$DEST"; cd "$DEST"
mkdir -p cmd/server internal/orders internal/common/errors internal/common/pagination

cat > go.mod <<'EOF'
module example.com/orders-api

go 1.23

require (
	github.com/gin-gonic/gin v1.10.0
	gorm.io/gorm v1.25.12
)

require (
	github.com/bytedance/sonic v1.11.6 // indirect
	github.com/bytedance/sonic/loader v0.1.1 // indirect
	github.com/cloudwego/base64x v0.1.4 // indirect
	github.com/cloudwego/iasm v0.2.0 // indirect
	github.com/gabriel-vasile/mimetype v1.4.3 // indirect
	github.com/gin-contrib/sse v0.1.0 // indirect
	github.com/go-playground/locales v0.14.1 // indirect
	github.com/go-playground/universal-translator v0.18.1 // indirect
	github.com/go-playground/validator/v10 v10.20.0 // indirect
	github.com/goccy/go-json v0.10.2 // indirect
	github.com/jinzhu/inflection v1.0.0 // indirect
	github.com/jinzhu/now v1.1.5 // indirect
	github.com/json-iterator/go v1.1.12 // indirect
	github.com/klauspost/cpuid/v2 v2.2.7 // indirect
	github.com/leodido/go-urn v1.4.0 // indirect
	github.com/mattn/go-isatty v0.0.20 // indirect
	github.com/modern-go/concurrent v0.0.0-20180306012644-bacd9c7ef1dd // indirect
	github.com/modern-go/reflect2 v1.0.2 // indirect
	github.com/pelletier/go-toml/v2 v2.2.2 // indirect
	github.com/twitchyliquid64/golang-asm v0.15.1 // indirect
	github.com/ugorji/go/codec v1.2.12 // indirect
	golang.org/x/arch v0.8.0 // indirect
	golang.org/x/crypto v0.23.0 // indirect
	golang.org/x/net v0.25.0 // indirect
	golang.org/x/sys v0.20.0 // indirect
	golang.org/x/text v0.15.0 // indirect
	google.golang.org/protobuf v1.34.1 // indirect
	gopkg.in/yaml.v3 v3.0.1 // indirect
)
EOF

# go.sum from `go mod tidy` in golang:1.23 on 2026-09-22; pinned so later runs are network-verified, not re-resolved.
cat > go.sum <<'EOF'
github.com/bytedance/sonic v1.11.6 h1:oUp34TzMlL+OY1OUWxHqsdkgC/Zfc85zGqw9siXjrc0=
github.com/bytedance/sonic v1.11.6/go.mod h1:LysEHSvpvDySVdC2f87zGWf6CIKJcAvqab1ZaiQtds4=
github.com/bytedance/sonic/loader v0.1.1 h1:c+e5Pt1k/cy5wMveRDyk2X4B9hF4g7an8N3zCYjJFNM=
github.com/bytedance/sonic/loader v0.1.1/go.mod h1:ncP89zfokxS5LZrJxl5z0UJcsk4M4yY2JpfqGeCtNLU=
github.com/cloudwego/base64x v0.1.4 h1:jwCgWpFanWmN8xoIUHa2rtzmkd5J2plF/dnLS6Xd/0Y=
github.com/cloudwego/base64x v0.1.4/go.mod h1:0zlkT4Wn5C6NdauXdJRhSKRlJvmclQ1hhJgA0rcu/8w=
github.com/cloudwego/iasm v0.2.0 h1:1KNIy1I1H9hNNFEEH3DVnI4UujN+1zjpuk6gwHLTssg=
github.com/cloudwego/iasm v0.2.0/go.mod h1:8rXZaNYT2n95jn+zTI1sDr+IgcD2GVs0nlbbQPiEFhY=
github.com/davecgh/go-spew v1.1.0/go.mod h1:J7Y8YcW2NihsgmVo/mv3lAwl/skON4iLHjSsI+c5H38=
github.com/davecgh/go-spew v1.1.1 h1:vj9j/u1bqnvCEfJOwUhtlOARqs3+rkHYY13jYWTU97c=
github.com/davecgh/go-spew v1.1.1/go.mod h1:J7Y8YcW2NihsgmVo/mv3lAwl/skON4iLHjSsI+c5H38=
github.com/gabriel-vasile/mimetype v1.4.3 h1:in2uUcidCuFcDKtdcBxlR0rJ1+fsokWf+uqxgUFjbI0=
github.com/gabriel-vasile/mimetype v1.4.3/go.mod h1:d8uq/6HKRL6CGdk+aubisF/M5GcPfT7nKyLpA0lbSSk=
github.com/gin-contrib/sse v0.1.0 h1:Y/yl/+YNO8GZSjAhjMsSuLt29uWRFHdHYUb5lYOV9qE=
github.com/gin-contrib/sse v0.1.0/go.mod h1:RHrZQHXnP2xjPF+u1gW/2HnVO7nvIa9PG3Gm+fLHvGI=
github.com/gin-gonic/gin v1.10.0 h1:nTuyha1TYqgedzytsKYqna+DfLos46nTv2ygFy86HFU=
github.com/gin-gonic/gin v1.10.0/go.mod h1:4PMNQiOhvDRa013RKVbsiNwoyezlm2rm0uX/T7kzp5Y=
github.com/go-playground/assert/v2 v2.2.0 h1:JvknZsQTYeFEAhQwI4qEt9cyV5ONwRHC+lYKSsYSR8s=
github.com/go-playground/assert/v2 v2.2.0/go.mod h1:VDjEfimB/XKnb+ZQfWdccd7VUvScMdVu0Titje2rxJ4=
github.com/go-playground/locales v0.14.1 h1:EWaQ/wswjilfKLTECiXz7Rh+3BjFhfDFKv/oXslEjJA=
github.com/go-playground/locales v0.14.1/go.mod h1:hxrqLVvrK65+Rwrd5Fc6F2O76J/NuW9t0sjnWqG1slY=
github.com/go-playground/universal-translator v0.18.1 h1:Bcnm0ZwsGyWbCzImXv+pAJnYK9S473LQFuzCbDbfSFY=
github.com/go-playground/universal-translator v0.18.1/go.mod h1:xekY+UJKNuX9WP91TpwSH2VMlDf28Uj24BCp08ZFTUY=
github.com/go-playground/validator/v10 v10.20.0 h1:K9ISHbSaI0lyB2eWMPJo+kOS/FBExVwjEviJTixqxL8=
github.com/go-playground/validator/v10 v10.20.0/go.mod h1:dbuPbCMFw/DrkbEynArYaCwl3amGuJotoKCe95atGMM=
github.com/goccy/go-json v0.10.2 h1:CrxCmQqYDkv1z7lO7Wbh2HN93uovUHgrECaO5ZrCXAU=
github.com/goccy/go-json v0.10.2/go.mod h1:6MelG93GURQebXPDq3khkgXZkazVtN9CRI+MGFi0w8I=
github.com/google/go-cmp v0.5.5 h1:Khx7svrCpmxxtHBq5j2mp/xVjsi8hQMfNLvJFAlrGgU=
github.com/google/go-cmp v0.5.5/go.mod h1:v8dTdLbMG2kIc/vJvl+f65V22dbkXbowE6jgT/gNBxE=
github.com/google/gofuzz v1.0.0/go.mod h1:dBl0BpW6vV/+mYPU4Po3pmUjxk6FQPldtuIdl/M65Eg=
github.com/jinzhu/inflection v1.0.0 h1:K317FqzuhWc8YvSVlFMCCUb36O/S9MCKRDI7QkRKD/E=
github.com/jinzhu/inflection v1.0.0/go.mod h1:h+uFLlag+Qp1Va5pdKtLDYj+kHp5pxUVkryuEj+Srlc=
github.com/jinzhu/now v1.1.5 h1:/o9tlHleP7gOFmsnYNz3RGnqzefHA47wQpKrrdTIwXQ=
github.com/jinzhu/now v1.1.5/go.mod h1:d3SSVoowX0Lcu0IBviAWJpolVfI5UJVZZ7cO71lE/z8=
github.com/json-iterator/go v1.1.12 h1:PV8peI4a0ysnczrg+LtxykD8LfKY9ML6u2jnxaEnrnM=
github.com/json-iterator/go v1.1.12/go.mod h1:e30LSqwooZae/UwlEbR2852Gd8hjQvJoHmT4TnhNGBo=
github.com/klauspost/cpuid/v2 v2.0.9/go.mod h1:FInQzS24/EEf25PyTYn52gqo7WaD8xa0213Md/qVLRg=
github.com/klauspost/cpuid/v2 v2.2.7 h1:ZWSB3igEs+d0qvnxR/ZBzXVmxkgt8DdzP6m9pfuVLDM=
github.com/klauspost/cpuid/v2 v2.2.7/go.mod h1:Lcz8mBdAVJIBVzewtcLocK12l3Y+JytZYpaMropDUws=
github.com/knz/go-libedit v1.10.1/go.mod h1:MZTVkCWyz0oBc7JOWP3wNAzd002ZbM/5hgShxwh4x8M=
github.com/leodido/go-urn v1.4.0 h1:WT9HwE9SGECu3lg4d/dIA+jxlljEa1/ffXKmRjqdmIQ=
github.com/leodido/go-urn v1.4.0/go.mod h1:bvxc+MVxLKB4z00jd1z+Dvzr47oO32F/QSNjSBOlFxI=
github.com/mattn/go-isatty v0.0.20 h1:xfD0iDuEKnDkl03q4limB+vH+GxLEtL/jb4xVJSWWEY=
github.com/mattn/go-isatty v0.0.20/go.mod h1:W+V8PltTTMOvKvAeJH7IuucS94S2C6jfK/D7dTCTo3Y=
github.com/modern-go/concurrent v0.0.0-20180228061459-e0a39a4cb421/go.mod h1:6dJC0mAP4ikYIbvyc7fijjWJddQyLn8Ig3JB5CqoB9Q=
github.com/modern-go/concurrent v0.0.0-20180306012644-bacd9c7ef1dd h1:TRLaZ9cD/w8PVh93nsPXa1VrQ6jlwL5oN8l14QlcNfg=
github.com/modern-go/concurrent v0.0.0-20180306012644-bacd9c7ef1dd/go.mod h1:6dJC0mAP4ikYIbvyc7fijjWJddQyLn8Ig3JB5CqoB9Q=
github.com/modern-go/reflect2 v1.0.2 h1:xBagoLtFs94CBntxluKeaWgTMpvLxC4ur3nMaC9Gz0M=
github.com/modern-go/reflect2 v1.0.2/go.mod h1:yWuevngMOJpCy52FWWMvUC8ws7m/LJsjYzDa0/r8luk=
github.com/pelletier/go-toml/v2 v2.2.2 h1:aYUidT7k73Pcl9nb2gScu7NSrKCSHIDE89b3+6Wq+LM=
github.com/pelletier/go-toml/v2 v2.2.2/go.mod h1:1t835xjRzz80PqgE6HHgN2JOsmgYu/h4qDAS4n929Rs=
github.com/pmezard/go-difflib v1.0.0 h1:4DBwDE0NGyQoBHbLQYPwSUPoCMWR5BEzIk/f1lZbAQM=
github.com/pmezard/go-difflib v1.0.0/go.mod h1:iKH77koFhYxTK1pcRnkKkqfTogsbg7gZNVY4sRDYZ/4=
github.com/stretchr/objx v0.1.0/go.mod h1:HFkY916IF+rwdDfMAkV7OtwuqBVzrE8GR6GFx+wExME=
github.com/stretchr/objx v0.4.0/go.mod h1:YvHI0jy2hoMjB+UWwv71VJQ9isScKT/TqJzVSSt89Yw=
github.com/stretchr/objx v0.5.0/go.mod h1:Yh+to48EsGEfYuaHDzXPcE3xhTkx73EhmCGUpEOglKo=
github.com/stretchr/objx v0.5.2/go.mod h1:FRsXN1f5AsAjCGJKqEizvkpNtU+EGNCLh3NxZ/8L+MA=
github.com/stretchr/testify v1.3.0/go.mod h1:M5WIy9Dh21IEIfnGCwXGc5bZfKNJtfHm1UVUgZn+9EI=
github.com/stretchr/testify v1.7.0/go.mod h1:6Fq8oRcR53rry900zMqJjRRixrwX3KX962/h/Wwjteg=
github.com/stretchr/testify v1.7.1/go.mod h1:6Fq8oRcR53rry900zMqJjRRixrwX3KX962/h/Wwjteg=
github.com/stretchr/testify v1.8.0/go.mod h1:yNjHg4UonilssWZ8iaSj1OCr/vHnekPRkoO+kdMU+MU=
github.com/stretchr/testify v1.8.1/go.mod h1:w2LPCIKwWwSfY2zedu0+kehJoqGctiVI29o6fzry7u4=
github.com/stretchr/testify v1.8.4/go.mod h1:sz/lmYIOXD/1dqDmKjjqLyZ2RngseejIcXlSw2iwfAo=
github.com/stretchr/testify v1.9.0 h1:HtqpIVDClZ4nwg75+f6Lvsy/wHu+3BoSGCbBAcpTsTg=
github.com/stretchr/testify v1.9.0/go.mod h1:r2ic/lqez/lEtzL7wO/rwa5dbSLXVDPFyf8C91i36aY=
github.com/twitchyliquid64/golang-asm v0.15.1 h1:SU5vSMR7hnwNxj24w34ZyCi/FmDZTkS4MhqMhdFk5YI=
github.com/twitchyliquid64/golang-asm v0.15.1/go.mod h1:a1lVb/DtPvCB8fslRZhAngC2+aY1QWCk3Cedj/Gdt08=
github.com/ugorji/go/codec v1.2.12 h1:9LC83zGrHhuUA9l16C9AHXAqEV/2wBQ4nkvumAE65EE=
github.com/ugorji/go/codec v1.2.12/go.mod h1:UNopzCgEMSXjBc6AOMqYvWC1ktqTAfzJZUZgYf6w6lg=
golang.org/x/arch v0.0.0-20210923205945-b76863e36670/go.mod h1:5om86z9Hs0C8fWVUuoMHwpExlXzs5Tkyp9hOrfG7pp8=
golang.org/x/arch v0.8.0 h1:3wRIsP3pM4yUptoR96otTUOXI367OS0+c9eeRi9doIc=
golang.org/x/arch v0.8.0/go.mod h1:FEVrYAQjsQXMVJ1nsMoVVXPZg6p2JE2mx8psSWTDQys=
golang.org/x/crypto v0.23.0 h1:dIJU/v2J8Mdglj/8rJ6UUOM3Zc9zLZxVZwwxMooUSAI=
golang.org/x/crypto v0.23.0/go.mod h1:CKFgDieR+mRhux2Lsu27y0fO304Db0wZe70UKqHu0v8=
golang.org/x/net v0.25.0 h1:d/OCCoBEUq33pjydKrGQhw7IlUPI2Oylr+8qLx49kac=
golang.org/x/net v0.25.0/go.mod h1:JkAGAh7GEvH74S6FOH42FLoXpXbE/aqXSrIQjXgsiwM=
golang.org/x/sys v0.5.0/go.mod h1:oPkhp1MJrh7nUepCBck5+mAzfO9JrbApNNgaTdGDITg=
golang.org/x/sys v0.6.0/go.mod h1:oPkhp1MJrh7nUepCBck5+mAzfO9JrbApNNgaTdGDITg=
golang.org/x/sys v0.20.0 h1:Od9JTbYCk261bKm4M/mw7AklTlFYIa0bIp9BgSm1S8Y=
golang.org/x/sys v0.20.0/go.mod h1:/VUhepiaJMQUp4+oa/7Zr1D23ma6VTLIYjOOTFZPUcA=
golang.org/x/text v0.15.0 h1:h1V/4gjBv8v9cjcR6+AR5+/cIYK5N/WAgiv4xlsEtAk=
golang.org/x/text v0.15.0/go.mod h1:18ZOQIKpY8NJVqYksKHtTdi31H5itFRjB5/qKTNYzSU=
golang.org/x/xerrors v0.0.0-20191204190536-9bdfabe68543 h1:E7g+9GITq07hpfrRu66IVDexMakfv52eLZ2CXBWiKr4=
golang.org/x/xerrors v0.0.0-20191204190536-9bdfabe68543/go.mod h1:I/5z698sn9Ka8TeJc9MKroUUfqBBauWjQqLJ2OPfmY0=
google.golang.org/protobuf v1.34.1 h1:9ddQBjfCyZPOHPUiPxpYESBLc+T8P3E+Vo4IbKZgFWg=
google.golang.org/protobuf v1.34.1/go.mod h1:c6P6GXX6sHbq/GpV6MGZEdwhWPcYBgnhAHhKbcUYpos=
gopkg.in/check.v1 v0.0.0-20161208181325-20d25e280405 h1:yhCVgyC4o1eVCa2tZl7eS0r+SDo693bJlVdllGtEeKM=
gopkg.in/check.v1 v0.0.0-20161208181325-20d25e280405/go.mod h1:Co6ibVJAznAaIkqp8huTwlJQCZ016jof/cbN4VW5Yz0=
gopkg.in/yaml.v3 v3.0.0-20200313102051-9f266ea9e77c/go.mod h1:K4uyk7z7BCEPqu6E+C64Yfv1cQ7kz7rIZviUmN+EgEM=
gopkg.in/yaml.v3 v3.0.1 h1:fxVm/GzAzEWqLHuvctI91KS9hhNmmWOoWu0XTYJS7CA=
gopkg.in/yaml.v3 v3.0.1/go.mod h1:K4uyk7z7BCEPqu6E+C64Yfv1cQ7kz7rIZviUmN+EgEM=
gorm.io/gorm v1.25.12 h1:I0u8i2hWQItBq1WfE0o2+WuL9+8L21K9e2HHSTE/0f8=
gorm.io/gorm v1.25.12/go.mod h1:xh7N7RHfYlNc5EmcI/El95gXusucDrQnHXe0+CgWcLQ=
nullprogram.com/x/optparse v1.0.0/go.mod h1:KdyPE+Igbe0jQUrVfMqDMeJQIJZEuyV7pjYmp6pbG50=
rsc.io/pdf v0.1.1/go.mod h1:n8OzWcQ6Sp37PL01nO98y4iUCRdTGarVfzxY20ICaU4=
EOF

cat > Makefile <<'EOF'
.PHONY: lint vet test cover build run

# golangci-lint is not vendored; install it from https://golangci-lint.run if `make lint` says command not found.
lint:
	golangci-lint run ./...

vet:
	go vet ./...

test:
	go test ./...

cover:
	go test -coverprofile=coverage.out ./... && go tool cover -func=coverage.out

build:
	go build -o bin/server ./cmd/server

run:
	go run ./cmd/server
EOF

cat > CONVENTIONS.md <<'EOF'
# Conventions

## Layers
Every feature lives in `internal/<feature>/` as handler → service → repository → dto/model.
Handlers parse and write HTTP only. Services hold the rules. Repositories hold the data access.

## Interfaces and mocks
The repository is an interface (`Repository`) with a concrete implementation. Tests mock it with a
hand-rolled struct whose methods are function fields. No testify, no gomock.

## Tests
`go test ./...`. Table-driven, on the service layer. Handlers and repositories are not unit tested.

## Errors
Sentinels live in `internal/common/errors` (`ErrNotFound`, `ErrConflict`, `ErrValidation`).
Services return an `*AppError` built by that package's constructors; it wraps the sentinel so
`errors.Is(err, ErrNotFound)` holds through the wrap. Handlers map `AppError.Status` to the response.

## Soft delete
Models carry `DeletedAt gorm.DeletedAt`. Nothing is hard-deleted; repositories skip deleted rows.

## Docs
No swaggo annotations, no doc comments on handlers. The route table in `handler.go` is the API doc.

## Schema changes
No migration tooling. Schema changes are applied by hand by whoever owns the database.

## Verify
`make vet`, `make test`, `make cover`, `make build`. `make lint` needs golangci-lint on the host.
EOF

cat > .gitignore <<'EOF'
bin/
coverage.out
EOF

cat > cmd/server/main.go <<'EOF'
package main

import (
	"log"
	"os"

	"github.com/gin-gonic/gin"

	"example.com/orders-api/internal/orders"
)

func main() {
	r := gin.Default()
	repo := orders.NewMemoryRepository()
	orders.NewHandler(orders.NewService(repo)).Register(r)

	addr := ":8080"
	if p := os.Getenv("PORT"); p != "" {
		addr = ":" + p
	}
	log.Fatal(r.Run(addr))
}
EOF

cat > internal/common/errors/errors.go <<'EOF'
package errors

import (
	stderrors "errors"
	"fmt"
	"net/http"
)

// Sentinels. Compare with errors.Is; an AppError wraps one of these.
var (
	ErrNotFound   = stderrors.New("not found")
	ErrConflict   = stderrors.New("conflict")
	ErrValidation = stderrors.New("validation failed")
)

// AppError is what a handler turns into an HTTP response.
type AppError struct {
	Code    string
	Status  int
	Message string
	cause   error
}

func (e *AppError) Error() string { return e.Message }
func (e *AppError) Unwrap() error { return e.cause }

func NotFound(entity, id string) *AppError {
	return &AppError{Code: "NOT_FOUND", Status: http.StatusNotFound, Message: fmt.Sprintf("%s %s not found", entity, id), cause: ErrNotFound}
}

func Conflict(msg string) *AppError {
	return &AppError{Code: "CONFLICT", Status: http.StatusConflict, Message: msg, cause: ErrConflict}
}

func Validation(msg string) *AppError {
	return &AppError{Code: "VALIDATION", Status: http.StatusBadRequest, Message: msg, cause: ErrValidation}
}

// Is and As re-export the stdlib so callers import one errors package.
func Is(err, target error) bool { return stderrors.Is(err, target) }
func As(err error, target any) bool { return stderrors.As(err, target) }
EOF

cat > internal/common/pagination/pagination.go <<'EOF'
package pagination

const (
	DefaultLimit = 20
	MaxLimit     = 100
)

type Params struct {
	Page  int `form:"page"`
	Limit int `form:"limit"`
}

// Clamp normalises page/limit; every list endpoint calls it before touching the repository.
func (p Params) Clamp() Params {
	if p.Page < 1 {
		p.Page = 1
	}
	if p.Limit < 1 {
		p.Limit = DefaultLimit
	}
	if p.Limit > MaxLimit {
		p.Limit = MaxLimit
	}
	return p
}

func (p Params) Offset() int { return (p.Page - 1) * p.Limit }

type Page[T any] struct {
	Items []T `json:"items"`
	Total int `json:"total"`
	Page  int `json:"page"`
	Limit int `json:"limit"`
}
EOF

cat > internal/orders/model.go <<'EOF'
package orders

import (
	"time"

	"gorm.io/gorm"
)

type Status string

const (
	StatusPending   Status = "pending"
	StatusShipped   Status = "shipped"
	StatusCancelled Status = "cancelled"
)

type Order struct {
	ID         string `gorm:"primaryKey"`
	CustomerID string
	Status     Status
	Total      int64
	CreatedAt  time.Time
	DeletedAt  gorm.DeletedAt `gorm:"index"` // soft delete: rows are never hard-deleted
}
EOF

cat > internal/orders/dto.go <<'EOF'
package orders

import "time"

type CreateOrderRequest struct {
	CustomerID string `json:"customerId" binding:"required"`
	Total      int64  `json:"total" binding:"required,gt=0"`
}

type OrderResponse struct {
	ID         string `json:"id"`
	CustomerID string `json:"customerId"`
	Status     Status `json:"status"`
	Total      int64  `json:"total"`
	CreatedAt  string `json:"createdAt"`
}

func toResponse(o Order) OrderResponse {
	return OrderResponse{
		ID:         o.ID,
		CustomerID: o.CustomerID,
		Status:     o.Status,
		Total:      o.Total,
		CreatedAt:  o.CreatedAt.UTC().Format(time.RFC3339),
	}
}
EOF

cat > internal/orders/repository.go <<'EOF'
package orders

import (
	"sync"
	"time"

	"gorm.io/gorm"

	apperr "example.com/orders-api/internal/common/errors"
)

// Repository is the data-access boundary. Tests replace it with a hand-rolled mock (see service_test.go).
type Repository interface {
	FindByID(id string) (Order, error)
	FindAndCount(offset, limit int) ([]Order, int, error)
	Save(o Order) (Order, error)
	Delete(id string) error
}

type memoryRepository struct {
	mu   sync.Mutex
	rows map[string]Order
	ids  []string // insertion order
}

func NewMemoryRepository() Repository {
	return &memoryRepository{rows: map[string]Order{}}
}

func (r *memoryRepository) FindByID(id string) (Order, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	o, ok := r.rows[id]
	if !ok || o.DeletedAt.Valid {
		return Order{}, apperr.ErrNotFound
	}
	return o, nil
}

func (r *memoryRepository) FindAndCount(offset, limit int) ([]Order, int, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	live := make([]Order, 0, len(r.ids))
	for _, id := range r.ids {
		if o := r.rows[id]; !o.DeletedAt.Valid {
			live = append(live, o)
		}
	}
	total := len(live)
	if offset >= total {
		return []Order{}, total, nil
	}
	end := min(offset+limit, total)
	return live[offset:end], total, nil
}

func (r *memoryRepository) Save(o Order) (Order, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	if _, ok := r.rows[o.ID]; !ok {
		r.ids = append(r.ids, o.ID)
	}
	r.rows[o.ID] = o
	return o, nil
}

func (r *memoryRepository) Delete(id string) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	o, ok := r.rows[id]
	if !ok || o.DeletedAt.Valid {
		return apperr.ErrNotFound
	}
	o.DeletedAt = gorm.DeletedAt{Time: time.Now(), Valid: true}
	r.rows[id] = o
	return nil
}
EOF

cat > internal/orders/service.go <<'EOF'
package orders

import (
	"fmt"
	"time"

	apperr "example.com/orders-api/internal/common/errors"
	"example.com/orders-api/internal/common/pagination"
)

type Service struct {
	repo Repository
	now  func() time.Time
}

func NewService(repo Repository) *Service {
	return &Service{repo: repo, now: time.Now}
}

func (s *Service) List(p pagination.Params) (pagination.Page[OrderResponse], error) {
	p = p.Clamp()
	rows, total, err := s.repo.FindAndCount(p.Offset(), p.Limit)
	if err != nil {
		return pagination.Page[OrderResponse]{}, err
	}
	items := make([]OrderResponse, 0, len(rows))
	for _, o := range rows {
		items = append(items, toResponse(o))
	}
	return pagination.Page[OrderResponse]{Items: items, Total: total, Page: p.Page, Limit: p.Limit}, nil
}

func (s *Service) Get(id string) (OrderResponse, error) {
	o, err := s.find(id)
	if err != nil {
		return OrderResponse{}, err
	}
	return toResponse(o), nil
}

func (s *Service) Create(req CreateOrderRequest) (OrderResponse, error) {
	now := s.now()
	o := Order{
		ID:         fmt.Sprintf("ord_%d", now.UnixNano()),
		CustomerID: req.CustomerID,
		Status:     StatusPending,
		Total:      req.Total,
		CreatedAt:  now,
	}
	saved, err := s.repo.Save(o)
	if err != nil {
		return OrderResponse{}, err
	}
	return toResponse(saved), nil
}

func (s *Service) Cancel(id string) (OrderResponse, error) {
	o, err := s.find(id)
	if err != nil {
		return OrderResponse{}, err
	}
	if o.Status == StatusShipped {
		return OrderResponse{}, apperr.Conflict(fmt.Sprintf("order %s is shipped and cannot be cancelled", id))
	}
	o.Status = StatusCancelled
	saved, err := s.repo.Save(o)
	if err != nil {
		return OrderResponse{}, err
	}
	return toResponse(saved), nil
}

func (s *Service) Delete(id string) error {
	if err := s.repo.Delete(id); err != nil {
		if apperr.Is(err, apperr.ErrNotFound) {
			return apperr.NotFound("order", id)
		}
		return err
	}
	return nil
}

func (s *Service) find(id string) (Order, error) {
	o, err := s.repo.FindByID(id)
	if err != nil {
		if apperr.Is(err, apperr.ErrNotFound) {
			return Order{}, apperr.NotFound("order", id)
		}
		return Order{}, err
	}
	return o, nil
}
EOF

cat > internal/orders/handler.go <<'EOF'
package orders

import (
	"net/http"

	"github.com/gin-gonic/gin"

	apperr "example.com/orders-api/internal/common/errors"
	"example.com/orders-api/internal/common/pagination"
)

type Handler struct {
	svc *Service
}

func NewHandler(svc *Service) *Handler { return &Handler{svc: svc} }

func (h *Handler) Register(r gin.IRouter) {
	g := r.Group("/orders")
	g.GET("", h.list)
	g.POST("", h.create)
	g.GET("/:id", h.get)
	g.POST("/:id/cancel", h.cancel)
	g.DELETE("/:id", h.delete)
}

func (h *Handler) list(c *gin.Context) {
	var p pagination.Params
	if err := c.ShouldBindQuery(&p); err != nil {
		writeError(c, apperr.Validation(err.Error()))
		return
	}
	page, err := h.svc.List(p)
	if err != nil {
		writeError(c, err)
		return
	}
	c.JSON(http.StatusOK, page)
}

func (h *Handler) get(c *gin.Context) {
	res, err := h.svc.Get(c.Param("id"))
	if err != nil {
		writeError(c, err)
		return
	}
	c.JSON(http.StatusOK, res)
}

func (h *Handler) create(c *gin.Context) {
	var req CreateOrderRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		writeError(c, apperr.Validation(err.Error()))
		return
	}
	res, err := h.svc.Create(req)
	if err != nil {
		writeError(c, err)
		return
	}
	c.JSON(http.StatusCreated, res)
}

func (h *Handler) cancel(c *gin.Context) {
	res, err := h.svc.Cancel(c.Param("id"))
	if err != nil {
		writeError(c, err)
		return
	}
	c.JSON(http.StatusOK, res)
}

func (h *Handler) delete(c *gin.Context) {
	if err := h.svc.Delete(c.Param("id")); err != nil {
		writeError(c, err)
		return
	}
	c.Status(http.StatusNoContent)
}

func writeError(c *gin.Context, err error) {
	var ae *apperr.AppError
	if apperr.As(err, &ae) {
		c.JSON(ae.Status, gin.H{"code": ae.Code, "message": ae.Message})
		return
	}
	c.JSON(http.StatusInternalServerError, gin.H{"code": "INTERNAL", "message": "internal error"})
}
EOF

cat > internal/orders/service_test.go <<'EOF'
package orders

import (
	"testing"
	"time"

	apperr "example.com/orders-api/internal/common/errors"
	"example.com/orders-api/internal/common/pagination"
)

// mockRepo is the house mock: a struct of function fields satisfying Repository.
// Unset fields panic on call so a test cannot silently depend on a method it did not stub.
type mockRepo struct {
	findByID     func(id string) (Order, error)
	findAndCount func(offset, limit int) ([]Order, int, error)
	save         func(o Order) (Order, error)
	delete       func(id string) error
}

func (m *mockRepo) FindByID(id string) (Order, error)                    { return m.findByID(id) }
func (m *mockRepo) FindAndCount(offset, limit int) ([]Order, int, error) { return m.findAndCount(offset, limit) }
func (m *mockRepo) Save(o Order) (Order, error)                          { return m.save(o) }
func (m *mockRepo) Delete(id string) error                               { return m.delete(id) }

func passthroughSave(o Order) (Order, error) { return o, nil }

func TestService_Get(t *testing.T) {
	tests := []struct {
		name    string
		repo    *mockRepo
		wantErr error
	}{
		{
			name:    "found",
			repo:    &mockRepo{findByID: func(string) (Order, error) { return Order{ID: "o1", Status: StatusPending}, nil }},
			wantErr: nil,
		},
		{
			name:    "unknown id maps to AppError wrapping ErrNotFound",
			repo:    &mockRepo{findByID: func(string) (Order, error) { return Order{}, apperr.ErrNotFound }},
			wantErr: apperr.ErrNotFound,
		},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			_, err := NewService(tt.repo).Get("o1")
			if !apperr.Is(err, tt.wantErr) {
				t.Fatalf("Get() error = %v, want %v", err, tt.wantErr)
			}
			if tt.wantErr != nil {
				var ae *apperr.AppError
				if !apperr.As(err, &ae) || ae.Status != 404 {
					t.Fatalf("Get() error = %#v, want *AppError with Status 404", err)
				}
			}
		})
	}
}

func TestService_Cancel(t *testing.T) {
	tests := []struct {
		name       string
		status     Status
		wantStatus Status
		wantErr    error
	}{
		{name: "pending is cancelled", status: StatusPending, wantStatus: StatusCancelled},
		{name: "shipped is refused with ErrConflict", status: StatusShipped, wantErr: apperr.ErrConflict},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			repo := &mockRepo{
				findByID: func(id string) (Order, error) { return Order{ID: id, Status: tt.status}, nil },
				save:     passthroughSave,
			}
			res, err := NewService(repo).Cancel("o1")
			if !apperr.Is(err, tt.wantErr) {
				t.Fatalf("Cancel() error = %v, want %v", err, tt.wantErr)
			}
			if tt.wantErr == nil && res.Status != tt.wantStatus {
				t.Fatalf("Cancel() status = %q, want %q", res.Status, tt.wantStatus)
			}
		})
	}
}

func TestService_Create(t *testing.T) {
	fixed := time.Date(2026, 9, 22, 12, 0, 0, 0, time.UTC)
	repo := &mockRepo{save: passthroughSave}
	svc := NewService(repo)
	svc.now = func() time.Time { return fixed }

	res, err := svc.Create(CreateOrderRequest{CustomerID: "c1", Total: 10})
	if err != nil {
		t.Fatalf("Create() error = %v", err)
	}
	if res.Status != StatusPending {
		t.Fatalf("Create() status = %q, want pending", res.Status)
	}
	if res.CreatedAt != "2026-09-22T12:00:00Z" {
		t.Fatalf("Create() createdAt = %q, want RFC3339 UTC", res.CreatedAt)
	}
}

func TestService_List(t *testing.T) {
	tests := []struct {
		name       string
		in         pagination.Params
		wantOffset int
		wantLimit  int
	}{
		{name: "defaults", in: pagination.Params{}, wantOffset: 0, wantLimit: pagination.DefaultLimit},
		{name: "limit is clamped to MaxLimit", in: pagination.Params{Page: 2, Limit: 500}, wantOffset: 100, wantLimit: pagination.MaxLimit},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			var gotOffset, gotLimit int
			repo := &mockRepo{findAndCount: func(offset, limit int) ([]Order, int, error) {
				gotOffset, gotLimit = offset, limit
				return []Order{}, 0, nil
			}}
			page, err := NewService(repo).List(tt.in)
			if err != nil {
				t.Fatalf("List() error = %v", err)
			}
			if gotOffset != tt.wantOffset || gotLimit != tt.wantLimit {
				t.Fatalf("repo called with (%d, %d), want (%d, %d)", gotOffset, gotLimit, tt.wantOffset, tt.wantLimit)
			}
			if page.Limit != tt.wantLimit {
				t.Fatalf("List() page.Limit = %d, want %d", page.Limit, tt.wantLimit)
			}
		})
	}
}
EOF

echo "sandbox built at $DEST (Go 1.23, Gin)"
echo "  representative feature   internal/orders (handler → service → repository → dto/model), Repository interface + in-memory impl"
echo "  test bar                 service only (service_test.go, table-driven, hand-rolled mockRepo) — handler/repository untested"
echo "  primitives               internal/common/errors (sentinels + AppError), internal/common/pagination (Params + Clamp)"
echo "  verify commands          make vet / test / cover / build (all real); make lint = golangci-lint run, may be absent on the host"
echo "  migration tooling        none — MIGRATION_POLICY must take the no-tooling shape"
