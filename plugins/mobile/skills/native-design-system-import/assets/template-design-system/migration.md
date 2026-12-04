# Tokenization backlog

Who applies this: `<platform>-component-checker`, at its Step 4.

<!-- Template from mobile:native-design-system-import. Marker protocol as in tokens.md. Fill rows
     from a code scan, not from taste. Delete this comment once no TODO( marker is left. -->

Raw values the code still hardcodes, and the token each should become. The skill that writes a row
does not edit application code for it: each fix is something a person approved at the checker's
Step 4. Nothing here is a defect except a row whose Status records a failed contrast ratio.

Status vocabulary, one per row: `open` (a proposal; write `(proposed)` after a token name that does
not exist yet), `one-off` (a value used in one file only: listed, not promoted until a second file
uses it), `applied` (with the change that applied it), `won't fix` (with the reason). A failed
contrast ratio goes in Status after the word, with both colors and the ratio on the line
(`open: #8A9A92 on #FFFFFF 2.95:1`).

## Android

Applied by `android-component-checker`.

TODO(android): rows from `android-screen-creator-bootstrap`'s design harvest over `ANDROID_ROOT`.

| Raw value | Files | Replace with | Status |
|-----------|-------|--------------|--------|
| | | | |

## iOS

Applied by `ios-component-checker`.

TODO(ios): rows from `ios-screen-creator-bootstrap`'s design harvest over `IOS_ROOT`.

| Raw value | Files | Replace with | Status |
|-----------|-------|--------------|--------|
| | | | |

## Import decisions

TODO(shared): written by native-design-system-import.

The import's ledger: conflicts between references and how they were settled, contrast fixes with
both values, roles left at a default because the references are silent, fonts substituted or not
loaded, and the values an existing theme held before the import replaced them. Append-only: a later
import that changes values adds a dated entry below the earlier ones and never edits them.
