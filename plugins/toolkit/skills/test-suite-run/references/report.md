# report.html and report.md

Always use `suite.py report`. It fills the bundled HTML and CSS templates offline, using the
same result rows as Markdown. Below the title, HTML shows only the date of the latest
`runs[].at` in its recorded time zone, followed by metrics and results. Omit the date if no
valid timestamp exists. Keep analysis and rerun notes in Markdown only.
For measured checks add `measurements` rows with `case`, `metric`,
`value` including units, `criterion`, `environment` and `log` under the current runs directory.
Refresh these fields on rerun. Open the generated HTML as a local file. Never edit it by hand.

`suite.py report` writes the tables between `<!-- suite:begin -->` and `<!-- suite:end -->` and
leaves everything else in the file alone. You write the rest, in the language of `plan.json`'s
`lang`, above and below the block. Run it after the last ingest and triage, so the tables are final
and the file exists. In the coverage table, "has tests" counts items with a live case and "all
passing" counts those whose cases all pass. The level table counts `env` failures apart, because
those tests never ran. One table lists the tests that failed and were made to pass, with what was
changed and the source of the new expectation: read it once more as a reviewer would, since each
row is a place where a product bug could have been explained away. Leave the two marker lines as they are: the script refuses to write when
either is missing.

## Sections you write

Above the tables:

1. Name the target and selected levels. State what was left out and limit coverage claims to
   that selection. Count executed cases as passes plus product failures. Report environment
   failures and skips separately. Name every deferred type and why it did not run.
   Link raw evidence and show actual measurements, units, targets and criteria for measured checks. State the number of distinct product bugs.
2. Product bugs. One entry per bug, most severe first. Several failing cases with one cause are one
   bug.

   ```markdown
   ### BUG-01 이미 빌린 책을 다시 빌리면 500이 난다
   - 심각도: 높음
   - 위치: apps/api/src/loans/loans.service.ts:58
   - 재현: 회원이 같은 책에 POST /loans를 두 번 보낸다
   - 기대: 409 LOAN_DUPLICATE. 근거는 loans.service.ts의 중복 대출 검사
   - 실제: 500. unique 제약 위반이 처리되지 않고 올라온다
   - 러너 메시지: `assert 500 == 409`
   - 잡은 테스트: TC-045, TC-081
   ```

   Severity: high when it breaks permissions, loses or corrupts data, or moves money wrongly.
   Medium when a stated rule is not kept. Low when the effect is cosmetic or the intended behaviour
   is itself unconfirmed, and say which. Do not propose a patch. Say where and why.

Below the tables:

3. What was not tested and why: the excluded items and skipped cases in words, grouped by cause,
   with what would make each testable. Environment failures go here with what to install or start,
   and so do the cases that only record current behaviour, the failing tests no case maps to, and
   the line on what the suite does not attempt.
4. How to run it again: the command for each level, the services to start first, and where the
   result files go.
5. Changes made to the project: test files added by directory, dev dependencies installed,
   configuration and scripts changed, and by-products such as a new lock file or ignore entries.

On a later run, bring the whole file up to date: the sections describe the suite as it stands now.

## Before you finish

Every number in your prose matches the tables. Every failing case in the table belongs to a bug
entry or an environment note. The file reads correctly to someone who has not seen the chat.
