# Async and concurrency checks

Examples use JavaScript and TypeScript names; the same defects appear wherever code starts work it does not wait for, or runs a check and a write as two steps.

## A promise nobody waits for

An async call whose result is not awaited, returned, assigned, chained to a `catch` or marked deliberate (`void` in TypeScript). Its failure is lost or crashes the process, and later statements may run before it finishes.
- **Leave it** for calls marked deliberate, calls gathered into `Promise.all` or `allSettled`, and logging or telemetry calls whose failures may be dropped.

## An await inside a loop

A loop awaits a query or network call once per item, so time grows with the item count (N+1).
- **Leave it** when each step needs the previous result (paged cursors, chained workflows), when a rate limit or deliberate delay sets the pace, when the set is fixed and tiny, or when the loop only collects promises that one `Promise.all` then awaits.

## `Promise.all` over independent writes

`Promise.all` stops at the first rejection while the other operations keep running. Over independent side effects (inserts, webhooks, emails) the caller cannot tell which ones happened.
- **Flag** it unless each item has its own `catch` or the code uses `allSettled` and looks at each result.
- **Leave it** for reads, where every value is needed and all-or-nothing is the right behavior.

## An async handler with no error path

An HTTP handler awaits something that can throw, has no `try`/`catch`, and the framework does not turn the rejection into an error response. Express 4 leaves such a request hanging.
- **Leave it** when an async-handler wrapper forwards the error, when the framework routes rejections to its error handler (Express 5, Fastify, Hono), or when the body catches and answers.

## A repeated click

A button or link starts an async operation with no guard against a second start: no in-flight flag checked first, no `disabled` while pending, no library that removes duplicate requests. A double click sends two creates, two charges, or a late response that overwrites a newer one.
- **Leave it** when a library mutation hook or transition owns the in-flight state, or the element is disabled while pending.

## Check, then act

Code reads a row to decide whether to insert, update or delete, the read and write are not in one transaction, and no unique constraint enforces the rule. Two requests both pass the check and both write.
- **Leave it** when one transaction with a locking read or serializable isolation covers both, when the write is idempotent (`ON CONFLICT DO NOTHING`, `UPDATE ... WHERE col = old`), or when a unique index enforces the rule.

## An upsert that rewinds state

An upsert writes a fixed value to a status, stage, role, plan or tier column, or copies every inserted column into its update clause. On a replay, retry or webhook it moves rows that had advanced back to an earlier state, or overwrites fields other code wrote.
- **Flag** it unless the update skips those columns, a condition limits it to rows in the expected state, or the conflict does nothing. If a wrapper, trigger or default might guard it, read that before deciding; drop the finding when such a guard is plausible and you cannot rule it out.

## Configuration read before it is loaded

A module reads an environment variable at load time and uses it to build a client or config, while the entry point loads the `.env` file after imports have run. The value is empty in development.
- **Leave it** when the read is inside a function called after loading, when a comment documents the required import order, or when a bundler fills the value in at build time.

## An outbound call with no timeout

A server-side request to another host has no timeout or abort signal, so one slow upstream ties up request handlers and delays everything behind them.
- **Leave it** when a timeout or signal is set, when the project's HTTP wrapper applies a default, or for local sidecars whose timeouts the platform manages.

Adapted from the async, race, upsert and resilience lenses of OpenQodex (openqodex/openqodex, Apache-2.0); principles restated in this skill's words.
