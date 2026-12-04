---
name: infographic-doc
description: >-
  ONE self-contained, infographic-first HTML document teaching a topic, concept, or piece of code —
  for education, review, or team-sharing. Each concept is carried by a visual — mind map, flowchart,
  chart, comparison matrix, webtoon panel, schematic, or an invented topic-specific visual — instead
  of a text paragraph, keeping rich visuals on a calm, plainly written, readable page. Use it whenever
  the deliverable is an explanatory HTML page: KO "HTML 학습 문서", "교육용 HTML", "리뷰 문서 생성", "인터랙티브 설명 문서",
  "시각적 HTML 자료", "HTML 인포그래픽 문서", "개념 설명 HTML 만들어줘", "코드 리뷰 문서 HTML"; EN "interactive HTML explainer",
  "educational HTML doc", "visual learning document", "single-file HTML teaching doc", "explain this
  code as a visual HTML page". Not for removing AI slop from existing documents (deslop) or from prose
  you are writing (deslop-style), not for a standalone diagram file (diagram / excalidraw-diagram),
  not when a chart or dashboard is itself the deliverable (dataviz), and not for production app UI
  (design-html).
---

# infographic-doc

Turns a topic, concept, or piece of code into a **single self-contained, infographic-first HTML document**.
Infographic-first is the identity: concepts become mind maps, flowcharts, diagrams, charts, comparison matrices,
webtoon narratives, schematics, and **invented topic-specific visualizations** — not stacked paragraphs. Before
any HTML exists, the skill establishes **who is reading** (role / business domain / level) and keys vocabulary,
analogy material, depth, and visualization complexity to that.

Output is ONE HTML file that opens in a browser with no build step (inline HTML/CSS/SVG/Canvas/JS; CDN allowed,
not required). It runs as a Planner→Generator→Evaluator harness with a **mandatory render + human visual
checkpoint**, because the visual-aesthetics channel cannot be verified from source text alone.

## The two principles everything else follows from

**1. Aesthetics by the human, only the verifiable by the machine.** An LLM cannot reliably judge "does this
whitespace breathe", "is this contrast comfortable", "does this font feel right" — that is a sensory limit, not a
knowledge gap. So **the human looking at the rendered HTML and signing off is the load-bearing visual
checkpoint**. The Evaluator reads a screenshot (which helps it score C2), but human sign-off on visual feel is a
separate mandatory step the Evaluator cannot substitute for. A run that reaches "the Evaluator will handle it"
without a human looking has skipped a gate.

**2. Simple shell, rich core.** The most common failure of a visualization-first document is not too few visuals
— it is a page so busy that none of them can be read. Every other force in this skill (density targets, the
MOTIF LOCK, anti-slop-by-motif) pushes toward a *busier* page, so the page is split in two and only the outer
layer is constrained:

- **The core = the individual visualizations.** Rich, varied, topic-specific, motif-carrying. Never capped.
- **The shell = everything holding the core** — page/section background, body typography, spacing rhythm,
  section chrome, navigation, and the color used for body text and UI. Stays calm and highly readable.

The standard for a calm shell lives in one place: `references/infographic-patterns.md` **Part D** (five
BUSY/CALM contrast pairs — near-neutral background, body text at WCAG AA, ≤ 2 accent hues, ≤ 2 type families,
consistent rhythm with one focal point per view, no shell decoration). It is a **hard gate** enforced by the
Evaluator, and it is largely objective — contrast is measurable, palettes and type families are countable. It
never caps visualization richness: when a page reads as too busy, the fix is a calmer shell, never a poorer core.

## Roles

| Role | Prompt | Produces |
|------|--------|----------|
| Planner | `references/planner-prompt.md` — the orchestrator follows it **inline**, no subagent | `spec.md` |
| Generator | `references/generator-prompt.md` — separate `Agent` call | the HTML file + `generator_report.md` |
| Evaluator | `references/evaluator-prompt.md` — separate `Agent` call | `critique.md` |

The separation that matters is **Generator ↔ Evaluator**: the agent that builds is never the one that grades.
Planning is not grading, so the orchestrator authors `spec.md` itself — the Generator still reads only `spec.md`,
so its isolation from the intake conversation holds. Both subagent prompts are self-contained; each reads only
its own prompt and the handoff files.

