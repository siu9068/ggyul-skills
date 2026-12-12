# 소스별 받기

모든 경로는 `ROOT` 기준이다. 받은 파일은 `docs/artifact/<slug>/pages/`에 두고, 매니페스트는
`docs/artifact/<slug>/manifest.json`이다. 매니페스트 안의 경로는 `docs/artifact/<slug>/` 기준 상대 경로다.

## 소스 판정

| URL 모양 | 소스 |
|---|---|
| `claude.ai/chat/<id>?artifact=<uuid>` | Claude 채팅 안의 아티팩트. 아래 "링크 정규화" 뒤 아티팩트로 처리 |
| `claude.ai/artifact/<id>`, `claude.ai/code/artifact/<uuid>` | Claude 아티팩트. Design 타입이면 "Claude Design 캔버스", Claude Docs 문서면 "Claude Docs" |
| `figma.com/design/<key>/...`, `figma.com/file/<key>/...`, `figma.com/proto/<key>/...` | Figma |
| 그 밖의 URL (Open Design 등) | 웹 디자인 도구 |

## 링크 정규화 (Claude)

채팅 링크를 Artifact 도구 `read`에 그대로 넣으면 도구가 "pass the artifact's own URL (https://claude.ai/artifact/...)"로
거절하면서 진짜 주소를 알려준다. 그 주소를 이후 모든 호출에 쓴다.

첫 호출은 `{action: "list", url, scope: "files"}`다. 파일 목록과 타입이 나온다. 이어서 `{action: "read", url}`을
한 번 부르면 헤더가 타입 이름, 버전(`version <...>`), 그리고 그 타입의 콘텐츠가 어디 사는지를 알려준다. 버전은
매니페스트 `source.version`이다. 헤더에 Claude Docs 문서라고 나오면 "Claude Docs" 절로 간다.

## Claude Design 캔버스

콘텐츠는 `project/` 아래에만 있다. `artifact-type/`, `index.html`, `SKILL.md`는 타입의 파일이라 받지 않는다.

1. `project/` 아래 파일 경로를 전부 모아 `{action: "read", url, paths: [...]}`로 받는다. 한 호출에 256개까지다.
   더 많으면 나눠 부른다. `out_dir`는 주지 않는다. 기본 폴더에 저장하면 승인 없이 되고, 결과가 저장 위치를 알려준다.
   작은 파일 몇 개는 본문이 결과에 그대로 찍힌다. 피할 방법이 없으니 읽고 넘어간다.
   `source.version`은 이 호출(파일을 실제로 받은 호출)이 알려준 버전이다. `list`가 알려준 버전과 다를 수 있다.
2. 저장된 `.dc.html`을 `docs/artifact/<slug>/pages/`로, `project/canvas.json`을 `docs/artifact/<slug>/canvas.json`으로
   복사한다. `project/ds/<폴더>/tokens.json`이 있으면 `pages/ds-<폴더>-tokens.json`으로 두고 `design_refs`에 넣는다.
   없는 캔버스가 흔하다. 그때 토큰은 토큰이나 컬러를 다루는 보드 안에 있다.
3. `canvas.json`이 지도다. `boards`의 키가 페이지 id(확장자 `.dc.html`을 뗀 이름), `title`이 제목, `order`가 앞뒤
   순서다. `page`는 `pages[].id`를 가리키고 (`"page-11"`), 이름은 그 `pages[].name`이다. `page`가 없는 보드는 첫 페이지에
   속한다. 섹션 제목은 두 모양으로 온다: `notes`의 `kind: "title1"`, 또는 폭이 넓고 높이가 100px 안쪽인 띠 보드. 띠 보드는
   kind `other`로 두고, 각 보드의 `group`은 같은 페이지에서 바로 위(y가 작은 쪽)의 가장 가까운 섹션 제목으로 정한다.
   문서에 없는 키(`attachments` 등)는 건너뛴다.
4. `notes` 가운데 `kind`가 없는 스티키 노트의 `text`는 요구사항 후보다. 파일이 아니라 추출에서 빠지기 쉬우니, 전부
   `pages/canvas-notes.md`에 페이지 이름과 함께 모으고 id `canvas-notes`, kind `product`인 페이지 레코드로 넣는다.
5. `.dc.html`의 화면 내용은 `<x-dc>` 안의 마크업과 `data-dc-script` 스크립트다. 글자는 마크업에 그대로 있고, 색, 크기, 간격은 inline
   `style`에 정확한 값으로 있다. `data-props`의 `default`는 변형(tweak)의 기본값이다. `<dc-import>`는 다른 보드를
   가져오는 것이라 그 보드도 같은 화면의 일부다. `support.js`는 배포 파일에 없어서 `.dc.html`을 로컬에서 렌더할 수 없다.
   Design 소스의 `render`는 null로 두고, 추출은 마크업과 스크립트로 한다.

## 다른 타입의 Claude 아티팩트

`read` 헤더가 말하는 콘텐츠 파일만 받는다 (Slides면 슬라이드 데이터, 일반 페이지면 `index.html`과 그 옆 파일).
타입이 없는 일반 페이지는 `index.html` 하나가 여러 화면을 담는 경우가 많다. 그럴 때 페이지 레코드는 파일 하나지만,
추출 서브에이전트가 화면 단위로 나눠 적는다.

