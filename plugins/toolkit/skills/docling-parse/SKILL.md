---
name: docling-parse
description: >-
  Parses documents into Markdown so that no body text, table cell or picture number is lost: body text
  and tables through docling, the numbers printed inside figures, charts and photos through the latest
  Sonnet (차트 데이터 라벨, 사진 속 계기판 숫자, 영수증 금액), and a Sonnet proofreading pass that fixes
  scan OCR slips, missed headings and multi-column reading order against the page image. Installs
  docling once on first use. Use whenever the user wants a PDF, DOCX, PPTX, XLSX, HTML, scanned page or
  photo turned into Markdown, text or extracted tables, especially when it holds charts, photos or scans
  whose numbers must be exact: "문서 파싱해줘", "PDF를 마크다운으로 바꿔줘", "보고서에서 표랑 그래프
  숫자까지 뽑아줘", "docling으로 변환", "스캔본에서 데이터 추출", "parse this report", "convert this PDF
  to markdown". Reading a PDF directly loses table structure and the values drawn inside charts and
  photos; this skill recovers both. Not for creating or editing PDF/DOCX/PPTX/XLSX files, filling forms,
  or a quick summary with no extraction.
---

# docling-parse

문서를 Markdown으로 바꾸되 본문과 표의 글자, 그림 속 숫자를 하나도 잃지 않는 것이 목표다. 그림 안의
숫자 아닌 글(로고 글자, 가게 이름)은 범위 밖이고, 숫자에 라벨과 단위를 붙이는 데에만 쓴다. 역할은
셋으로 나뉜다.

- **docling이 원천이다.** 본문과 표는 docling이 뽑는다. 레이아웃 분석과 표 구조 복원(TableFormer)이
  강하고, 디지털 PDF의 본문은 텍스트 레이어에서 오니 글자가 정확하다.
- **그림 속 숫자는 Sonnet이 읽는다.** docling은 그림을 이미지로만 남기고 그 안의 글자는 Markdown에 내지
  않는다. 차트 데이터 라벨, 계기판 수치, 영수증 금액이 여기서 사라진다.
- **Sonnet이 페이지를 교정한다.** 스캔본 OCR은 콤마, 소수점, 통화 기호를 자주 놓치고, docling은 소제목을
  일반 문단으로 내거나 다단 페이지의 읽는 순서를 틀리기도 한다. 교정 에이전트가 페이지 이미지와 docling
  결과를 대조해 틀린 곳만 짚고, 스크립트가 그 수정을 페이지 안 정확히 한 곳에만 적용한다. 글을 새로 쓰지
  않으므로 docling의 정확한 텍스트는 그대로 남는다.

그림 숫자와 교정한 숫자는 한 번 더 확인한다. 그림 판독값은 같은 그림을 OCR로 따로 읽은 결과에 대조한다.
숫자와 단위에 근거가 없거나, 천 단위 콤마가 깨졌거나(`12,40`), 값이 자기 라벨보다 다른 항목의 라벨에 더
가까이 찍혀 있으면(짝 엇갈림) Sonnet이 그 그림을 다시 본다. 페이지 교정 중 숫자를 바꾸거나 넣는 수정(콤마
하나라도)은 Sonnet이 이미지로 다시 읽어 확인한다. 재확인을 거친 항목만 확정되고, 재확인 때 새로 생긴 값은
다시 같은 검사를 받는다. 교정이 손대지 않은 스캔 본문 숫자는 교정 에이전트가 이미지와 한 번 대조한 것이다.

아래 명령의 `<skill>`은 이 SKILL.md가 있는 디렉터리(스킬을 불러올 때 알려 주는 Base directory)이고,
`<python>`은 1단계가 출력한 경로다. Bash 호출마다 셸이 새로 뜨면 변수가 남지 않으니 매번 절대 경로를
그대로 적는다.

결과 파일은 손으로 고치지 않는다. merge가 매번 원본에서 다시 만들기 때문에 손댄 내용은 사라지고, 무엇이
docling이고 무엇이 Sonnet인지도 흐려진다. 메인 세션은 그림이나 페이지 이미지를 직접 열지 않는다. 판독과
교정은 Sonnet 에이전트의 몫이고, 그림으로 메인 컨텍스트를 채울 이유도 없다.

