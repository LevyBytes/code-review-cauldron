# Secrets, cryptography and transport checks

## Predictable randomness for secrets

A non-cryptographic generator (`Math.random`, `java.util.Random`, Kotlin's `Random`, Python's `random`) makes session, reset, verification or magic-link tokens, API keys, invite or one-time codes, CSRF tokens, nonces, or ids that grant access. Its output can be predicted.
- **Leave it** for jitter, backoff, A/B buckets, animation, ids where only collisions matter, and tests.

## Broken hashes for security

MD5 or SHA-1 hashes a password, derives a key, or signs or verifies a token. Passwords need a slow password hash (bcrypt, scrypt, Argon2); keys need a key-derivation function; signatures need HMAC with SHA-256 or stronger.
- **Leave it** for cache keys, ETags and content addresses, and for protocols an outside system fixes to these hashes.

## Token verification without an algorithm list

A JWT is verified without an explicit list of allowed algorithms, so a library or version with permissive defaults accepts `none` or an algorithm switch.
- **Leave it** when a concrete list is passed (and does not contain `none`), when the key object fixes the algorithm, or when a wrapper enforces it.

## Session cookies without protection

A session, auth, refresh or CSRF cookie is set without `HttpOnly`, `Secure` or `SameSite`.
- **Leave it** for a CSRF cookie that must be script-readable (still needs `Secure` and `SameSite`), for local development settings gated by environment, and when a wrapper applies these attributes by default.

## CORS that trusts every origin with credentials

CORS echoes the request's origin, or allows any origin, together with credentials.
- **Leave it** for a fixed list of origins, for responses without credentials, and for public read-only APIs that never read cookies or authorization headers.

## Secrets logged on error paths

An error handler logs a whole request, headers, config or client object that carries tokens, keys or passwords.
- **Leave it** when only the message, status, method, path or user id is logged, or when a redaction layer on the call or in the logger setup removes secrets.

## Personal data in URLs or logs

An email, phone number, national id, name, address or birth date goes into a URL, or into a log without redaction. URLs end up in proxy logs, browser history, referrer headers and analytics.
- **Leave it** when the value travels in a request body, when a redactor runs, when only an internal id or hash is logged, or for an internal-only URL with a documented reason.

## Database functions with escalated rights

In PostgreSQL migrations, including Supabase:
- A `SECURITY DEFINER` function with no pinned `SET search_path` lets a caller substitute objects and run them with the owner's rights. Major.
- A new or replaced function exposed through an API layer keeps the default `EXECUTE` grant to `PUBLIC`, unless the migration revokes it, the function returns only public data, or a repository-wide rule revokes it for every function.
- A query expected to return one row fails with an error when the row is missing and surfaces as a server error, unless the row is known to exist or the code handles the no-row case.
- `COMMENT ON FUNCTION` names the function without the schema used in its `CREATE`, and fails when the search path differs. Minor.

Adapted from the cryptography, transport and database lenses of OpenQodex (openqodex/openqodex, Apache-2.0); principles restated in this skill's words.
