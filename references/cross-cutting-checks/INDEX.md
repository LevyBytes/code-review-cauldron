# Cross-cutting checks

Defect patterns that cross languages and file types. Open the pages that match what the change touches, beside the file's own rule pages. Each check says when to flag and when to leave it; a match alone is never a finding, so trace it as [tracing a file](../review-method/tracing-a-file.md) says.

- Open when a change replaces lines, alters a returned shape, edits configuration, schemas or docs, adds state a user can change, or adds a migration. [Change shape](change-shape.md).
- Open when a change adds async calls, loops over queries, handlers, buttons that start requests, read-then-write logic, upserts, environment reads or outbound HTTP calls. [Async and concurrency](async-and-concurrency.md).
- Open when a change adds or edits routes, role or permission handling, lookups by id, record updates from request data, login or reset flows, secret comparisons or OAuth scopes. [Access control](access-control.md).
- Open when input from a request, upload, stored user field or outside response reaches code evaluation, a shell, SQL, a file path, an outbound request, a redirect, a regular expression, a parser, a URL or raw HTML. [Untrusted input](untrusted-input.md).
- Open when a change generates tokens or ids, hashes or signs data, verifies JWTs, sets cookies or CORS, logs errors or personal data, or adds PostgreSQL functions and grants. [Secrets, cryptography and transport](secrets-crypto-and-transport.md).
- Open when a change loads, saves, counts, limits, formats, retries, guards or parses state: partial loads treated as complete, counts that disagree with lists, limits checked once, buffers against the longest input, side effects before a failing check, status overwrites, retries that keep failure state, guards on one path only, markers read from echoed text, errors before the reporting block, or identity not rechecked. [State and data integrity](state-and-data-integrity.md).
- Open when a change edits React components, hooks or interactive controls. [React and interface](react-and-ui.md).
