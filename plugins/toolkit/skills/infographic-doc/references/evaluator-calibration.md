# Evaluator Calibration — infographic-doc

> Few-shot score anchors — concrete **1 / 3 / 5** examples per criterion, to stop score drift. The Evaluator reads this
> file before scoring and aligns its scores to these anchors to prevent score drift. Article:
> "calibrating the evaluator using few-shot examples with detailed score breakdowns ... reduced score drift
> across iterations."
>
> **Running example topic:** a single-file HTML explainer of **React `useReducer`** for a **junior frontend
> developer, commerce business domain, beginner level**. The anchors describe what a 1/3/5 looks like for
> *this* doc; apply the same *judgment logic* to any other topic/audience (the anchor is an example of the
> logic, not specific to React).
>
> **Anchor density (intentional asymmetry):** the three 2×-weighted weak axes (C1, C2, C3) get **two** worked
> examples (A and B) per score level, because score drift is largest on the axes Claude is weak at. The two
> 1×-weighted axes (C4, C5) get at least one concrete example per level. Every criterion has anchors at 1, 3,
> and 5.
>
> **When tuning:** if a real run reveals a case the Evaluator missed, add a counter-example to that criterion's
> anchors at the appropriate level.

---

## C1 — Infographic Richness · 2×

Are concepts converted into varied, fitting, topic-specific visuals — or stacked as text?

**1/5 — prose with one bullet list; concepts never become diagrams**
- Example A: the entire `useReducer` explanation is `<p>` paragraphs. "A reducer is a function that takes state
  and an action and returns new state" is stated in text; there is no diagram of the `(state, action) → state`
  shape anywhere. One `<ul>` lists three use cases. Zero visualizations.
- Example B: there is technically one chart (a bar chart of "lines of code"), but every other section — dispatch
  flow, state transitions, when-to-use — is prose. N = 1, far below N ≥ 6; M = 1.

**3/5 — a few visuals but low variety; the same form repeats**
- Example A: there is a flowchart for dispatch and a comparison table for `useState` vs `useReducer`, but the
  remaining four sections all use the **same rounded-card-box** layout to hold paragraphs. N ≈ 4 but M ≈ 2; the
  card-box is doing work a real visualization should do.
- Example B: six visuals exist (meets N) but five of them are bar charts of slightly different numbers — variety
  is thin (M ≈ 2), and the state-transition concept, which begs for a node graph, is shown as another bar chart.

**5/5 — each concept gets a fitting, distinct visual incl. one invented form**
- Example A: the state-transition concept is an **interactive node graph** (click "addToCart" and the active
  state node visibly moves); dispatch is a **flowchart** with an animated active path; the `useState`-vs-`useReducer`
  tradeoff is a **2×2 matrix** (simple↔complex × few↔many state transitions) with each approach plotted; "action →
  reducer → new state" is a **3-panel webtoon**; a **live cart playground** lets the reader change quantity and watch
  the state object update; "when to reach for it" is a **mind map**. N = 6, M = 6.
- Example B: includes an **invented topic-specific visualization** — the reducer's purity is shown as a sealed
  "function box" SVG where the same inputs visibly always drop out the same output, a device that only makes sense
  for *this* concept (reducer purity). Variety and fit are both high.

---

## C2 — Visual Scannability & UI Restraint · 2×

Can the doc be grasped at a glance — hierarchy, scan path, whitespace, tidy visuals? AND is the SHELL around the
visuals calm and readable (the standard is `infographic-patterns.md` Part D) so the rich core stands out? The
shell dimension carries the UI-restraint hard gate — measure body-text contrast against its actual background;
a busy/low-contrast shell FAILs even when the visuals themselves are strong, and the fix is always a calmer
shell, never plainer visuals.

**1/5 — a wall of same-size text; no hierarchy; visuals cluttered; OR a shell so busy the content drowns**
- Example A: headings are the same size as body text, no spacing between sections, the node graph's labels
  overlap its edges, and two diagrams collide because neither has margin. The eye has no entry point.
- Example B: everything is centered and full-width with no max line length; the reader scrolls through an
  undifferentiated column and cannot tell where one concept ends and the next begins.
- Example C (busy shell — UI-restraint gate FAIL): the visualizations are actually decent, but the page shell
  buries them — a full-bleed teal→magenta gradient wallpaper behind every section, body text set in #9aa0a6 grey
  on that gradient (contrast ≈ 2.3:1, well below AA), four accent hues and three type families competing, and
  each section stacks two focal points side by side. The rich node graph is there but you can barely read the
  labels around it. **Hard-gate FAIL on the shell; the fix is a neutral background + AA body text, NOT a simpler
  node graph.**

