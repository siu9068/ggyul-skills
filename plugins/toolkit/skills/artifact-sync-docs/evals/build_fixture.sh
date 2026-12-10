#!/usr/bin/env bash
# 동작 eval 픽스처: 화면 2개, API 3개짜리 작은 앱과 가짜 URL로 연결된 빈 문서 캔버스.
# usage: build_fixture.sh <빈 디렉터리>
set -euo pipefail
BOX="$1"; mkdir -p "$BOX" && cd "$BOX" && git init -q
mkdir -p server web/src/pages .artifact docs/artifacts/demo-docs/project .github/workflows
cat > package.json <<'J'
{"name": "lab-notes", "version": "0.3.0", "dependencies": {"express": "4.19.2", "pg": "8.11.5", "react": "18.3.1"}}
J
cat > server/roles.js <<'J'
module.exports = { ADMIN: 'admin', RESEARCHER: 'researcher' };
J
cat > server/app.js <<'J'
const express = require('express'); const { ADMIN } = require('./roles');
const app = express(); app.use(express.json());
const auth = (req, res, next) => req.headers.authorization ? next() : res.status(401).json({ code: 'AUTH_REQUIRED', message: '로그인이 필요합니다' });
const only = role => (req, res, next) => req.user?.role === role ? next() : res.status(403).json({ code: 'FORBIDDEN', message: '권한이 없습니다' });
app.post('/api/login', (req, res) => req.body.email ? res.json({ token: 't' }) : res.status(400).json({ code: 'EMAIL_REQUIRED', message: '이메일을 입력하세요' }));
app.get('/api/notes', auth, (req, res) => res.json({ items: [] }));
app.post('/api/notes', auth, (req, res) => (req.body.title || '').length > 80 ? res.status(400).json({ code: 'TITLE_TOO_LONG', message: '제목은 80자 이하입니다' }) : res.status(201).json({ id: 1 }));
app.delete('/api/notes/:id', auth, only(ADMIN), (req, res) => res.status(204).end());
module.exports = app;
J
cat > server/schema.sql <<'J'
CREATE TABLE users (id serial PRIMARY KEY, email text UNIQUE NOT NULL, role text NOT NULL DEFAULT 'researcher');
CREATE TABLE notes (id serial PRIMARY KEY, title varchar(80) NOT NULL, body text, author_id int REFERENCES users(id), deleted_at timestamptz);
CREATE TABLE audit_log (id serial PRIMARY KEY, actor_id int REFERENCES users(id), action text NOT NULL, target text, at timestamptz DEFAULT now());
J
cat > web/src/routes.jsx <<'J'
export const routes = [{ path: '/login', page: 'LoginPage' }, { path: '/notes', page: 'NotesPage' }];
J
cat > web/src/pages/LoginPage.jsx <<'J'
export default function LoginPage() { return <form><input name="email" required /><input name="password" type="password" required /><button>로그인</button></form>; }
J
cat > web/src/pages/NotesPage.jsx <<'J'
export default function NotesPage({ user, notes }) {
  return <main><h1>노트</h1><input placeholder="제목 (80자 이하)" maxLength={80} /><button>등록</button>
    <table>{notes.map(n => <tr key={n.id}><td>{n.title}</td>{user.role === 'admin' && <td><button>삭제</button></td>}</tr>)}</table></main>;
}
J
cat > web/src/theme.css <<'J'
:root { --primary: #2456a6; --text: #1c1c1c; --radius: 6px; --gap: 12px; font-family: Pretendard, sans-serif; }
J
printf 'name: ci\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: npm ci && npm test\n' > .github/workflows/ci.yml
printf 'DATABASE_URL=\nJWT_SECRET=\n' > .env.example
cat > .artifact/manifest.json <<'J'
{"version": 1, "artifacts": [{"id": "demo-docs", "url": "https://claude.ai/artifact/EvalFakeDocs01", "title": "lab-notes 프로젝트 문서",
 "dir": "docs/artifacts/demo-docs", "baseline": {"synced_at": null, "files": {}}}]}
J
printf '# lab-notes\n' > CLAUDE.md
git add -A && git -c user.email=e@x -c user.name=eval commit -qm seed
echo "$BOX"
