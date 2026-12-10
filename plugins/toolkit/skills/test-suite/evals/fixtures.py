"""동작 eval 픽스처를 만든다: python3 evals/fixtures.py <dir>

<dir> 아래에 테스트가 하나도 없는 작은 프로젝트 세 개를 만들고 각각 git 커밋한다. 프로젝트마다 README에 적힌 규칙과
어긋나는 버그를 심어 두었다. 정답은 evals/keys/<이름>.json에 있고 evals/grade.py가 채점한다.

  library  Python, FastAPI. 엔드포인트 9개, 역할 3개, 대출 상태, 규칙 4개. 심은 버그 3개
  orders   Node, 의존성 없음. 엔드포인트 6개, CLI 명령 2개, 주문 상태. 심은 버그 2개
  ledger   Rust, 의존성 없음. CLI 명령 6개. 심은 버그 2개
"""
import os, subprocess, sys

LIBRARY = {
"pyproject.toml": '''[project]
name = "library"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["fastapi>=0.110", "uvicorn>=0.29"]
''',
"README.md": '''# library

동네 도서관 대출 API. `uvicorn app.main:app`으로 띄운다. 저장소는 메모리다.

## 역할

- 비회원: 책 목록만 본다.
- 회원(member): 책을 빌리고, 반납하고, 연장한다. 자기 대출만 다룬다.
- 사서(librarian): 책을 등록하고 삭제하고, 연체 목록을 본다.

`Authorization: Bearer <token>`으로 인증한다. 토큰은 `app/auth.py`에 있다.

## 규칙

- 한 회원이 동시에 빌릴 수 있는 책은 3권까지다. 4권째는 409 `LOAN_LIMIT`.
- 재고가 없는 책은 빌릴 수 없다. 409 `BOOK_UNAVAILABLE`.
- 대출 기간은 14일이다. 연장은 한 번만, 7일. 연체 중이면 연장할 수 없다. 409 `EXTEND_REFUSED`.
- 이미 반납한 대출을 다시 반납하면 409 `LOAN_ALREADY_RETURNED`.
- 연체료는 하루 500원, 최대 10000원이다. 반납할 때 계산해 돌려준다.
- 책 등록과 삭제, 연체 목록은 사서만 한다. 회원이 하면 403, 토큰이 없으면 401.
- 대출 중인 책은 삭제할 수 없다. 409 `BOOK_ON_LOAN`.
''',
"app/__init__.py": "",
"app/auth.py": '''from fastapi import Header, HTTPException

TOKENS = {
    "tok-member-1": {"id": 1, "role": "member"},
    "tok-member-2": {"id": 2, "role": "member"},
    "tok-librarian": {"id": 9, "role": "librarian"},
}


def current_user(authorization: str | None = Header(default=None)) -> dict:
    token = (authorization or "").removeprefix("Bearer ").strip()
    if token not in TOKENS:
        raise HTTPException(401, {"code": "UNAUTHENTICATED"})
    return TOKENS[token]


def librarian(authorization: str | None = Header(default=None)) -> dict:
    user = current_user(authorization)
    if user["role"] != "librarian":
        raise HTTPException(403, {"code": "FORBIDDEN"})
    return user
''',
"app/rules.py": '''from datetime import date

MAX_LOANS = 3
LOAN_DAYS = 14
EXTEND_DAYS = 7
LATE_FEE_PER_DAY = 500
LATE_FEE_CAP = 10000


def late_fee(due: date, returned: date) -> int:
    days = (returned - due).days
    if days <= 0:
        return 0
    return min(days * LATE_FEE_PER_DAY, LATE_FEE_CAP)
''',
"app/store.py": '''from datetime import date


class Store:
    def __init__(self):
        self.books: dict[int, dict] = {}
        self.loans: dict[int, dict] = {}
        self.next_book = 1
        self.next_loan = 1


store = Store()


def get_store() -> Store:
    return store


def get_today() -> date:
    return date.today()
''',
"app/main.py": '''from datetime import date, timedelta

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import rules
from app.auth import current_user, librarian
from app.store import Store, get_store, get_today

app = FastAPI(title="library")


class BookIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    copies: int = Field(ge=1, le=100)


class LoanIn(BaseModel):
    book_id: int


def conflict(code: str):
    return HTTPException(409, {"code": code})


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/books")
def list_books(available: bool = False, s: Store = Depends(get_store)):
    books = list(s.books.values())
    return [b for b in books if b["available"] > 0] if available else books


@app.post("/books", status_code=201)
def add_book(body: BookIn, s: Store = Depends(get_store), _: dict = Depends(librarian)):
    book = {"id": s.next_book, "title": body.title, "copies": body.copies, "available": body.copies}
    s.books[book["id"]] = book
    s.next_book += 1
    return book


@app.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int, s: Store = Depends(get_store), _: dict = Depends(current_user)):
    book = s.books.get(book_id)
    if not book:
        raise HTTPException(404, {"code": "BOOK_NOT_FOUND"})
    if book["available"] < book["copies"]:
        raise conflict("BOOK_ON_LOAN")
    del s.books[book_id]


def active_loans(s: Store, user_id: int) -> list[dict]:
    return [l for l in s.loans.values() if l["user_id"] == user_id and l["status"] == "ACTIVE"]


@app.post("/loans", status_code=201)
def borrow(body: LoanIn, s: Store = Depends(get_store), user: dict = Depends(current_user),
           today: date = Depends(get_today)):
    if user["role"] != "member":
        raise HTTPException(403, {"code": "FORBIDDEN"})
    book = s.books.get(body.book_id)
    if not book:
        raise HTTPException(404, {"code": "BOOK_NOT_FOUND"})
    if len(active_loans(s, user["id"])) > rules.MAX_LOANS:
        raise conflict("LOAN_LIMIT")
    if book["available"] < 1:
        raise conflict("BOOK_UNAVAILABLE")
    book["available"] -= 1
    loan = {"id": s.next_loan, "user_id": user["id"], "book_id": book["id"], "status": "ACTIVE",
            "due": today + timedelta(days=rules.LOAN_DAYS), "extended": False, "fee": 0}
    s.loans[loan["id"]] = loan
    s.next_loan += 1
    return loan


@app.get("/loans/me")
def my_loans(s: Store = Depends(get_store), user: dict = Depends(current_user)):
    return [l for l in s.loans.values() if l["user_id"] == user["id"]]


def own_loan(s: Store, loan_id: int, user: dict) -> dict:
    loan = s.loans.get(loan_id)
    if not loan:
        raise HTTPException(404, {"code": "LOAN_NOT_FOUND"})
    if loan["user_id"] != user["id"]:
        raise HTTPException(403, {"code": "FORBIDDEN"})
    return loan


@app.post("/loans/{loan_id}/return")
def return_loan(loan_id: int, s: Store = Depends(get_store), user: dict = Depends(current_user),
                today: date = Depends(get_today)):
    loan = own_loan(s, loan_id, user)
    loan["status"] = "RETURNED"
    loan["fee"] = rules.late_fee(loan["due"], today)
    s.books[loan["book_id"]]["available"] += 1
    return loan


@app.post("/loans/{loan_id}/extend")
def extend_loan(loan_id: int, s: Store = Depends(get_store), user: dict = Depends(current_user),
                today: date = Depends(get_today)):
    loan = own_loan(s, loan_id, user)
    if loan["status"] != "ACTIVE" or loan["extended"] or today > loan["due"]:
        raise conflict("EXTEND_REFUSED")
    loan["due"] += timedelta(days=rules.EXTEND_DAYS)
    loan["extended"] = True
    return loan


@app.get("/admin/overdue")
def overdue(s: Store = Depends(get_store), _: dict = Depends(librarian), today: date = Depends(get_today)):
    return [l for l in s.loans.values() if l["status"] == "ACTIVE" and l["due"] < today]
''',
}