**3/5 — some hierarchy and spacing, but the scan path is unclear and visuals are cramped**
- Example A: headings exist and are larger, and there is some vertical spacing, but the flowchart is squeezed into
  a narrow column so its arrows bend awkwardly, and the comparison table has no visual emphasis on the recommended
  row. A reader can navigate but has to work.
- Example C (ambiguous connector label): a between-card "연동 / →" label is fully visible (not occluded) but sits at
  an in-between vertical offset — a few px above the connector line, halfway down the card body — so the reader can't
  tell whether it labels the line or floats over a card. Visible but ambiguously anchored (Part C rule 6) → a C2
  deduction, not a 5; the fix is to centre it ON the line with a backing chip or pin it to a node.
  **Detection note:** a ~5px offset is invisible in a full-page screenshot — it is only catchable from a ZOOMED crop
  of the label region. If you judged "the chips look centred" from a thumbnail/full-page shot, you have NOT checked
  this; zoom in before clearing it. This is exactly the offset a human caught by eye that a full-page evaluator pass
  missed — treat connector-label anchoring as a zoom-required check.
- Example B: hierarchy is okay on desktop but the 2×2 matrix is cramped — labels truncated, quadrants uneven — so
  the one visual that should be instantly readable takes effort to parse.
- Example D (shell partly loud): the layout and visuals are fine and body contrast is okay, but the motif has crept
  onto the shell in one or two places — a mid-saturation tinted background band behind a text section (still legible
  but distracting), or a third accent hue used decoratively. Not a gate FAIL, but not a 5: the shell isn't fully
  calm. Note it and score 3–4; the fix is to pull the motif back into the visuals.

**5/5 — instant hierarchy, clear scan path, generous whitespace, tidy aligned visuals, AND a calm readable shell**
- Example A: a strong type scale makes the section titles the obvious entry points; each visualization sits in its
  own breathing room, aligned to a consistent grid; the node graph's nodes are evenly spaced with non-crossing
  edges; the recommended table row is clearly emphasized. The eye is guided top-to-bottom without friction.
- Example B: whitespace is used as a structural device (concepts separated by air, not rules), the scan path is
  obvious within three seconds of looking, and every visual is tidy and aligned at both mobile and desktop widths.
- Example C (calm shell, rich core): the page is near-white (#fbfbf9) with near-black body text (≈ 15:1, well above
  AA), one primary sans + one mono for code, and a single ink-blue accent that also anchors the schematic motif.
  All the topic-specific color and density live INSIDE the visualizations — the wiring-schematic node graph, the
  function-box SVG — while the shell holding them is quiet. The visuals are as rich as in a 1/5 busy-shell doc, but
  here you can actually read them. This is the target the UI-restraint gate protects.

---

## C3 — Anti-Slop (design + writing + code) · 2× (hard gate)

Three channels, judged against `ai-slop-catalog.md` by the CLUSTER principle (one tell = suspicion, 2+ in one
view/channel = FAIL, egregious single tell FAILs alone). Below: the DESIGN anchors first (the historical core),
then WRITING and CODE anchors. **Not** a banned-word scan — contrast + clustering. Writing-slop is PROSE ONLY;
diagram arrows/labels are legitimate.

### C3-design — is the design generic-anywhere, or topic-specific? (contrast vs infographic-patterns.md Part B)

**1/5 — generic slop kit; could be any topic**
- Example A: a purple→indigo gradient hero with a giant centered title and a floating decorative blob; below it,
  three identical rounded cards (🛒 / ⚙️ / ✅ emoji + bold title + grey text); the rest is default sans at one
  size. Matches slop pairs 1, 2, 3, 4, 5 in infographic-patterns.md. This could be a landing page for anything.
- Example B: dark mode + neon-cyan accent applied with no reason rooted in reducers; glassmorphism cards float
  over a particle background. The "cool" aesthetic carries zero information about the subject. **Hard-gate FAIL.**

**3/5 — mostly restrained but leans on one or two slop tells**
- Example A: the layout is clean and the diagrams are real, but section bullets still use emoji markers (🔹) as
  decoration, and the intro is a generic three-identical-card row before the good content starts. One or two tells
  remain (pairs 2 and 3).
- Example B: the palette is fine and most visuals are topic-specific, but the hero is still a generic gradient
  banner with the title floating over it (pair 1) rather than an instance of the topic. Close, not clean.

