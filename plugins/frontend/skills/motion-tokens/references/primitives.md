# 공용 모션 프리미티브 — 캐노니컬 구현

세 개뿐이다. 모션 코드의 대부분은 이 셋 위에 얹힌다. **미리 까는 것은 `reveal` 하나다.** 모션
작업의 90%가 여기서 시작하므로 `motion-tokens` 가 T2 합의를 받아 설치한다. 스태거와 스크롤
진행도는 **처음 필요해질 때 여기서 가져다 쓰고, 미리 설치하지 마라** — 아무도 안 쓰는 프리미티브는
그 자체가 정리 대상이 된다.

각 구현은 CSS 우선이다. 프로젝트에 모션 라이브러리가 이미 있으면 그쪽 관용구로 옮겨 쓰되,
**토큰은 그대로 참조한다.**

---

## 1. 진입 리빌 — `reveal`

요소가 뷰포트에 들어올 때 페이드업. 모션 작업의 90%가 여기서 시작한다.

### CSS 스크롤 드리븐 (기본 선택지, JS 0줄)

```css
@supports (animation-timeline: view()) {
  .reveal {
    animation: reveal-in linear both;
    animation-timeline: view();
    animation-range: entry 0% entry 60%;
  }
  @keyframes reveal-in {
    from { opacity: 0; transform: translateY(var(--motion-rise)); }
    to   { opacity: 1; transform: none; }
  }
}
```

`@supports` 로 감싸는 게 핵심이다. 감싸지 않고 초기 상태를 `opacity: 0` 으로 두면 미지원
브라우저에서 **콘텐츠가 영영 안 보인다.** 이 구현은 애니메이션 전체를 조건부로 두므로, 미지원이면
그냥 처음부터 보이는 상태로 남는다 — 안전한 방향의 실패다.

### IntersectionObserver (미지원 브라우저까지 챙겨야 할 때)

```js
const io = new IntersectionObserver(
  (entries) => entries.forEach((e) => {
    if (!e.isIntersecting) return
    e.target.classList.add('in')
    io.unobserve(e.target)   // 한 번만. 재진입마다 다시 뜨면 스크롤이 산만해진다
  }),
  { rootMargin: '0px 0px -10% 0px' },
)
document.querySelectorAll('.reveal').forEach((el) => io.observe(el))
```

```css
.reveal { opacity: 0; transform: translateY(var(--motion-rise));
  transition: opacity var(--duration-base) var(--ease-out),
              transform var(--duration-base) var(--ease-out); }
.reveal.in { opacity: 1; transform: none; }
```

이쪽은 **JS 가 죽으면 콘텐츠가 안 보인다.** 그래서 `<noscript>` 로 `.reveal{opacity:1}` 을
되돌리거나, 서버 렌더 직후 클래스를 붙이는 안전장치가 필요하다.

### React 컴포넌트 형태

```tsx
'use client'
export function Reveal({ children, className, delay = 0 }: {
  children: React.ReactNode; className?: string; delay?: number
}) {
  return (
    <div className={clsx('reveal', className)} style={delay ? { animationDelay: `${delay}ms` } : undefined}>
      {children}
    </div>
  )
}
```

폴드 위(첫 화면) 콘텐츠는 감싸지 마라. 첫인상이 늦어지는 것 말고 얻는 게 없다.

---

## 2. 스태거 — 순차 등장

항목마다 지연을 다르게 준다. JS 없이 인덱스만 CSS 변수로 넘긴다.

```css
.stagger > * { animation-delay: calc(var(--i, 0) * var(--motion-stagger)); }
```

```tsx
{items.map((item, i) => (
  <li key={item.id} style={{ '--i': i } as React.CSSProperties}>…</li>
))}
```

**6개까지.** `--motion-stagger` 가 60ms 라 7번째 항목은 360ms 뒤에 온다. 그 지점을 넘으면
사용자는 리듬이 아니라 "느리다" 로 인식한다. 목록이 길면 스태거를 처음 6개에만 걸거나 아예 뺀다.

CSS 스크롤 드리븐 리빌과 같이 쓸 때는 `animation-delay` 가 `animation-timeline` 과 함께 동작하지
않는다. 이 조합에서는 `animation-range` 를 항목마다 어긋나게 주는 쪽으로 간다.

```css
.stagger > * { animation-range: entry calc(var(--i) * 4%) entry calc(60% + var(--i) * 4%); }
```

---

## 3. 스크롤 진행도 — `progress(el)`

한 섹션을 지나는 동안의 0~1 값. 스크럽·호리즌탈·SVG 드로잉·클립 와이프가 전부 이걸 쓴다.

### CSS 만으로 되는 경우 (대부분)

```css
@supports (animation-timeline: scroll()) {
  .bar { animation: grow linear both; animation-timeline: scroll(root); }
  .card { animation: in linear both; animation-timeline: view(); }
}
```

여기도 `@supports` 가 필요하다. `animation: ... both` 는 타임라인이 없으면 지속시간 0으로
`from` 상태에 눌러앉는다 — `from { opacity: 0 }` 인 키프레임이면 미지원 브라우저에서 요소가
영영 안 보인다. 타임라인 애니메이션은 항상 조건부로 감싸라.

진행도를 **JS 로 계산하기 전에 이걸로 되는지 먼저 본다.** CSS 타임라인은 메인 스레드 밖에서
돌아서 스크롤이 끊기지 않는다. JS 는 스크롤 이벤트마다 레이아웃을 읽으므로 구조적으로 더 느리다.

### JS 가 필요할 때 (값을 다른 곳에 써야 하는 경우)

```js
export function progress(el) {
  const r = el.getBoundingClientRect()
  const total = el.offsetHeight - innerHeight
  return total <= 0 ? 0 : Math.min(Math.max(-r.top / total, 0), 1)
}
```

호출하는 쪽 규칙 세 개 — 안 지키면 스크롤이 버벅인다.

- `scroll` 이벤트에서 **직접 스타일을 쓰지 말고** `requestAnimationFrame` 안에서 쓴다.
  이벤트마다 쓰면 프레임당 여러 번 레이아웃이 무효화된다.
- 뷰포트 밖이면 **계산 자체를 멈춘다.** `IntersectionObserver` 로 게이트를 걸어라. 화면에 없는
  섹션을 매 프레임 계산하는 것이 스크롤 성능을 잡아먹는 가장 흔한 원인이다.
- `top` / `left` / `width` / `height` 가 아니라 `transform` / `opacity` 에만 쓴다. 앞의 넷은
  매 프레임 레이아웃을 다시 만든다.

```js
let ticking = false
const onScroll = () => {
  if (ticking) return
  ticking = true
  requestAnimationFrame(() => { apply(progress(sec)); ticking = false })
}
```

---

## reduced-motion 처리

프리미티브 각각이 자기 폴백을 안다. 전역 킬스위치에만 기대면 "모션이 없는" 상태가 되지
"의미가 유지되는" 상태가 되지는 않는다.

```css
@media (prefers-reduced-motion: reduce) {
  .reveal { opacity: 1; transform: none; animation: none; }
  .stagger > * { animation-delay: 0ms; }
}
```

JS 쪽은 계산 자체를 건너뛴다 — 폴백 스타일만 넣고 rAF 루프를 계속 도는 구현이 흔한 실수다.

```js
const still = matchMedia('(prefers-reduced-motion: reduce)')
if (!still.matches) startScrollLoop()
```