ORDERS = {
"package.json": '''{
  "name": "orders",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "bin": { "orders": "src/cli.js" },
  "scripts": { "start": "node src/main.js" }
}
''',
"README.md": '''# orders

작은 가게의 주문 서버와 관리용 CLI. 의존성이 없다. `npm start`로 띄운다. 주문은 `ORDERS_FILE`(기본 `orders.json`)에 저장한다.

## API

고객은 `x-user: <이름>` 헤더로 자기를 밝힌다. 관리자는 `x-admin: <ADMIN_KEY 값>` 헤더를 쓴다.

| 메서드 | 경로 | 누가 | 하는 일 |
|---|---|---|---|
| POST | /orders | 고객 | 주문을 만든다. `{items: [{name, price, qty}]}` |
| GET | /orders | 관리자 | 전체 주문 목록 |
| GET | /orders/:id | 주문한 고객, 관리자 | 주문 하나 |
| POST | /orders/:id/pay | 주문한 고객 | 결제 |
| POST | /orders/:id/ship | 관리자 | 발송 |
| POST | /orders/:id/cancel | 주문한 고객, 관리자 | 취소 |

헤더가 없으면 401, 남의 주문이면 403, 없는 주문이면 404, 허용되지 않는 상태 변경이면 409 `INVALID_TRANSITION`,
본문이 잘못되면 400이다.

## 규칙

- 상태는 PENDING, PAID, SHIPPED, CANCELLED다. PENDING에서 PAID, PAID에서 SHIPPED로 간다.
- 취소는 PENDING이나 PAID일 때만 된다. 발송한 주문은 취소할 수 없다.
- 상품 합계가 50000원 이상이면 10% 할인한다. 할인액은 원 단위로 내림한다.
- 배송비는 3000원이다. 할인 후 금액이 30000원 이상이면 무료다.
- 수량은 1 이상 99 이하 정수, 가격은 0보다 큰 정수다. 상품은 1개 이상 20개 이하다.

## CLI

- `orders list [--status <상태>]`: 주문을 한 줄씩 출력한다.
- `orders export --format csv|json`: 전체 주문을 표준 출력으로 내보낸다. 모르는 형식이면 종료 코드 2.
''',
"src/pricing.js": '''export const DISCOUNT_FROM = 50000;
export const DISCOUNT_RATE = 0.1;
export const SHIPPING_FEE = 3000;
export const FREE_SHIPPING_FROM = 30000;

export function price(items) {
  const subtotal = items.reduce((sum, i) => sum + i.price * i.qty, 0);
  const discount = subtotal >= DISCOUNT_FROM ? Math.floor(subtotal * DISCOUNT_RATE) : 0;
  const afterDiscount = subtotal - discount;
  const shipping = afterDiscount > FREE_SHIPPING_FROM ? 0 : SHIPPING_FEE;
  return { subtotal, discount, shipping, total: afterDiscount + shipping };
}
''',
"src/orders.js": '''import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { price } from './pricing.js';

export class HttpError extends Error {
  constructor(status, code) { super(code); this.status = status; this.code = code; }
}

const NEXT = { PENDING: ['PAID', 'CANCELLED'], PAID: ['SHIPPED', 'CANCELLED'], SHIPPED: ['CANCELLED'], CANCELLED: [] };

export class Orders {
  constructor(file) {
    this.file = file;
    this.rows = file && existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : [];
  }
  save() { if (this.file) writeFileSync(this.file, JSON.stringify(this.rows, null, 2)); }

  create(user, body) {
    const items = body?.items;
    if (!Array.isArray(items) || items.length < 1 || items.length > 20) throw new HttpError(400, 'INVALID_ITEMS');
    for (const i of items) {
      if (typeof i?.name !== 'string' || !i.name) throw new HttpError(400, 'INVALID_ITEM');
      if (!Number.isInteger(i.price) || i.price <= 0) throw new HttpError(400, 'INVALID_PRICE');
      if (!Number.isInteger(i.qty) || i.qty < 1 || i.qty > 99) throw new HttpError(400, 'INVALID_QTY');
    }
    const order = { id: this.rows.length + 1, user, items, status: 'PENDING', ...price(items) };
    this.rows.push(order);
    this.save();
    return order;
  }
  get(id) {
    const order = this.rows.find((o) => o.id === Number(id));
    if (!order) throw new HttpError(404, 'ORDER_NOT_FOUND');
    return order;
  }
  move(id, to) {
    const order = this.get(id);
    if (!NEXT[order.status].includes(to)) throw new HttpError(409, 'INVALID_TRANSITION');
    order.status = to;
    this.save();
    return order;
  }
  list(status) { return status ? this.rows.filter((o) => o.status === status) : this.rows; }
}
''',
"src/server.js": '''import { createServer as http } from 'node:http';
import { HttpError } from './orders.js';

function who(req, adminKey) {
  if (adminKey && req.headers['x-admin'] === adminKey) return { admin: true };
  if (req.headers['x-user']) return { user: String(req.headers['x-user']) };
  throw new HttpError(401, 'UNAUTHENTICATED');
}
function owned(order, actor, allowAdmin) {
  if (actor.admin) { if (!allowAdmin) throw new HttpError(403, 'FORBIDDEN'); return order; }
  if (order.user !== actor.user) throw new HttpError(403, 'FORBIDDEN');
  return order;
}
async function body(req) {
  let raw = '';
  for await (const chunk of req) raw += chunk;
  if (!raw) return {};
  try { return JSON.parse(raw); } catch { throw new HttpError(400, 'INVALID_JSON'); }
}

export function createServer(orders, adminKey) {
  return http(async (req, res) => {
    const send = (status, data) => { res.writeHead(status, { 'content-type': 'application/json' }); res.end(JSON.stringify(data)); };
    try {
      const path = new URL(req.url, 'http://x').pathname;
      const m = path.match(/^\\/orders(?:\\/(\\d+)(?:\\/(pay|ship|cancel))?)?$/);
      if (!m) throw new HttpError(404, 'NOT_FOUND');
      const [, id, action] = m;
      const actor = who(req, adminKey);
      if (!id && req.method === 'POST') {
        if (actor.admin) throw new HttpError(403, 'FORBIDDEN');
        return send(201, orders.create(actor.user, await body(req)));
      }
      if (!id && req.method === 'GET') {
        if (!actor.admin) throw new HttpError(403, 'FORBIDDEN');
        return send(200, orders.list());
      }
      if (id && !action && req.method === 'GET') return send(200, owned(orders.get(id), actor, true));
      if (id && action && req.method === 'POST') {
        if (action === 'ship') {
          if (!actor.admin) throw new HttpError(403, 'FORBIDDEN');
          return send(200, orders.move(id, 'SHIPPED'));
        }
        owned(orders.get(id), actor, action === 'cancel');
        return send(200, orders.move(id, action === 'pay' ? 'PAID' : 'CANCELLED'));
      }
      throw new HttpError(405, 'METHOD_NOT_ALLOWED');
    } catch (e) {
      if (e instanceof HttpError) return send(e.status, { code: e.code });
      send(500, { code: 'INTERNAL' });
    }
  });
}
''',
"src/main.js": '''import { Orders } from './orders.js';
import { createServer } from './server.js';

const orders = new Orders(process.env.ORDERS_FILE ?? 'orders.json');
createServer(orders, process.env.ADMIN_KEY ?? 'dev-admin').listen(Number(process.env.PORT ?? 3000));
''',
"src/cli.js": '''#!/usr/bin/env node
import { Orders } from './orders.js';

export function run(argv, orders) {
  const [cmd, ...rest] = argv;
  const flag = (name) => { const i = rest.indexOf(name); return i === -1 ? undefined : rest[i + 1]; };
  if (cmd === 'list') {
    return { code: 0, out: orders.list(flag('--status')).map((o) => `${o.id}\\t${o.status}\\t${o.user}\\t${o.total}`).join('\\n') };
  }
  if (cmd === 'export') {
    const format = flag('--format');
    if (format === 'json') return { code: 0, out: JSON.stringify(orders.list()) };
    if (format === 'csv') {
      const lines = orders.list().map((o) => [o.id, o.status, o.user, o.total].join(','));
      return { code: 0, out: ['id,status,user,total', ...lines].join('\\n') };
    }
    return { code: 2, out: 'unknown format' };
  }
  return { code: 2, out: 'usage: orders list [--status S] | export --format csv|json' };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const { code, out } = run(process.argv.slice(2), new Orders(process.env.ORDERS_FILE ?? 'orders.json'));
  console.log(out);
  process.exit(code);
}
''',
}

