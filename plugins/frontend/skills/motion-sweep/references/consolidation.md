# 수렴 패턴 — 흩어진 모션을 하나로

> 이 파일은 **고쳐야 할 코드를 원문 그대로 인용**한다. `scan-motion.py` 를 이 문서에 돌리면
> 중복 keyframe 과 비합성 속성 애니메이션이 잡히는데, 전부 "전 —" 으로 표시된 안티 예제다.
> 이 파일은 항상 dirty 로 스캔된다.

중복 제거는 기계적으로 보이지만 실제로는 **미묘하게 다른 두 구현을 합칠 때 한쪽이 조용히 바뀐다.**
그 변화가 의도된 것인지 사고인지 구분하는 게 이 문서의 목적이다.

## 원칙 — 합치기 전에 차이를 먼저 적는다

두 구현이 "사실상 같다" 고 판단했으면, 합치기 전에 **다른 점을 전부 나열해라.**

```
modal-a: 240ms ease-out, translateY(8px), 백드롭 페이드 있음
modal-b: 300ms ease,     scale(.96),      백드롭 페이드 없음
→ 표준: 240ms(--duration-base) --ease-out, scale(.96), 백드롭 페이드 있음
→ 바뀌는 것: modal-b 가 60ms 빨라지고 백드롭이 생김. modal-a 는 translateY 를 잃음
```

"바뀌는 것" 줄을 못 쓰겠으면 아직 두 구현을 충분히 안 읽은 것이다. 이 줄이 나중에 "왜 이 모달이
달라졌지" 라는 질문에 답한다.

**한쪽이 의도적으로 다른 경우가 있다.** 삭제 확인 모달이 일부러 느리게 열린다면 그건 중복이 아니라
의도다. 지우기 전에 왜 다른지 한 번은 의심해라 — 코드 주석이나 커밋 메시지에 답이 있을 때가 많다.

---

## 패턴 1 — 하드코딩 값을 토큰으로

가장 안전하고 이득이 큰 수렴. 시각적 결과가 거의 안 바뀐다.

```
0.2s / 200ms / duration-200  → --duration-fast (150ms)
0.3s / 300ms / duration-300  → --duration-base (240ms)
```

**정확히 같은 값이 아니면 시각적으로 바뀐다.** 200ms 를 150ms 로 당기는 건 대체로 개선이지만
변화이긴 하다. 스케일에 없는 값이 많으면 두 가지 선택지가 있다.

- 가까운 토큰으로 반올림한다 (권장). 5단 스케일에 붙는 게 목적이다.
- 그 값이 정말 많이 쓰이면 토큰으로 승격할지 `motion-tokens` 에 되묻는다.

`ease` 는 CSS 기본값이 `ease` 라 무심코 쓰인 경우가 대부분이다. 진입이면 `--ease-out`,
퇴장이면 `--ease-in` 으로 바꾸는 것이 거의 항상 개선이다.

### 찾는 법

```bash
grep -rnE '(transition|animation)[^;]*[0-9]+(ms|s)' src/ --include='*.css' --include='*.tsx'
grep -rnE 'duration-\[?[0-9]+' src/    # Tailwind 임의값 · 유틸리티
```

## 패턴 2 — 중복 keyframe 을 하나로

같은 동작의 `@keyframes` 가 이름만 다른 채로 여럿 있는 경우.

```css
@keyframes fadeIn    { from { opacity: 0 } to { opacity: 1 } }
@keyframes fade-in   { from { opacity: 0 } to { opacity: 1 } }
@keyframes appear    { 0% { opacity: 0 } 100% { opacity: 1 } }
```

셋을 하나로 만들고 나머지 이름은 **지우기 전에 참조를 전부 찾아라.** CSS Modules 는 클래스명이
해시되므로 `grep` 으로 안 잡히는 참조가 있을 수 있다. 애니메이션 이름은 전역이라 파일 밖에서
쓰이고 있을 수 있다는 것도 같은 이유다.

```bash
grep -rn 'fadeIn' src/    # 이름 하나하나 확인. 0건이 나와야 지운다
```

## 패턴 3 — 복붙 트랜지션을 유틸리티로

같은 `transition` 선언이 여러 컴포넌트에 흩어진 경우. 클래스 하나로 모은다.

```css
.motion-rise {
  transition: opacity var(--duration-base) var(--ease-out),
              transform var(--duration-base) var(--ease-out);
}
```

