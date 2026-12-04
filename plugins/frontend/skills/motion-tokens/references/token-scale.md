# 기본 모션 스케일 + 수단별 설치

**측정값이 기본값을 이긴다.** 아래는 프로젝트에 아무것도 없을 때의 출발점이지, 정답표가 아니다.
T1에서 이미 30군데 쓰이던 값을 찾았으면 그게 이 프로젝트의 값이다.

> **토큰 이름은 아래 표에 적힌 그대로 쓴다.** `--duration-*` / `--ease-*` / `--motion-*` 세
> 네임스페이스가 섞여 있는 건 실수가 아니다. Tailwind v4 는 `--ease-*` 를 `ease-spring` 같은
> 유틸리티로 노출한다. **duration 은 다르다.** Tailwind v4 가 `duration-*` 유틸리티를 만드는
> 네임스페이스는 `--transition-duration-*` 이고 `--duration-*` 는 무시한다(4.1.13 실측:
> `duration-fast` 는 CSS 가 생성되지 않는다). 그래서 아래 `@theme` 블록은 `--duration-*` 를
> 정본으로 두고 `--transition-duration-*` 별칭을 함께 심는다. 별칭이 빠지면 `duration-base` 는
> 조용히 아무 일도 안 하고, 빌드도 린트도 통과한다. Tailwind 가 모르는 나머지(거리·스태거·크기)는
> `--motion-*` 을 쓴다. `--ease-out` 은 Tailwind 기본값을 의도적으로 덮어쓰고, `--ease-in` 과
> `--ease-inout` 은 기본 `--ease-in`, `--ease-in-out` 과 값이 같다.

## Duration

| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--duration-instant` | 80ms | 상태 색 변화, 포커스 링 |
| `--duration-fast` | 150ms | hover, 누름(active) 피드백, 작은 토글, 체크박스 |
| `--duration-base` | 240ms | 기본 진입·전환, 드롭다운, 툴팁 |
| `--duration-slow` | 400ms | 패널·시트·모달, 아코디언 |
| `--duration-deliberate` | 700ms | 섹션 리빌, 히어로 연출 |

5단이면 충분하다. 7단, 9단으로 늘리면 고르는 사람이 매번 고민하고, 결국 다시 제각각이 된다.

**규칙 두 개** — 지속시간을 고를 때 이것만 지키면 대체로 맞는다.

- **이동 거리가 멀수록, 요소가 클수록 길게.** 8px 뜨는 배지가 400ms면 굼떠 보이고, 화면 절반을
  덮는 시트가 150ms면 튀어나온다.
- **사용자가 기다리는 것은 짧게, 사용자가 구경하는 것은 길게.** 클릭 응답은 `instant`~`fast`,
  스크롤하다 마주치는 연출은 `base`~`deliberate`.

## Easing

| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--ease-out` | `cubic-bezier(.2,.8,.2,1)` | **진입의 기본값.** 빠르게 나타나 부드럽게 안착 |
| `--ease-in` | `cubic-bezier(.4,0,1,1)` | 퇴장. 천천히 시작해 빠르게 사라짐 |
| `--ease-inout` | `cubic-bezier(.4,0,.2,1)` | 화면 안에서의 이동·위치 변경 |
| `--ease-spring` | `linear(0, .402 7.4%, .929 15.4%, 1.171 24.6%, 1.004 36.9%, .955 43%, 1.011 56.4%, 1)` | 튀는 마이크로 인터랙션. 물리엔진 없이 스프링 |
| `--ease-linear` | `linear` | 진행률, 마퀴, 스피너 — 가속하면 안 되는 것 |

진입 `ease-out` / 퇴장 `ease-in` 이 뒤집히면 UI가 굼뜨게 느껴진다. 진입은 사용자가 결과를 기다리는
순간이라 앞이 빨라야 하고, 퇴장은 이미 관심이 끝난 순간이라 앞이 느려도 된다.

`--ease-spring` 은 1을 넘겼다 돌아온다(오버슛). 진행률·로딩처럼 값의 의미가 있는 것에 쓰면
"100%를 넘었다가 돌아오는" 거짓말이 된다.

