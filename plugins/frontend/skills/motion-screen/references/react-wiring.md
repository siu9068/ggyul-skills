# React · Next 배선

모션 자체보다 **배선에서 화면이 깨진다.** 여기 있는 것들은 전부 실제로 자주 터지는 자리다.

## 클라이언트 경계

`IntersectionObserver`, `matchMedia`, `addEventListener`, `requestAnimationFrame`, `document`,
`window` — 전부 브라우저에만 있다. 이걸 쓰는 컴포넌트는 `'use client'` 가 필요하다.

**경계를 최대한 잎사귀로 밀어라.** 페이지 전체를 `'use client'` 로 만들면 서버 컴포넌트의 이점이
통째로 사라진다. 스크롤 리빌 하나 때문에 페이지가 클라이언트가 되는 것은 나쁜 거래다.

```tsx
// page.tsx — 서버 컴포넌트로 유지
export default async function Page() {
  const data = await getData()
  return (
    <section>
      <Reveal><Hero data={data} /></Reveal>   {/* Reveal 만 클라이언트 */}
    </section>
  )
}
```

CSS 스크롤 드리븐 애니메이션(`animation-timeline`)은 **JS 가 아니므로 경계가 필요 없다.**
서버 컴포넌트에 클래스만 붙이면 된다. 이게 CSS 우선을 권하는 실질적인 이유 중 하나다.

## 하이드레이션 불일치

서버에는 없고 클라이언트에만 있는 값으로 첫 렌더의 마크업을 바꾸면 하이드레이션이 깨진다.
`matchMedia('(prefers-reduced-motion: reduce)')` 를 렌더 중에 읽는 것이 전형적인 사례다.

```tsx
// 깨진다 — 서버에서는 항상 false, 클라이언트에서는 사용자 설정에 따라 다르다
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
return still ? <Static /> : <Animated />
```

두 가지 중 하나로 푼다.

**CSS 로 처리한다 (권장).** 마크업은 하나로 두고 미디어 쿼리가 스타일만 바꾼다. 하이드레이션과
무관해진다.

```css
@media (prefers-reduced-motion: reduce) { .reveal { animation: none; opacity: 1; } }
```

**effect 이후에 읽는다.** JS 로 분기해야만 할 때. 첫 렌더는 서버와 같은 값으로 두고, 마운트
뒤에 갱신한다.

```tsx
const [still, setStill] = useState(false)  // 서버와 동일한 초기값
useEffect(() => {
  const mq = matchMedia('(prefers-reduced-motion: reduce)')
  setStill(mq.matches)
  const on = (e: MediaQueryListEvent) => setStill(e.matches)
  mq.addEventListener('change', on)
  return () => mq.removeEventListener('change', on)
}, [])
```

설정이 바뀌는 걸 듣는 `change` 리스너를 빼먹지 마라 — 사용자가 도중에 켤 수 있다.

## 정리 함수

observer, 이벤트 리스너, rAF 루프, 타이머는 전부 `useEffect` 의 반환 함수에서 해제한다.
Next 의 클라이언트 라우팅은 페이지를 새로 로드하지 않으므로, 해제 안 된 rAF 루프는 **화면을
떠난 뒤에도 계속 돈다.** 몇 번 이동하면 루프가 여러 개 겹쳐 돌고, 그 시점엔 원인을 찾기 어렵다.

```tsx
useEffect(() => {
  let raf = 0
  const loop = () => { apply(); raf = requestAnimationFrame(loop) }
  raf = requestAnimationFrame(loop)
  return () => cancelAnimationFrame(raf)
}, [])
```

React 18+ 의 개발 모드 StrictMode 는 effect 를 두 번 실행한다. 정리가 제대로 돼 있으면
아무 문제 없고, 안 돼 있으면 여기서 바로 드러난다 — 개발 중에 모션이 두 배로 빨라 보이면
정리 함수를 의심해라.

## 조건부 렌더 + 퇴장 애니메이션

React 에서 `{open && <Panel />}` 로 렌더하면 **퇴장 애니메이션이 재생될 수 없다.** 요소가
이미 DOM 에서 사라진 뒤이기 때문이다.

**CSS 로 푸는 쪽이 훨씬 간단하다.** 요소를 계속 렌더하고 `display` 를 전환하되,
`@starting-style` 과 `allow-discrete` 로 양방향 전환을 만든다 (카탈로그 `startingstyle`).
네이티브 `<dialog>` 나 popover 를 쓰면 이게 기본으로 따라온다.

```css
.panel {
  transition: opacity var(--duration-base), transform var(--duration-base),
              display var(--duration-base) allow-discrete;
}
.panel[data-open='false'] { opacity: 0; transform: scale(.96); display: none; }
@starting-style { .panel[data-open='true'] { opacity: 0; transform: scale(.96); } }
```

이 예제는 일부러 `@supports` 로 감싸지 않았다. `@starting-style` 을 모르는 브라우저는 그
블록을 통째로 무시하고 패널을 즉시 보여줄 뿐이라, 실패 방향이 안전하다. `@supports` 가 반드시
필요한 쪽은 **초기 상태를 숨김으로 두는 구현**(`animation-timeline` 같은 것)이다.
`scan-motion.py` 는 이 둘을 구분하지 못하므로 여기를 한 건으로 보고한다 — 리포트에서 이런
항목을 만나면 실패 방향부터 확인해라.

라이브러리를 쓰는 프로젝트라면 그쪽의 퇴장 지원(framer-motion 의 `AnimatePresence` 등)을 쓴다.
**그것 때문에 라이브러리를 새로 깔지는 마라** — 위 CSS 로 되는 일이다.

## 리스트 키와 FLIP

정렬·필터로 항목 순서가 바뀔 때 위치 이동을 애니메이션하려면 (`flipmove` 기법) React 가 요소를
재사용해야 한다. 키가 인덱스면 React 는 내용만 갈아끼우므로 **이동이 일어나지 않은 것처럼 보인다.**
안정적인 id 를 키로 써라.

View Transitions API(`viewtransition` 기법)를 쓰면 이 문제가 거의 사라진다 —
`view-transition-name` 이 같은 요소끼리 브라우저가 알아서 이어준다. 다만 이름이 **한 시점에
유일**해야 한다. 목록의 모든 카드에 같은 이름을 주면 전환이 조용히 죽는다.

## 서드파티 스크롤 컨테이너

`overflow: auto` 인 커스텀 스크롤 영역 안에서는 `animation-timeline: scroll(root)` 가
페이지 스크롤을 본다. 그 컨테이너를 봐야 하면 `scroll(nearest)` 를 쓰거나 컨테이너에
`timeline-scope` 를 건다. 모달·시트 안의 진행 표시가 안 움직이면 대개 이 문제다.