A separate `Agent` call is the default, because the isolation is real there: its own context, none of the
previous role's reasoning. Where the runtime has no subagent call (Codex CLI has none), run each role as its own
pass that starts from nothing but its own prompt plus the handoff files, and drop the previous role's reasoning
before the next one begins. Isolation is weaker that way, so the step 5 probe artifacts and the step 6 human
checkpoint carry more of the weight.

Supporting references: the score anchors are in `references/evaluator-calibration.md`, the visualization catalog
and slop/non-slop galleries in `references/infographic-patterns.md` (A: catalog · B: design slop pairs · C:
geometry rules · D: shell restraint), the writing- and code-slop authority in `references/ai-slop-catalog.md`,
the deterministic overlap/clip detector in `references/overlap-probe.js`, and the render + sign-off procedure in
`references/screenshot-checkpoint.md`.

## Activation flow

**Default = a single Evaluator pass.** One round, deliver on PASS; re-loop **only on FAIL**, hard cap **3
rounds**. Round 1 is expected to be terminal for good output — the human checkpoint at step 6 already
front-loads the visual QA. Extra rounds resolve genuine FAILs; they are not a target to fill.

1. **AUDIENCE INTAKE (GATE — mandatory first).** Ask for the **audience triple**: **who** (role/job),
   **business domain** (the analogy and example material), **level** (beginner / intermediate / expert). Confirm
   it back to the user. Do not proceed to HTML — or even start `spec.md` — until it is answered or the user
   explicitly authorizes a default, which is then recorded as an explicit assumption. A document built for an
   unknown reader is a failure.
2. **Content gathering.** Collect the topic, source material, or code. Note facts and code that must be
   represented accurately, and where to verify each (for `spec.md` §6).
3. **Write `spec.md` inline.** Following `references/planner-prompt.md`, author it yourself from the audience
   triple + content: §2 audience spine, §3 visual & pedagogical intent + density targets (N ≥ 6 visualizations,
   M ≥ 4 distinct types) **and the MOTIF LOCK**, §6 accuracy context, §8 Definition of Done. The MOTIF LOCK is
   what forces variety across runs rather than leaving it to chance: brainstorm ≥ 3 candidate motifs, commit ONE
   as frozen instruction, and ban the generic default plus any earlier doc's motif. If the triple is still
   incomplete, go back to step 1 — never invent an audience.
4. **Dispatch Generator** (`Agent`, `references/generator-prompt.md`) with `spec.md` → the single HTML file +
   `generator_report.md`, built concept → visual-representation → inline-implementation, with the plain-language
   pass, the shell-restraint pass, and self-evaluation against the Definition of Done. Diagrams are built
   **correct-by-construction** (patterns Part C P1–P5); the Generator does **not** run its own render→probe→fix
   loop — step 5 is the authoritative render, and any geometry bug routes back via `critique.md`. Single
   continuous session. Honor `HANDOFF_NEEDED: handoff.md` if context anxiety appears (start a fresh Generator
   session; do **not** compact — compaction preserves the anxiety state, only a fresh session clears it).
5. **RENDER + SCREENSHOT (GATE — mandatory).** The **single authoritative render for the round**: the Generator
   does not duplicate it upstream, and the Evaluator reads these artifacts instead of re-rendering. Capture
   full-page screenshots at **≥ 2 viewport widths** (mobile + desktop) plus the **overlap/clip probe**
   (`references/overlap-probe.js`) images via one-shot headless Chromium (`chrome --headless=new --screenshot`).
   If the doc has interactions, exercise them and capture the **console log** via the agent-browser skill; skip
   that for a fully static doc. Targets: zero console errors, TEXT-OVERLAP 0, CLIPPED 0. Save artifacts under
   stable names for the Evaluator. Probe hits are Blocking Issues fed back to the Generator **before** the human
   checkpoint — never ask a human to sign off on a doc with overlapping text. See
   `references/screenshot-checkpoint.md`. This step cannot be silently skipped: if browser automation is
   unavailable, ask the user to open the file so the human checkpoint still happens.
