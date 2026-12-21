# Untrusted input checks

Each check follows a value from a request, header, cookie, uploaded file, stored user field or outside response to an operation that trusts it. Trace the value back before flagging; a constant or a server-chosen value is not untrusted.

## Code or commands built from input

`eval`, `new Function`, a script engine, or a shell command string receives a value from outside. This is remote code execution; there is no mild form.
- **Leave it** for build-time constants, argument-list process calls that use no shell (`execFile`, `spawn`, `ProcessBuilder` with separate arguments), and a restricted expression parser instead of the language runtime.

## SQL built from strings

A query joins or interpolates input into SQL text.
- **Leave it** for bound parameters, an ORM's parameterized filters, and table or column names checked against a fixed list first.

## File paths built from input

A read, write or open joins a base folder with an input value. `..` segments or an absolute path escape the base.
- **Leave it** when the resolved path is confirmed to sit inside the base, when the input only selects from an internal map, or when storage with its own access control serves the file.

## Server-side requests to a chosen host

The server fetches a URL whose host comes from input or from a stored field a user set (webhook targets, avatar URLs, import-from-URL, a custom base URL). Inside a cloud network this reaches metadata endpoints, private services and localhost.
- **Check:** whether the host is checked against an allowed list on the URL actually fetched; whether the scheme is limited to `http` and `https`; whether private, loopback and link-local addresses are refused after DNS resolution; whether redirects are followed past the check.
- **Leave it** when the host is a constant or comes from configuration and only a path segment comes from input.

## Redirects to a chosen host

A redirect target comes from a `next` or `returnTo` parameter, a form field or a body without a host check, so a trusted login page forwards users to a lookalike site.
- **Leave it** when the target must be a same-site path starting with a single `/`, when its host is checked against an allowed list, or when the value comes from a flow the server controls.

## Regular expressions built from input

Input compiled as a pattern allows catastrophic backtracking or pattern injection.
- **Leave it** when the input is escaped as a literal, matched against an allowed list, or bounded in length and run on a linear-time engine.

## Parsing that throws on bad input

`JSON.parse` or a similar parser runs on outside input with no error handling, so malformed input becomes a server error or an unhandled rejection.
- **Leave it** when an error handler returns a proper response, when the framework's body parser already handles bad input, or when the same service wrote the value moments earlier.

## Identifiers put into URLs unencoded

An identifier from input is concatenated into a URL path or query, so `/`, `?`, `&` or `#` in it change which resource is called.
- **Leave it** when the value is encoded per segment or set through a URL query-parameter API.

## Raw HTML from input

Markup from input, an API response or unsanitized markdown is inserted as HTML (`dangerouslySetInnerHTML`, `innerHTML`, `v-html`).
- **Leave it** when a sanitizer runs immediately before, when the value is a literal in the component, or when the markdown renderer has raw HTML turned off.

Adapted from the injection and input-handling lenses of OpenQodex (openqodex/openqodex, Apache-2.0); principles restated in this skill's words.