Tailwind 프로젝트면 유틸리티 조합을 컴포넌트의 기본 클래스로 넣거나 `@utility` 로 정의한다.
**`transition-all` 은 유틸리티로 승격하지 마라** — 모든 속성을 감시하므로 의도치 않은 속성
(레이아웃 속성 포함)까지 애니메이션되고, 그게 원인 불명의 버벅임으로 나타난다.
바꿀 속성을 명시하는 쪽으로 바꾸는 것 자체가 개선이다.

## 패턴 4 — 오버레이 진입·퇴장 통일

스윕에서 이득이 가장 큰 항목. 모달·시트·드롭다운·팝오버·토스트가 각자 다르게 열리는 상태를
하나의 규칙으로 모은다.

표준을 이렇게 잡으면 대체로 맞는다.

| | 진입 | 퇴장 |
|---|---|---|
| 지속 | `--duration-base` | `--duration-fast` (퇴장은 진입보다 짧게) |
| 이징 | `--ease-out` | `--ease-in` |
| 변형 | `scale(.96)` → `none`, 시트는 `translateY` | 역방향 |
| 백드롭 | opacity 페이드, 같은 지속 | 같이 |

퇴장을 진입보다 짧게 하는 이유는, 닫기는 이미 결정이 끝난 동작이라 기다릴 이유가 없기 때문이다.

구현은 카탈로그의 `startingstyle` 로 가면 라이브러리 없이 양방향이 된다. 컴포넌트가 여러 개면
**하나를 먼저 바꿔 보여주고 나머지를 같은 배치에서 처리해라** — 표준이 마음에 안 들면 6개를
다 바꾼 뒤보다 1개 시점에 아는 게 낫다.

## 패턴 5 — 일회성 스크롤 리빌을 프리미티브로

화면마다 자기 `IntersectionObserver` 를 들고 있는 경우. 공용 `reveal` 프리미티브로 모은다
(`motion-tokens` 의 `references/primitives.md`).

합치면서 확인할 것 두 가지.

- **`unobserve` 를 하고 있었는가.** 안 하던 구현은 스크롤할 때마다 다시 재생됐을 것이고,
  프리미티브로 바꾸면 한 번만 재생된다. 이건 개선이지만 **눈에 보이는 변화**다.
- **threshold·rootMargin 이 달랐는가.** 어느 시점에 뜨는지가 바뀐다. 프리미티브 값 하나로
  통일하면 일부 화면에서 뜨는 타이밍이 달라진다.

## 패턴 6 — 비합성 속성 애니메이션 교체

`width` `height` `top` `left` `margin` 애니메이션을 `transform` 으로 바꾼다.

```css
/* 전 — 매 프레임 레이아웃 */
.panel { transition: left var(--duration-base); left: -320px; }
.panel.open { left: 0; }

/* 후 — 합성만 */
.panel { transition: transform var(--duration-base) var(--ease-out); transform: translateX(-320px); }
.panel.open { transform: none; }
```

**`transform` 은 레이아웃을 차지하지 않는다.** 요소가 시각적으로만 이동하므로 주변 요소가
자리를 비켜주지 않고, 클릭 영역과 스크롤 범위도 원래 자리를 따른다. 사이드 패널처럼 원래
자리를 비워야 하는 UI 는 그대로 바꾸면 레이아웃이 깨진다 — 그런 자리는 컨테이너의 크기를
CSS grid 나 flex 로 잡고 안쪽만 `transform` 하는 식으로 분리한다.

`height: auto` 아코디언은 예외다. 카탈로그의 `autoheight` 기법이 이제 이걸 직접 전환할 수
있으니, `max-height` 트릭으로 된 구현이 있으면 그쪽으로 바꾸는 게 개선이다
(`max-height` 트릭은 값이 실제 높이와 안 맞으면 타이밍이 어긋난다).

---

## 수렴 후 확인

- 지운 이름의 참조가 0건인가 (`grep`, CSS Modules 는 특히 조심)
- 빌드·타입체크 통과
- **합치면서 바뀐 것들을 눈으로 봤는가.** 위에서 적은 "바뀌는 것" 목록의 각 항목을 실제
  화면에서 확인한다. 못 본 것은 보고에 적어라
- `prefers-reduced-motion` 을 켠 상태에서도 동작하는가