사용자가 틀린 곳을 짚으면 그 그림의 `numbers/NNN.json`이나 그 페이지의 `fixes/NNN.json`을 지우고 merge부터
다시 돌린다. 지운 항목이 "결과 없음"으로 잡혀 4단계 재확인으로 넘어간다. 사용자가 알려 준 정답이나
설명(무엇을 찍은 사진인지, 단위가 무엇인지)은 지우기 전에 `pictures.json`의 그 그림 `context` 끝에 덧붙인다.
판독 프롬프트의 "그림 주변 글"로 들어간다. 사용자가 사진 설명을 처음부터 줬다면 2단계 직후 같은 방법으로
넣어 둔다. extract를 다시 돌리면 `pictures.json`이 새로 쓰이니 그 뒤에 다시 넣는다. 사람이 손대는 파일은
`pictures.json`의 `context`와, 지우는 것으로 재판독을 요청하는 `numbers/`, `fixes/`뿐이다.

## 1. docling 준비

```bash
bash <skill>/scripts/ensure_docling.sh
```

docling을 쓸 수 있는 Python 경로를 출력한다. PATH의 `python3`에 쓸 만한 docling이 있으면 그걸 쓰고,
없으면 `~/.cache/docling-parse/venv`에 설치한다(`DOCLING_PARSE_VENV`로 위치를 바꿀 수 있다). uv가 있으면
Python 3.12로 만들고, macOS에서는 한글을 잘 읽는 Apple Vision OCR(`docling[ocrmac]`)까지 함께 깐다.
두 번째 실행부터는 바로 끝난다. 첫 설치는 몇 분 걸릴 수 있으니 Bash 타임아웃을 `600000`으로 준다.
설치가 일어나면 stderr에 `installing into ...`가 찍힌다. 그때 사용자에게 처음 한 번 설치했다고 알린다.

## 2. docling 변환

파일마다 한 번씩 돌린다.

```bash
<python> <skill>/scripts/parse.py extract <입력 파일> [--out <출력 폴더>]
```

`--out`을 생략하면 입력 파일 옆에 `<파일이름>_parsed/`를 만든다. 첫 변환은 모델을 내려받느라 1분쯤 더
걸리니 타임아웃을 `600000`으로 준다. 같은 폴더로 다시 돌리면 이전 판독과 교정은 지워진다.

| 출력 | 내용 |
|---|---|
| `docling.md` | docling의 Markdown. 그림 자리마다 `![Image](pictures/NNN.png)` 링크가 있다 |
| `pictures/NNN.png` | 잘라 낸 그림 |
| `pages/NNN.png`, `pages/NNN.md` | 페이지 이미지와 그 페이지의 docling Markdown. PDF와 이미지 입력에만 있다 |
| `pictures.json` | 그림 목록(`id`, `page`, `caption`, `context`, `skip`, OCR 대조용 값)과 교정할 페이지 목록 |

`skip` 줄로 나오는 그림은 판독하지 않는다. `too small`은 아이콘이나 글머리표다. `no image data`는
docling이 이미지를 받지 못한 경우로, EMF/WMF 그림과 HTML의 원격 이미지가 해당한다. PPTX의 네이티브
차트도 여기에 걸리지만 그 데이터는 docling이 표로 살려 내므로 잃는 것이 없다. HTML은 로컬 이미지만
가져오고 원격 이미지는 받지 않는다.

입력이 사진 한 장(JPG/PNG)이면 docling은 그것을 그림으로 잡지 않는다. 페이지 대부분을 덮는 그림은
버리기 때문이다. 그러면 계기판, 가격표, 영수증의 숫자가 라벨 없이 OCR 글로만 남는다. 그래서 extract는
이미지 입력에서 그림이 하나도 잡히지 않았고 흰 바탕이 80% 미만이면(종이 스캔이 아니라 사진이면) 이미지
전체를 그림 `001`로 판독에 넘긴다. 그 사진의 OCR 글도 버리지 않고 본문으로 남겨 교정까지 거친다. 흰 종이를
스캔한 페이지는 이 규칙에 걸리지 않는다. DOCX와 HTML은 쪽 개념이 없어 `page`가 비고,
PPTX는 슬라이드 번호가 `page`다.

