# What a feature needs beyond its kind

The gate asks each item for a happy case and one other. That is not enough for most features. After
the cases the kind requires, go down this list and add the cases for every row the item matches.
Put each at the lowest level that can show it.

| The item | Cases it needs |
|---|---|
| Lists or searches | Page boundaries with no item repeated or lost across pages, an empty result, each filter and one combination, the sort order, a page size over the maximum |
| Creates or changes data | Each validation rule refused, nothing changed after a refusal, the same request sent twice, two requests at once where a uniqueness or stock rule exists |
| Takes a file | Over the size limit, a wrong type, an empty file, cleanup after a failed upload |
| Signs in or checks a token | Expired, malformed, revoked, refreshed, and one user reaching another user's or tenant's data |
| Limits a rate or a quota | The last allowed call, the first refused one, recovery after the window |
| Runs in the background (job, event, webhook) | Success, a retry after failure, the same message delivered twice, the final failure path, a webhook with a bad signature |
| Caches | A hit, a miss, invalidation after a write, one user never served another's entry |
| Calls an external system | Timeout, error status, malformed body, and that a retry does not repeat a side effect |
| Maps errors for callers | Each documented error code reaches the caller with its status, and an unexpected error does not leak internals |
| Has a database table (`data`) | Each unique, foreign key and not null constraint refused by the real engine, the migrations applied to an empty database, and the newest migration applied on top of the one before it |
| Reads a setting (`config`) | The default, a set value, a missing required value, an invalid value, and both sides of a flag |
| Is a screen | Loading, empty, error and retry states, the main action by keyboard, a form's validation messages, and dates, numbers and time zones where the app has more than one locale |
| Is a mobile screen | A permission refused, offline and recovery, a deep link, return from the background |
| Publishes a schema others depend on (OpenAPI, proto, event schema) | The response or message matches the published schema, checked against the schema file |

A row that does not apply needs nothing. A row that applies and gets no case is a gap: write the
case, or record why not in `open_questions`.
