# Tokenization Backlog

<!-- Seeded by screen-creator-bootstrap from the design harvest. Fill every row from the scan, not from
     taste. Delete this comment once filled. -->

**Who applies this: `component-checker`, at its Step 4, on fixes the user approved.** The bootstrap that
wrote this file does not edit application code — it reads the repo and writes documentation, so that
every change to the codebase stays something a person chose. Run:

```
component-checker  →  check 2 (token drift)  →  approve rows  →  Step 4 applies them
```

Apart from rows whose Notes record a failed contrast ratio, which are findings, nothing here is a
defect. These are values the code uses consistently enough to deserve a name; the
project worked fine before this file existed and will work fine if the list is never worked down. It is
a list of decisions available to make, in the order they pay off.

## Colors

| Raw value | Files | Proposed token | Notes |
|-----------|-------|----------------|-------|
| | | | |

Contrast is **measured**, never estimated — `node docs/design-system/contrast.js "#616e7c" "#ffffff"`.
A pair that fails AA (4.5:1 body, 3:1 large text and focus) is a finding, not a proposal: record the
measured ratio in Notes and say so, rather than promoting the value to a text token.

## Spacing, radius, type

| Raw value | Files | Proposed token | Notes |
|-----------|-------|----------------|-------|
| | | | |

## Repeated class clusters / unextracted components

A class string copy-pasted across files is usually an unnamed token *and* a missing component. Record
both readings — `component-checker`'s duplicate-role check (check 1) handles the component half, its
token-drift check (check 2) the value half.

| Cluster | Files | Reads as | Candidate |
|---------|-------|----------|-----------|
| | | | |

## One-offs — recorded, not promoted

Values used in a single file. They are here so the count is visible, not because they should become
tokens: one use is one decision, and the threshold for a shared name is a second file — the same bar the
pair uses to promote a component at its second call site. A one-off that gains a second call site moves
up to the tables above.

| Raw value | File | Notes |
|-----------|------|-------|
| | | |