6. **HUMAN VISUAL CHECKPOINT (GATE — mandatory).** Surface the render to the user (inline the PNGs and/or `open`
   the file) and **STOP** for sign-off on layout / contrast / whitespace / font feel — the channel the LLM cannot
   judge. **Record the sign-off.** If the user flags visual issues, do not pass: they become Blocking Issues for
   the next round, and steps 4→5→6 re-run.
   - **SIMPLE-DOC FAST PATH (optional, gated).** You MAY skip the formal Evaluator pass and deliver right after
     this checkpoint **only if ALL** hold: (1) the doc is genuinely simple — density target small (≈ N ≤ 6 over a
     few sections) with **no** interactive/JS components; (2) the human checkpoint passed clean with **no** flagged
     issues; (3) the Generator's self-evaluation reported every Definition-of-Done item + density target met and
     its three-channel anti-slop sweep clean; (4) step 5 was clean — TEXT-OVERLAP 0, CLIPPED 0, zero console
     errors. If **any** condition fails, run the Evaluator. Record in the delivery note that the fast path was
     taken and which conditions cleared it. The Evaluator stays mandatory for every non-trivial doc; this only
     removes a redundant adversarial pass on a small doc that already cleared every machine check and the human gate.
7. **Dispatch Evaluator** (`Agent`, `references/evaluator-prompt.md`) — unless the fast path applied — with
   `spec.md`, the HTML file, and the step-5 artifacts → runs all seven adversarial probes → writes `critique.md`
   with PASS/FAIL. It uses the captured artifacts as render evidence and re-renders only to spot-verify a
   specific suspected defect.
8. **Loop control.** PASS → deliver the HTML file. FAIL with rounds < cap → relay `critique.md` to a Generator
   round (Strategic Decision: REFINE, or PIVOT only on an Evaluator `REDIRECT:`) and return to step 4, re-running
   5–7. A **`BLOCKED` verdict** (the human visual checkpoint was missing or declined) counts as FAIL: perform
   steps 5–6 and re-loop, do not deliver. **Deliver on the first PASS** — never run extra rounds to chase a
   higher score; only a FAIL loops. When you *are* resolving a FAIL and scores are still climbing, do not cut
   early — extend toward the cap of 3.
9. **Cap reached without PASS.** Deliver the best iteration with `critique.md` attached and an honest summary of
   the remaining gaps. The best round is not always the last one — deliver the best, not the latest.

## Safety gates

1. **Audience-intake gate** (step 1) — no HTML before who/domain/level is answered, or a default is explicitly
   authorized and recorded.
2. **Render + human visual checkpoint gate** (steps 5–6) — render → screenshot → human sign-off. Cannot be
   weakened or skipped; the Evaluator cannot PASS without it (probe 5).
3. **Plain-language gate** and **anti-slop gate** — hard FAIL conditions. Plain-language: jargon without an
   immediate everyday-analogy gloss. Anti-slop spans **three channels** — writing, design/UI, and inline code —
   judged by the cluster principle (one tell = suspicion, 2+ in one view/channel = FAIL; egregious single tells
   FAIL alone) against `references/ai-slop-catalog.md` for writing and code and `infographic-patterns.md` Part B
   for design. Writing-slop is scoped to PROSE — a `→` on a flowchart edge is legitimate infographic vocabulary,
   not slop. Judged in evaluator probes 2 and 3.
4. **UI-restraint gate** (simple shell, rich core — `infographic-patterns.md` Part D) — a hard FAIL when the page
   *shell* is not calm and readable. Rides on C2 and is judged in evaluator probe 7 against measured numbers.
   Constrains the shell only; never caps visualization richness.

Two of these require the user directly and are never silently skipped: the **audience confirmation** (step 1) and
the **human visual checkpoint** (step 6).

## File handoff contract

Roles communicate through files, not conversation.

| File | Author | Contents |
|------|--------|----------|
| `spec.md` | Orchestrator (inline, per `planner-prompt.md`) | Audience spine (§2), visual & pedagogical intent + density N/M + MOTIF LOCK + restraint contract (§3), accuracy context (§6), Definition of Done (§8) |
| `generator_report.md` | Generator | Strategic Decision + deliverable + density evidence + audience adaptation + plain-language & anti-slop pass + shell-restraint numbers + self-verification + how-to-view |
| `critique.md` | Evaluator | Verdict + rubric scores + 7 probe results + Blocking Issues + Iteration Quality Note + optional `REDIRECT:` |
| `handoff.md` | Active role | Remaining-work spec on context anxiety (never compaction) |
