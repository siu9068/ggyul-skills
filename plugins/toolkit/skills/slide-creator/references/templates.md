# 템플릿 목록

템플릿은 `assets/templates/slides/`에 있다. 한 파일이 슬라이드 한 장이고, 파일 첫 줄 주석에 용도와
한계를 적어 두었다. 덱을 만들 때는 필요한 파일을 덱의 `slides/`로 복사하고 문구만 바꾼다.
구조(클래스와 요소 순서)는 그대로 두는 것이 일관성의 핵심이다.

전체 모양은 템플릿 갤러리로 본다.

```bash
python3 scripts/build_deck.py assets/templates --out /tmp/slide-templates.html
```

## 고르는 법

슬라이드마다 "이 장이 청중에게 남길 것 하나"를 먼저 정하고, 그것을 가장 적은 글로 보여 주는 형식을 고른다.

| 남길 것 | 템플릿 |
|---|---|
| 발표 주제와 발표자 | 01 cover |
| 전체 순서 | 02 agenda |
| 큰 장이 바뀜 | 03 section |
| 결론 하나와 근거 몇 줄 | 04 text |
| 두 대상 비교(현재와 변경안, A안과 B안) | 05 two-column |
| 여러 항목의 같은 속성(담당, 일정, 상태) | 06 table |
| 숫자 2~4개 | 07 kpi |
| 수량 비교 | 08 chart-bar |
| 시간에 따른 추이 | 09 chart-line |
| 분기 없는 절차 3~5단계 | 10 process |
| 조건 분기, 반려처럼 되돌아가는 흐름 | 11 flowchart |
| 시스템 구성, 데이터 흐름(모식도) | 12 architecture |
| 시점별 일정 | 13 timeline |
| 두 기준으로 나눈 분류 | 14 matrix |
| 조직, 계층 | 15 org |
| 층으로 쌓인 구성 | 16 layers |
| 이미지(제품 화면, 사진)가 설명의 중심 | 17 image-text |
| 녹화한 시연 | 20 video |
| 꼭 남길 결정이나 결론 한 문장 | 18 statement |
| 대면 발표의 끝 인사(감사합니다), 연락처 | 19 closing |

목록 형식(04)이 네 장 넘게 이어지면 그중 일부를 표, 비교, 다이어그램으로 바꿀 수 있는지 본다.

짧은 덱(8장 이하)에는 목차(02)와 간지(03)를 넣지 않는다. 사람이 앞에 서서 발표하는 덱은 마무리(19, 감사합니다)로 끝내고, 문서로 돌려 읽는 덱은 마무리 없이 끝낸다.
마무리 바로 앞 장은 이렇게 고른다. 사내 보고를 결정 요청으로 끝낼 때는 번호 목록(04, `list--num`), 계획을 알리며 끝낼 때는 한 문장(18)으로 끝낸다.
예산이나 인력을 늘리는 계획을 경영진에게 올리면 사용자가 "계획"이라고만 했어도 결정 요청으로 끝낸다. 정보 공유나 교육이면 한 문장이나 마지막 본문 장으로 끝낸다. 비교할 항목이 3개 이하인 수량은 08의 스펙을 `"type": "hbar"`(가로 막대)로 바꾸거나 핵심 수치(07)로 보여 주는 편이 낫다.

## 템플릿별 규칙