## 3. Sonnet 판독과 교정

```bash
<python> <skill>/scripts/parse.py prompts <출력 폴더> [<출력 폴더> ...]
```

출력 폴더를 모두 넘기면 문서를 가리지 않고 그림 5개, 페이지 5장씩 묶어 프롬프트 파일을 만들고 그
경로를 한 줄에 하나씩 출력한다. `read-N.md`는 그림 판독, `proof-N.md`는 페이지 교정이다. 프롬프트
파일은 첫 번째 출력 폴더의 `prompts/`에 모이고, 에이전트가 결과를 쓸 `numbers/`와 `fixes/` 폴더도 이때
만들어진다. 문구는 [references/prompts.md](references/prompts.md)에 있고, 스크립트가 채우니 손으로
채우지 않는다.

경로마다 Agent를 하나씩 `model: "sonnet"`으로 띄운다. 프롬프트는 다음 한 줄이다.

> `<경로>` 파일을 Read로 열어 그 지시를 그대로 수행해라.

전부 한 메시지에 담아 병렬로 보낸다(한 메시지에 8개까지, 넘으면 다음 메시지). 4단계는 모든 에이전트가
끝나야 할 수 있으니 백그라운드로 돌리지 말고 결과를 기다린다. `nothing to do`가 나오면 이 단계를 건너뛴다.

## 4. 합치기와 재확인

```bash
<python> <skill>/scripts/parse.py merge <출력 폴더>
```

출력 폴더마다 돌린다. merge는 페이지별 docling Markdown에 그 페이지의 교정(`fixes/`)을 적용해 이어
붙이고, 그림 링크 아래(캡션이 바로 붙어 있으면 캡션 아래)에 숫자 표(항목, 값, 단위)를 넣어
`<출력 폴더>/<파일이름>.md`를 쓴다. 캡션은 `그림 1.`, `[그림 1]`, `Figure 1`, `표 1`처럼 번호로 시작하는
줄을 말한다. 매번 원본에서 새로 만들기 때문에 다시 돌려도 결과가 겹치지 않는다.

종료 코드가 3이면 다시 볼 것이 있다는 뜻이다. 결과 파일이 없는 그림이나 페이지, OCR과 어긋난 그림
판독값이나 단위, 페이지 안 한 곳으로 정해지지 않아 적용하지 못한 교정, 숫자를 바꿔 확인이 필요한 교정이
여기에 해당한다. 이 항목은 결과 파일 끝의 `## 파싱 확인 필요` 절에도 적힌다. 이때 아래를 돌린다. 출력
폴더마다 최대 두 번까지 돌린다. 재확인에서 새로 나온 값도 같은 검사를 받기 때문에 두 번째가 필요할 수 있다.

```bash
<python> <skill>/scripts/parse.py prompts <출력 폴더> [...] --recheck
```

`recheck-N.md`(그림)와 `reproof-N.md`(페이지)가 나오면 3단계와 같은 방식으로 에이전트를 돌린 뒤 merge를
다시 한다. 재확인 에이전트가 남긴 `verified`는 앞선 merge에서 표시된 항목에만 인정된다. 두 번 돌린 뒤에도
`## 파싱 확인 필요`가 남으면 그 항목을 보고에 적는다.

## 5. 보고

파일마다 짧게 알린다.

- 결과 Markdown 경로
- 페이지 수(DOCX와 HTML은 쪽 정보 없음, PPTX는 슬라이드 수), 표 수
- 판독한 그림 수와 그중 숫자가 나온 그림 수, 건너뛴 그림 수와 사유
- 교정 적용 건수(merge 출력의 `page_fixes`)
- 재확인 뒤에도 남은 항목이 있으면 그 그림이나 페이지와 이유

결과는 파일에 있으니 숫자 표나 본문을 채팅에 다시 옮겨 적지 않는다. 사용자가 채팅으로 보여 달라고 하면
그때 보여 준다.