## Claude Docs

Claude Docs MCP 도구로 읽는다. 첫 docs 호출 전에 `guide(items: ["topic.index"])`를 부른다. 탭이 있으면 탭 하나가
페이지 하나다. 본문을 `pages/<탭 id>.md`로 저장한다.

## Figma

토큰: 셸 환경변수 `FIGMA_TOKEN`만 쓴다. `ROOT/.env`에 넣게 하지 않는다. 그 파일이 먼저 생기면 project-setup이
`.env.example`에서 `.env`를 만드는 단계를 건너뛰어 `DB_*`가 빠진다. 없으면 받기를 시작하지 않고 끝낸다:
`INGEST BLOCKED: FIGMA_TOKEN이 없다. figma.com > Settings > Security > Personal access tokens에서 읽기 전용 File content,
File metadata 권한으로 만들어 셸에 export해라.` 토큰 값은 어디에도 출력하거나 저장하지 않는다.

```bash
H="X-Figma-Token: $FIGMA_TOKEN"
curl -sfH "$H" "https://api.figma.com/v1/files/<key>?depth=2" -o docs/artifact/<slug>/raw-file.json
```

- `document.children`이 Figma 페이지, 그 `children` 중 `FRAME`, `SECTION`, `COMPONENT_SET`이 페이지 레코드다.
  URL에 `node-id=1-2`가 있으면 그 노드 아래만 받는다 (API에는 `1:2`로 넘긴다). `version`이 `source.version`이다.
- 상세: `/v1/files/<key>/nodes?ids=<id,...>`를 20개씩 불러 `pages/<id>.json`으로 저장한다.
- 렌더: `/v1/images/<key>?ids=<id,...>&format=png&scale=2`를 10개씩 부르고, 돌려받은 URL을 `pages/<id>.png`로
  내려받는다. 12개를 넘기면 시간 초과가 난다.
- 토큰 후보: `/v1/files/<key>/styles`. 변수(`/v1/files/<key>/variables/local`)는 Enterprise 전용이라
  `403 REQUIRES_ENTERPRISE`는 실패가 아니다. 스타일만으로 간다.
- `429`면 1분 쉬고 그 묶음만 다시 부른다. `403`이면 권한 문제라 `INGEST BLOCKED`로 끝낸다.

Figma의 프레임 안 텍스트 노드는 화면 글자다. 프레임 밖, 스트립 아래에 놓인 텍스트는 그 위 화면에 대한 메모다.
메모는 요구사항 후보로 다룬다.

## 웹 디자인 도구 (Open Design 등)

순서대로 시도하고, 처음 되는 것을 쓴다.

1. 도구가 내보내기(HTML, zip, JSON)를 주면 그것. 사용자가 파일을 함께 줬으면 그 파일.
2. 공개 API나 공유 링크의 JSON이 있으면 그것. 문서에 있는 엔드포인트만 쓰고 추측하지 않는다.
3. 브라우저 렌더. `ego-browser` 스킬로 연다 (먼저 `ego-browser skill`을 돌리고 그 출력을 따른다). 로그인된 세션을
   그대로 쓴다. 페이지 목록이나 내비게이션에서 페이지를 모두 찾고, 페이지마다 `document.documentElement.outerHTML`을
   `pages/<id>.html`로, 스크린샷을 `pages/<id>.png`로 저장한다. 로그인이 필요한데 세션이 없으면
   `INGEST BLOCKED: <도구> 로그인 필요`로 끝낸다.

어느 경로로 받았는지를 매니페스트 `source.kind`에 `web:<export|api|render>`로 적는다.

## 매니페스트 형식

```json
{
  "slug": "party-picker",
  "source": {"kind": "claude-design", "url": "https://claude.ai/artifact/...", "title": "...", "version": "...", "fetched_at": "2026-11-07T10:00:00Z"},
  "pages": [
    {"id": "F08_RandomPick", "file": "pages/F08_RandomPick.dc.html", "render": null, "title": "랜덤 뽑기", "group": "Flows", "kind": "screen", "superseded_by": [], "bytes": 18541}
  ],
  "design_refs": ["pages/DS02_Color.dc.html", "pages/F00_Tokens.dc.html"],
  "platforms": {
    "backend": {"value": true, "evidence": "PRD: 랭킹은 그룹 간 공유된다"},
    "web": {"value": false, "evidence": "..."},
    "android": {"value": true, "evidence": "..."},
    "ios": {"value": true, "evidence": "..."},
    "macos": {"value": null, "evidence": null}
  },
  "app": {"name": "...", "evidence": "..."}
}
```

`design_refs`는 kind가 `design-system`인 페이지의 파일이고, 렌더 PNG가 있으면 그것도 넣는다. 소스와 무관하게 같은 규칙이다.
받기 단계에서는 `platforms`와 `app`을 비워 둔다. 병합 서브에이전트가 추출 결과를 근거로 채운다. `kind`는 SKILL.md
2절의 값 하나다. `superseded`인 페이지는 `superseded_by`에 대체한 페이지 id 목록을 적는다. 하나로 정해지지 않으면 빈 목록이다.