**5/5 — a coherent topic-specific visual language; zero slop tells**
- Example A: the palette is ink-blue-on-paper, evoking a wiring schematic, because the doc treats a reducer as a
  pure circuit (inputs → sealed box → output). That motif recurs: the dispatch flow, the function-box SVG, and the
  node graph all share the schematic line-weight and palette. Strip the React words and the design still *reads as*
  "a deterministic machine" — it could only belong to this subject.
- Example B: the header is the state graph itself at rest with the title in its negative space (pair 1 non-slop);
  list markers are the small reducer glyph (pair 2 non-slop); the three approaches are a 2×2, not three cards
  (pair 3 non-slop). No emoji, no gradient blob, no decoration that teaches nothing. Zero tells.

### C3-writing — does the TITLE and prose read like a human wrote it? (ai-slop-catalog.md Part 1; PROSE only)

**1/5 — a cluster of writing tells; reads unmistakably AI**
- Example: the title is "단순한 인덱스가 아니라, 데이터베이스의 심장" (not-just-X-but-Y + 의미 부풀리기); the intro opens
  "지금부터 인덱스의 세계를 함께 살펴보겠습니다" (사회자 멘트); a sentence reads "인덱스는 조회를 빠르게 하고, 정렬을
  돕고, 무결성을 지켜줍니다" (rule-of-three) with em dashes and **bold** scattered every line; headings are Title Case
  or emoji-prefixed. 3+ tells in the first screen → **hard-gate FAIL.**

**3/5 — mostly clean prose but one or two tells slip through**
- Example: the body is plain and concrete, but the section heading is "🔎 인덱스 살펴보기" (emoji heading) and one
  sentence uses "원활한 조회를 제공합니다" (상투 어휘 + 번역투). One or two isolated tells → flag and deduct, not an
  automatic FAIL (unless they cluster in one view).

**5/5 — plain, concrete, human prose from the title down**
- Example: title is "인덱스는 왜 조회를 빠르게 만드나" (names the question, no puffery); sections are "지금 무슨 일이
  느린가 / 표지판을 미리 세워두면 / …"; sentences vary in length, no em-dash pile-ups, no rule-of-three, no 사회자
  멘트, no bold spray. The `→` arrows present are all inside the flowchart/tree diagrams (legitimate — not counted).

### C3-code — do the TAUGHT inline snippets model good code? (ai-slop-catalog.md Part 3)

**1/5** — the SQL/JS the doc teaches is wrapped in `try { ... } catch(e){}` on trusted demo input, every line has a
comment restating it (`// 결과를 반환한다`), and a `console.log(rows)` debug leftover sits in the example. Teaches AI habits → FAIL if clustered.
**3/5** — code is fine but carries one obvious-comment or one stray log. Flag, minor deduction.
**5/5** — the taught snippet is exactly what a good engineer would write: no obvious comments, no defensive
boilerplate on demo input, no leftover logging, no one-use helper.

---

## C4 — Learning Effectiveness · 1× (carries the plain-language hard sub-gate)

Do interaction, analogies, examples, and flow actually build understanding? Is all jargon glossed?

**1/5 — definitions dumped; jargon unglossed; flow jumps around**
- Example: the doc opens with "A reducer enforces *referential transparency* and must be *idempotent*" with no
  gloss, gives no example, and presents "when to use" before the reader knows what a reducer is. A beginner is lost
  by the third sentence. **Unglossed pedantic jargon → plain-language hard-gate FAIL regardless of other strengths.**

**3/5 — has examples and a rough flow, but analogies are generic and one jargon term slips through with a weak gloss**
- Example: there is a worked example and the order is roughly familiar-to-new, but the analogy is the generic
  "think of it like a function" (not drawn from the declared commerce domain), and "idempotent" appears glossed only
  as "it's idempotent, meaning idempotent operations" — a circular, non-everyday gloss. Borderline on the sub-gate;
  flag it.

