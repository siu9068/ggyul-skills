# Extract Flow

Identify reusable patterns, components, and design tokens, then extract and consolidate them into the design system for systematic reuse.

## Step 1: Discover the Design System

Find the design system, component library, or shared UI directory. Understand its structure: component organization, naming conventions, design token structure, import/export conventions.

If `docs/design-system/` exists, it is the design system (the house format written by `design-system-import` and `screen-creator-bootstrap`), and this flow records into it rather than asking where:
- **Tokens** go in the token stylesheet's `:root` in the color format that block already uses (convert, and keep the source hex in `tokens.md`'s Observed table), with an `@theme` alias, and a row in the matching `tokens.md` section (Color, Spacing, …, or the single Proposed table in a file without per-category sections; the source hex goes in its Observed or Sourced table). Name a state color by role in the shadcn style (`--success`, `--warning`), with a `-foreground` pair when text sits on it; use a family (`--status-active`) only for the product's own named states. When the stylesheet has a `.dark` block and the new token has no dark value, say so in the report rather than inventing one.
- **Shared components** go where `components.json`'s `aliases.ui` points, or the existing shared UI directory when there is no `components.json`; each gets a row in `components.md`'s Roles table (if the file is absent, start it from the house template at `../../screen-creator-bootstrap/assets/template-design-system/components.md` relative to this file, drop its seed comment and any line pointing at files this project lacks, and give the existing shared components that `inventory.md` marks `filled` a row too, so their status keeps its evidence).
- **`inventory.md`**: flip the element's row to `filled` with its location, or add the row when none exists.
- **`migration.md`** is the backlog of values still hardcoded: remove the rows this run migrated, and add a row for each value deliberately left, with the reason in Notes.

Record decisions in those files, not in DESIGN.md. The 3+ rule counts a component's uses across all its variants, so a variant used twice rides along with its siblings; a raw color that would otherwise stay hardcoded in a new shared component becomes a token even at 2 uses. Finish with the [document.md](document.md) Bridge mode so DESIGN.md reflects the new tokens.

**CRITICAL**: If no design system exists, do not create one yet. STOP and call the AskUserQuestion tool to clarify. Understand the preferred location and structure first.

## Step 2: Identify Patterns

Look for extraction opportunities in the target area:

- **Repeated components**: Similar UI patterns used 3+ times (buttons, cards, inputs)
- **Hard-coded values**: Colors, spacing, typography, shadows that should be tokens
- **Inconsistent variations**: Multiple implementations of the same concept
- **Composition patterns**: Layout or interaction patterns that repeat (form rows, toolbar groups, empty states)
- **Type styles**: Repeated font-size + weight + line-height combinations
- **Animation patterns**: Repeated easing, duration, or keyframe combinations

Assess value: only extract things used 3+ times with the same intent. Premature abstraction is worse than duplication.

## Step 3: Plan Extraction

Create a systematic plan:

- **Components to extract**: Which UI elements become reusable components?
- **Tokens to create**: Which hard-coded values become design tokens?
- **Variants to support**: What variations does each component need?
- **Naming conventions**: Component names, token names, prop names that match existing patterns
- **Migration path**: How to refactor existing uses to consume the new shared versions

**IMPORTANT**: Design systems grow incrementally. Extract what is clearly reusable now, not everything that might someday be reusable.

## Step 4: Extract & Enrich

Build improved, reusable versions:

- **Components**: Clear props API with sensible defaults, proper variants for different use cases, accessibility built in (ARIA, keyboard navigation, focus management), documentation and usage examples
- **Design tokens**: Clear naming (primitive vs semantic), proper hierarchy and organization, documentation of when to use each token
- **Patterns**: When to use this pattern, code examples, variations and combinations

## Step 5: Migrate

Replace existing uses with the new shared versions:

- **Find all instances**: Search for the patterns you extracted
- **Replace systematically**: Update each use to consume the shared version
- **Test thoroughly**: Ensure visual and functional parity. Without a browser, run the project's typecheck and build, and grep the migrated call sites for the raw values you replaced
- **Delete dead code**: Remove the old implementations

## Step 6: Document

Update design system documentation:

- Add new components to the component library
- Document token usage and values
- Add examples and guidelines
- Update any Storybook or component catalog

**NEVER**:
- Extract one-off, context-specific implementations without generalization
- Create components so generic they are useless
- Extract without considering existing design system conventions
- Skip proper TypeScript types or prop documentation
- Create tokens for every single value (tokens should have semantic meaning)
- Extract things that differ in intent (two buttons that look similar but serve different purposes should stay separate)