## Distance

| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--motion-rise-sm` | 8px | 툴팁, 배지, 인라인 요소 |
| `--motion-rise` | 16px | 카드·리스트 항목의 기본 페이드업 |
| `--motion-rise-lg` | 32px | 섹션 단위 리빌 |

거리를 토큰으로 두는 이유는 duration 과 짝을 맞추기 위해서다. `rise-lg` + `fast` 는 홱 튀고,
`rise-sm` + `deliberate` 는 늘어진다. 짝은 `sm↔fast`, `rise↔base`, `lg↔slow` 를 기본으로 본다.

## 크기 · 투명도 (누름 피드백)

| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--motion-press` | 0.97 | 클릭 순간의 `scale`. 버튼·리스트 항목 |
| `--motion-lift` | 1.02 | hover 시 살짝 뜨는 `scale`. 카드 |
| `--motion-dim` | 0.9 | hover·비활성의 `opacity` |

거리·시간만 토큰화하고 **크기와 투명도를 빼면 `scale(0.97)` 같은 값이 매번 즉석에서 정해진다** —
duration 을 토큰화한 이유가 그대로 여기에도 적용된다. 실제 실행에서 이 셋이 없어 실행자가
임의값을 박아 넣은 사례가 있었다.

누름은 **작아지는 방향**이다. 커지면 손가락 아래에서 요소가 도망가는 느낌이 난다.

## 스태거 간격

| 토큰 | 값 | 쓰는 곳 |
|---|---|---|
| `--motion-stagger` | 60ms | 목록 항목이 순차 등장할 때 항목당 지연 |

6개를 넘기면 마지막 항목이 360ms 뒤에 오고, 10개면 600ms 다 — 그 시점엔 리듬이 아니라 지연으로
느껴진다. 그래서 스태거는 **최대 6개까지**, 그 이상은 그룹을 나누거나 스태거를 포기한다.

---

## 수단별 설치

### Tailwind v4 — `@theme`

전역 CSS 의 `@theme` 블록에 넣으면 유틸리티로도, `var()` 로도 쓸 수 있다.

```css
@theme {
  --duration-instant: 80ms;
  --duration-fast: 150ms;
  --duration-base: 240ms;
  --duration-slow: 400ms;
  --duration-deliberate: 700ms;
  /* duration-* 유틸리티는 이 네임스페이스만 읽는다 */
  --transition-duration-instant: var(--duration-instant);
  --transition-duration-fast: var(--duration-fast);
  --transition-duration-base: var(--duration-base);
  --transition-duration-slow: var(--duration-slow);
  --transition-duration-deliberate: var(--duration-deliberate);

  --ease-out: cubic-bezier(.2, .8, .2, 1);
  --ease-in: cubic-bezier(.4, 0, 1, 1);
  --ease-inout: cubic-bezier(.4, 0, .2, 1);
  --ease-spring: linear(0, .402 7.4%, .929 15.4%, 1.171 24.6%, 1.004 36.9%, .955 43%, 1.011 56.4%, 1);
  --ease-linear: linear;

  --motion-rise-sm: 8px;
  --motion-rise: 16px;
  --motion-rise-lg: 32px;
  --motion-stagger: 60ms;
  --motion-press: 0.97;
  --motion-lift: 1.02;
  --motion-dim: 0.9;
}
```

`ease-spring` 유틸리티는 `--ease-*` 에서 바로 생기지만, `duration-base` 는 `--duration-*` 가 아니라
위 `--transition-duration-*` 별칭에서 생긴다. `--motion-*` 은 유틸리티가 안 생기므로 `var()` 로
직접 참조한다 — `scale-[var(--motion-press)]` 처럼.

`--ease-linear` 는 Tailwind 기본 테마의 `ease-linear` 와 값이 같아 중복처럼 보이지만, 명시해야
`motion.md` 의 이징 목록과 실제 코드가 1:1로 맞는다. 문서에만 있고 코드에 없는 토큰은 이 세트가
잡으려는 실패 유형이다.

### Tailwind v3 — `tailwind.config`