| 파일 | 핵심 클래스 | 한계와 변형 |
|---|---|---|
| 01-cover | `slide--cover`, `cover__org`, `cover__main`, `display`, `cover__sub`, `cover__meta`, `cover__media` | 제목 두 줄, 메타 3개 안팎. 모르는 메타는 줄째 지운다. 이미지가 있으면 `figure.cover__media.media` 안에 `img`, 없으면 글자만. 회사 로고는 `cover__org` 안에 `img` |
| 02-agenda | `agenda`, `agenda__no`, `agenda__page` | 3~6개. 간지 앞에 반복할 때 `is-current`, `is-past` |
| 03-section | `slide--section`, `section__no`, `display`, `lead`, `section__media` | 설명 한 문장. 9장 이상 덱에서만 |
| 04-text | `slide__head`, `title`, `lead`, `list` | 6개 이하. 순서가 있으면 `list--num`. 강조 문단은 `callout` |
| 05-two-column | `cols`, `col col--rule`, `col--hl`, `heading` | 2열 기본. `col--hl`은 권하는 쪽이 있을 때만. `cols--wide-left`, `cols--wide-right`로 3:2. 3열(`cols--3`)은 항목이 짧을 때만 |
| 06-table | `table`, `num`, `is-accent`, `is-caution`, `tr.is-hl`, `tr.is-total` | 5행까지. 6~8행은 `table--compact`, 더 많으면 나눈다. 첫 열은 항목 이름, 숫자 열은 오른쪽에 모은다. 숫자 열은 `th`와 `td` 모두 `class="num"`. 합계 행은 `tr.is-total`. 출처를 받았으면 표 아래 `p.source`. 한 열이라도 값이 모두 자리 표시가 되면 그 열은 빼고 문장으로 쓴다 |
| 07-kpi | `kpis`, `kpis--2`, `kpis--4`, `kpi`, `kpi--hl`, `kpi__value`, `kpi__unit`, `kpi__label`, `kpi__note` | 실제 수치만. 측정값이면 `source`에 출처, 정책이나 설정값이면 근거 문서. 모션을 빼면 `<p class="kpi__value">128<span class="kpi__unit">곳</span></p>` |
| 08-chart-bar | `figure`, `<svg data-chart>`, `source` | 스펙은 diagrams.md. 제목 아래 lead가 있으면 높이 460, 없으면 560 |
| 09-chart-line | 위와 같음 | 계열 3개까지 |
| 10-process | `process`, `process__step`, `process__no`, `process__title`, `process__desc`, `is-hl` | 3~5단계. 설명은 두 줄 안쪽 |
| 11-flowchart | `figure`, `<svg data-diagram>`, `step-captions`, `step-captions__start` | 한 행 노드 4~5개. 결정 노드 라벨은 짧게(두 줄까지 들어간다). 클릭할 때마다 노드가 나타나고 캡션이 그 단계 설명으로 바뀐다. 캡션의 `data-build` 번호는 스펙의 `build` 번호와 맞춘다 |
| 12-architecture | `figure`, `<svg data-diagram>`, 스펙에 `groups` | 영역 3개 안팎. 간선마다 무엇이 흐르는지 라벨. 요청과 응답이 오가면 둘 다 |
| 13-timeline | `timeline`, `tl-item`, `tl-date`, `tl-dot`, `tl-title`, `tl-desc`, `is-done`, `is-current` | 4~6개 시점. 제목 한 줄 8자 안팎, 길면 `<br>`. `tl-desc`는 자료가 없으면 뺀다. 상태 클래스(`is-done`, `is-current`)는 진행 상황을 보고할 때만 쓴다. 앞으로의 일정에서 핵심 시점은 `is-hl`. 날짜를 모르면 요일이나 주차를 그대로 쓴다 |
| 14-matrix | `matrix`, `matrix__y`, `matrix__grid`, `mx-cell`, `matrix__x`, `is-hl` | 칸마다 항목 3개 이하 |
| 15-org | `figure`, `<svg data-diagram>` | 간선은 `"route": "v"`. 라벨이 짧으면 한 줄 6개까지. 강조할 조직이 없으면 `accent`를 지운다 |
| 16-layers | `layers`, `layer`, `layer__name`, `layer__items`, `layer__item`, `is-hl` | 4~5층 |
| 17-image-text | `slide--media-right` 또는 `slide--media-left`, `slide__media`, `media--contain` | 쓸 이미지가 있을 때만(design-system.md "이미지, 로고, 영상"). 없으면 04나 05. 항목 4개 안팎의 짧은 04, 05 장이 오른쪽 절반을 비우고 그 장을 보여 주는 실제 화면이 있으면 이 템플릿으로 바꾼다. 이미지 면은 `panel.py`로 만든다. 로고 한 장을 그대로 넣을 때는 `media--contain` |
| 20-video | `video`, `<video controls preload="metadata" playsinline>` | 영상은 덱의 `videos/`에. 제목은 "시연 1. 장소 비교표 만들기"처럼 번호와 하는 일을 명사형으로, lead는 무엇을 시켰고 무엇이 나왔는지. 시킨 문장과 실제 걸린 시간은 노트 |
| 18-statement | `slide--statement`, `statement`, `source`, `slide--accent` | 한 문장, 꼬리말 없음. `source`는 근거 문서나 회의가 있을 때만. 파랑 바탕(`slide--accent`)은 덱에서 가장 중요한 한 문장에 한 번만 더한다 |
| 19-closing | `slide--closing` 외에는 표지와 같음 | 로고, `감사합니다`, 덱 제목(부제), 메타 줄에 소속과 발표자 이름, 역할(받았으면 연락처). 이미지와 사이트 주소는 넣지 않는다. 결정 요청 장이나 18 뒤에 둔다 |

## 공통 골격

본문 슬라이드는 모두 같은 골격이다.

```html
<section class="slide">
  <header class="slide__head">
    <h2 class="title">제목</h2>
    <p class="lead">이 장의 결론 한 문장</p>
  </header>
  <div class="slide__body">
    ...템플릿 본문...
  </div>
  <aside class="notes">발표자 노트. 발표 중 P 키 발표자 창이나 N 키로 본다.</aside>
</section>
```

- 파일 하나에 `<section class="slide">` 하나. 파일 이름 순서가 슬라이드 순서다(`01-`, `02-`...).
- `lead`는 선택이다. 핵심 수치(07)와 매트릭스(14)처럼 본문이 결론을 말하는 장에서는 뺀다.
- 본문은 제목 아래 공간의 가운데에 놓인다. 위에 붙여야 하면 `slide__body--top`, 아래면 `slide__body--end`.
- `<style>`, `<script>`, `style="color:..."` 같은 꾸밈은 빌드가 막는다. 허용되는 인라인 style은
  폭과 배치(`width`, `grid-column`, `text-align` 등)와 `--i` 같은 변수뿐이다.
- 표의 열 너비는 첫 행 `<th style="width:46%">`처럼 준다. 숫자 열 예:
  `<th class="num" style="width:20%">평균 처리 시간(분)</th>` 아래 `<td class="num">42</td>`, 합계는 `<tr class="is-total">`.
- 강조 문단: `<div class="callout"><p>11월부터 모든 신규 계약에 개정 약관을 적용합니다.</p></div>`. 한 장에 하나.
- 로고 줄: `<div class="icons"><img src="images/icons/gmail.svg" alt="Gmail"><img ...></div>`. 표 칸, 목록 항목, 2단 열 안에서
  글 앞에 둔다. 작은 크기는 `icons icons--sm`. 표 머리는 `<span class="icons"><img ... alt="">제품명</span>`.
- 등장 모션은 템플릿에 붙어 있는 그대로 둔다(motion.md). 템플릿 없이 만든 장에도 맞는 모션 하나를 붙인다.
