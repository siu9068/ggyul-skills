# Release video mode

A short "what's new" film for one release, built from the project's own history. Use it when the user
asks for an update or release video ("v1.3 업데이트 영상", "이번 릴리스 영상", "changes since last
tag"), and run the normal stages with these differences.

## Find what changed

1. Range: what the user named (a tag, two tags, a PR list), else the last tag to `HEAD`
   (`git describe --tags --abbrev=0`). Say the range you used.
2. Collect: `git log --no-merges --format='%h %s' <range>`, the matching section of a CHANGELOG or
   release notes file if the project has one (fastlane `release_notes.txt`, `CHANGELOG.md`), and merged
   PR titles with `gh pr list --state merged --search "merged:>=<date of range start>"` when `gh` works.
3. Keep only what a user would notice: features and visible fixes. Drop `ci`, `chore`, `refactor`,
   `test`, `docs`, dependency bumps and internal renames, whatever the commit prefix says.
4. Pick two to four changes. More than four turns into a list nobody watches; put the rest on the end
   card as one line.

## Shape

20 to 35 seconds. A hook with the version and the single biggest change, one scene of real footage per
change (5 to 7 s each, the flow that shows it), an end card with the version, the rest-of-changes line
and the call to action. The brief's other answers (aspect, languages, narration) apply as usual.

## Claims

Every change shown gets a claim whose source is the commit: `"source": "git:<hash>"`, with `evidence`
a phrase from the commit subject or body. A number on screen ("2x faster", "3 new games") still needs a
file source that proves the number; a commit message saying it is not proof.

## Footage

Record each change's flow on the release build (or `HEAD`), with the same recording rules. When the
change is visual, a before and after pair works well: record the previous tag too (in a worktree, never
by checking out over the user's working copy) and split the frame.