LEDGER = {
"Cargo.toml": '''[package]
name = "ledger"
version = "0.1.0"
edition = "2021"

[dependencies]
''',
"README.md": '''# ledger

가계부 CLI. 계좌 잔액을 `LEDGER_FILE`(기본 `ledger.tsv`)에 저장한다. 금액 단위는 원이고 정수다.

```
ledger open <계좌>                      계좌를 만든다. 이미 있으면 오류
ledger deposit <계좌> <금액>            입금
ledger withdraw <계좌> <금액>           출금. 잔액보다 많이 뺄 수 없다
ledger transfer <보내는 계좌> <받는 계좌> <금액>   이체. 잔액보다 많이 보낼 수 없고, 같은 계좌로는 보낼 수 없다
ledger balance <계좌>                   잔액 출력
ledger list                             계좌와 잔액을 이름순으로 출력
```

## 규칙

- 금액은 1 이상의 정수다. 0, 음수, 숫자가 아닌 값은 오류다.
- 없는 계좌를 쓰면 오류다.
- 어떤 명령도 잔액을 음수로 만들 수 없다.
- 오류가 나면 표준 오류에 메시지를 쓰고 종료 코드 1로 끝난다. 파일은 바뀌지 않는다.
- 계좌 이름은 영문자, 숫자, 밑줄, 하이픈만 쓴다. 1자 이상 32자 이하다.
''',
"src/lib.rs": '''use std::collections::BTreeMap;

#[derive(Debug, Default, PartialEq)]
pub struct Ledger {
    pub accounts: BTreeMap<String, u64>,
}

fn amount(raw: &str) -> Result<u64, String> {
    match raw.parse::<u64>() {
        Ok(0) | Err(_) => Err(format!("invalid amount: {raw}")),
        Ok(n) => Ok(n),
    }
}

fn valid_name(name: &str) -> bool {
    !name.is_empty() && name.len() <= 32 && name.chars().all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-')
}

impl Ledger {
    pub fn parse(text: &str) -> Result<Self, String> {
        let mut accounts = BTreeMap::new();
        for line in text.lines().filter(|l| !l.trim().is_empty()) {
            let (name, bal) = line.split_once('\\t').ok_or_else(|| format!("bad line: {line}"))?;
            accounts.insert(name.to_string(), bal.parse::<u64>().map_err(|_| format!("bad balance: {line}"))?);
        }
        Ok(Self { accounts })
    }

    pub fn dump(&self) -> String {
        self.accounts.iter().map(|(n, b)| format!("{n}\\t{b}\\n")).collect()
    }

    fn get(&mut self, name: &str) -> Result<&mut u64, String> {
        self.accounts.get_mut(name).ok_or_else(|| format!("no such account: {name}"))
    }

    pub fn open(&mut self, name: &str) -> Result<(), String> {
        if !valid_name(name) {
            return Err(format!("invalid account name: {name}"));
        }
        if self.accounts.contains_key(name) {
            return Err(format!("account exists: {name}"));
        }
        self.accounts.insert(name.to_string(), 0);
        Ok(())
    }

    pub fn deposit(&mut self, name: &str, n: u64) -> Result<(), String> {
        let bal = self.get(name)?;
        *bal = bal.checked_add(n).ok_or("balance overflow")?;
        Ok(())
    }

    pub fn withdraw(&mut self, name: &str, n: u64) -> Result<(), String> {
        let bal = self.get(name)?;
        if n > *bal {
            return Err(format!("insufficient funds: {name}"));
        }
        *bal -= n;
        Ok(())
    }

    pub fn transfer(&mut self, from: &str, to: &str, n: u64) -> Result<(), String> {
        self.get(to)?;
        let src = self.get(from)?;
        *src = src.saturating_sub(n);
        self.deposit(to, n)
    }
}

/// Runs one command. Returns the text to print.
pub fn run(args: &[String], ledger: &mut Ledger) -> Result<String, String> {
    let a: Vec<&str> = args.iter().map(String::as_str).collect();
    match a.as_slice() {
        ["open", name] => ledger.open(name).map(|_| format!("opened {name}")),
        ["deposit", name, n] => ledger.deposit(name, amount(n)?).map(|_| format!("deposited {n}")),
        ["withdraw", name, n] => ledger.withdraw(name, amount(n)?).map(|_| format!("withdrew {n}")),
        ["transfer", from, to, n] => ledger.transfer(from, to, amount(n)?).map(|_| format!("transferred {n}")),
        ["balance", name] => ledger.get(name).map(|b| b.to_string()),
        ["list"] => Ok(ledger.dump().trim_end().to_string()),
        _ => Err("usage: ledger open|deposit|withdraw|transfer|balance|list ...".to_string()),
    }
}
''',
"src/main.rs": '''use std::{env, fs, process};

use ledger::{run, Ledger};

fn main() {
    let path = env::var("LEDGER_FILE").unwrap_or_else(|_| "ledger.tsv".to_string());
    let text = fs::read_to_string(&path).unwrap_or_default();
    let args: Vec<String> = env::args().skip(1).collect();
    let result = Ledger::parse(&text).and_then(|mut ledger| {
        let out = run(&args, &mut ledger)?;
        fs::write(&path, ledger.dump()).map_err(|e| e.to_string())?;
        Ok(out)
    });
    match result {
        Ok(out) => println!("{out}"),
        Err(e) => {
            eprintln!("error: {e}");
            process::exit(1);
        }
    }
}
''',
".gitignore": "target/\n",
}

FIXTURES = {"library": LIBRARY, "orders": ORDERS, "ledger": LEDGER}


def build(root):
    for name, files in FIXTURES.items():
        d = os.path.join(root, name)
        for rel, text in files.items():
            p = os.path.join(d, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(text)
        git = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True)
        git("init", "-q"); git("add", "-A")
        git("-c", "user.name=fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "fixture")
        print(d)


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    build(sys.argv[1])