**5/5 — cognitively natural build-up, audience-domain analogies, an interaction to test understanding, all jargon avoided or glossed on the spot**
- Example: the doc builds from a familiar commerce scenario (a shopping cart the junior dev has seen), introduces
  "dispatch" as "telling the cart what happened — 'the user added 2 of item X'", renders the state change live as
  the reader edits the quantity, and never uses a pedantic term without an immediate everyday gloss (e.g.
  "*pure* — same inputs always give the same output, like a vending machine that always returns the same snack for
  the same code"). A beginner finishes able to reason about it.

---

## C5 — Content Accuracy · 1× (hard floor: any C5 < 3 → FAIL)

Are facts, concepts, and code correct and checkable against spec.md §6 sources?

**1/5 — a factual or code error that would mislead the reader**
- Example: the doc says a reducer "mutates state in place and returns it" and the code does `state.count++; return
  state;` — directly wrong (reducers must return a new object) and would teach a beginner a bug. **Any such error
  → FAIL.**

**3/5 — broadly correct but one imprecise/overgeneralized claim and a missing source on a checkable claim**
- Example A: the concepts are right, but the doc overstates "you should always use `useReducer` instead of
  `useState`" (an overgeneralization the React docs do not support), and a performance claim ("reducers are faster")
  is stated with no source even though spec.md §6 named the docs to cite.
- Example B (internal-consistency miss): every individual statement checks out against §6, but the AS-IS "the old
  way is painful" example contradicts a TO-BE feature the same doc describes — e.g. a school-system explainer frames
  "fixing one notice (공지) line is slow today → must ask outside → wait → stuck" as the AS-IS pain while its own
  feature list lists 공지사항 등록·수정/관리 as a NAMED feature of the new admin. Each line is individually true, but
  the narrative is internally inconsistent: the example implies that exact capability is *missing today and unique to
  the new system*, when the doc itself presents it as a managed feature. The right AS-IS example is a genuine gap —
  editing a STATIC page (school intro / principal's greeting / facilities) that today needs re-development. Flag it
  and do not score C5 a 5.
  **Do NOT excuse this by reasoning "the pain still maps to a general TO-BE benefit" (e.g. '학교가 직접 콘텐츠
  등록·수정' makes editing easier overall, so a notice fits).** That rationalization is the exact miss this anchor
  exists to prevent. The test is NARROW: take the concrete NOUN in the pain example (a 공지/notice, a FAQ, a 연혁
  entry) and look it up in the new system's NAMED feature list. If it is there as a dedicated feature, the
  "can't-do-this-today" framing is wrong for THAT noun — swap it for a noun that is genuinely a static/legacy gap.
  A general related benefit existing does not redeem a pain example whose specific subject is itself a shipped feature.

**5/5 — every fact/concept/code correct and checkable; nuances stated correctly**
- Example: the reducer code is correct and idiomatic, the "when to prefer it" guidance matches the cited React
  documentation including the nuance that it is about *complexity of state logic*, not raw speed, and every checkable
  claim points to a source named in spec.md §6.

---

## Cautions when scoring (preventing miscalibration)

- **Do not judge C3 with a banned-word scan.** The presence of the word "gradient" is not a FAIL; a purple gradient
  blob that carries no topic meaning is. Judge by the contrast-pair logic in infographic-patterns.md Part B:
  "generic-anywhere vs topic-specific." **C3 now spans three channels** (design + writing + code, vs
  `ai-slop-catalog.md`) judged by the CLUSTER principle — one tell = suspicion, 2+ in one view/channel = FAIL,
  egregious single tell FAILs alone. **Writing-slop is PROSE only:** a `→` on a diagram edge or a `·` in an axis
  label is legitimate infographic vocabulary — flagging it as prose slop is a miscalibration that would fight the
  skill's infographic identity. Sweep the title/headings/prose separately from the diagrams.
- **Count C1 in the DOM, do not trust the report.** Enumerate each visualization with its DOM location and type;
  N and M are literal counts.
- **The plain-language sub-gate (C4), the anti-slop gate (C3), and the UI-restraint gate (C2) can each force a FAIL
  even when the numeric score looks passing.** They are gates, not weights.
- **Do not conflate UI-restraint (C2) with anti-slop (C3).** Anti-slop asks "is the visual language generic-anywhere
  or topic-specific?" — a doc can be perfectly topic-specific (strong committed motif) yet FAIL UI-restraint because
  that motif is smeared across the shell as low-contrast wallpaper. And a doc can be calm/readable (passes
  UI-restraint) yet FAIL anti-slop because its restrained look is a generic SaaS default with no topic language. Score
  them separately: C3 = is there a topic-specific language at all; C2 = is that language kept in the core so the shell
  reads. **Never satisfy UI-restraint by asking for plainer visualizations — the remedy is always a calmer shell.**
- **Attach evidence to every score.** C1 = the enumerated visualization list; C2 = screenshot regions showing
  hierarchy/clutter; C3 = the matched contrast pair + screenshot/DOM snippet; C4 = quoted passages (analogy +
  jargon sweep); C5 = the claim quoted against its spec.md §6 source.