```js
theme: {
  extend: {
    transitionDuration: {
      instant: 'var(--duration-instant)', fast: 'var(--duration-fast)', base: 'var(--duration-base)',
      slow: 'var(--duration-slow)', deliberate: 'var(--duration-deliberate)',
    },
    transitionTimingFunction: {
      out: 'var(--ease-out)', in: 'var(--ease-in)', inout: 'var(--ease-inout)', spring: 'var(--ease-spring)',
    },
  },
}
```

v3 의 config 는 CSS 변수를 만들지 않는다. 프리미티브와 예제는 `var(--duration-*)`, `var(--ease-*)`,
`var(--motion-*)` 를 참조하므로, 값은 아래 "순수 CSS" 절에 적힌 대로 전역 CSS 의 `:root` 에 선언하고
config 는 위처럼 그 변수를 가리키게만 한다. 값의 원본이 `:root` 한 곳에 남는다.

### 순수 CSS / CSS Modules

`:root` 에 그대로 선언한다. 위 `@theme` 블록의 내용을 `:root { ... }` 로 바꾸기만 하면 된다.
`--transition-duration-*` 별칭 줄은 Tailwind 유틸리티용이라 여기서는 뺀다.

### CSS-in-JS / 라이브러리(framer-motion 등)

토큰은 여전히 **CSS 커스텀 프로퍼티로** 두고, JS 쪽에서는 그 값을 읽어 쓰는 얇은 상수 파일 하나만
만든다. 값을 JS 에 원본으로 두면 CSS 에서 쓸 때마다 복제본이 생기고, 그게 곧 불일치다.

```ts
export const motion = {
  duration: { instant: 0.08, fast: 0.15, base: 0.24, slow: 0.4, deliberate: 0.7 },
  ease: { out: [0.2, 0.8, 0.2, 1], in: [0.4, 0, 1, 1], inout: [0.4, 0, 0.2, 1] },
} as const
```

framer-motion 의 `spring` 은 `linear()` 와 값이 다르므로, 라이브러리를 쓰는 프로젝트에서는
`type: 'spring'` 파라미터를 대신 토큰화한다 (`{ type: 'spring', stiffness: 400, damping: 30 }`).

---

## reduced-motion 킬스위치

전역 CSS 맨 아래에 둔다. 나중에 오는 규칙이 이기므로 위에 두면 개별 스타일에 덮인다.

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 1ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 1ms !important;
    scroll-behavior: auto !important;
  }
  :root { --motion-rise-sm: 0px; --motion-rise: 0px; --motion-rise-lg: 0px; }
}
```

거리 토큰을 0 으로 두는 이유: 스크롤 드리븐 애니메이션은 시간이 아니라 스크롤 위치로 진행하므로
`1ms` 로 멈추지 않는다. 거리가 0 이면 이동은 사라지고 투명도 변화만 남는다. `--motion-press`,
`--motion-lift` 는 그대로 둔다. 전환이 `1ms` 라 움직임 없이 즉시 바뀌는 상태 표시일 뿐이고,
1 로 되돌리면 누름 피드백 자체가 사라진다. 이 `:root` 줄은 실제로 설치한 거리 토큰만 적는다.
정책으로 Distance 표를 비운 프로젝트에서는 줄째 뺀다. 그대로 복사하면 정책이 뺀 토큰이 코드에만 생긴다.

`0s` 가 아니라 `1ms` 인 이유는 `animationend` / `transitionend` 이벤트가 여전히 발화해야 하기
때문이다. `0s` 로 두면 그 이벤트를 기다리는 코드가 영원히 멈춘다 — 모달이 안 닫히는 식으로.

**이건 안전망이지 정답이 아니다.** 이게 하는 일은 "모든 모션을 없애는 것" 뿐이라, 패럴랙스를
정지 이미지로 바꾸는 것 같은 *의미 있는 대체*는 못 한다. 기법별로 무엇으로 degrade 할지는
카탈로그의 `reduced` 필드가 정하고, 킬스위치는 아무도 그걸 안 했을 때 최소한을 보장한다.
