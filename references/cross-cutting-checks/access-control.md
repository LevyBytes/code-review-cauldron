# Access control checks

Each check asks whether a request can do or see more than its caller is allowed to. Before flagging a missing guard, read one level up: the router, the base controller, the module decorator, or the security configuration may apply it.

## A state-changing route with no authentication

A new POST, PUT, PATCH or DELETE route (in Spring, `@PostMapping` and its siblings) has no authentication middleware or annotation, and its body never reads the signed-in user.
- **Leave it** for routes that are public by design (signup, login, reset request), webhooks that check a signature, signed short-lived URLs, and routers or apps that apply authentication to every route.

## A role taken from the request

A role, permission, admin flag, plan or tier comes from the request body, query or form and is used in an authorization check, saved to a record, or copied into a token.
- **Leave it** when an earlier check confirms the caller is an admin and the value is checked against an allowed list, or when the value only picks a route or filter, not a permission.

## An object fetched by id without an owner check

A handler loads a record by an id from the URL and returns or changes it without confirming the caller owns it or may see it. Sequential ids make the gap trivial to exploit, and random ids do not close it: links leak.
- **Leave it** when the query is scoped to the caller, when a policy or row-level security check runs, or when the resource is public by design.

## Request fields spread over a stored record

A request object is spread or merged into a record before saving (`{...existing, ...input}`, `update(data: req.body)`), so a caller can set fields such as `id`, owner, role, billing ids or timestamps.
- **Leave it** when an allowed-field pick or a strict schema that rejects unknown keys runs first, when both objects come from the server, or when the result is never stored and extra fields are allowed.

## Authentication endpoints with no rate limit

A login, signup, password reset, one-time code or magic-link endpoint has no rate limiter, inviting credential stuffing, code guessing and email flooding.
- **Leave it** when a limiter is attached, when the repository documents throttling at the edge, for signed webhooks, or when an external identity provider owns the flow.

## Secret comparison that leaks timing

A password, token, signature, HMAC or API key is compared with `==`, `===`, `equals` or `strcmp`, which stop at the first differing byte.
- **Leave it** for constant-time comparison functions, password-hash `compare` functions, and checks against an empty or missing value.

## OAuth scopes wider than their use

An integration requests a scope that no call in it needs. A leaked token then reaches data the product never touches.
- **Check first:** quote the scope declaration, list every provider call the integration makes with file and line, and map each scope to the calls that need it from the provider's scope documentation.
- **Flag** each scope with no call behind it, one finding per scope, citing the call list as evidence.
- **Leave it** when the provider offers nothing narrower, or when a feature flag or unreleased path uses the scope.

Adapted from the authorization lenses of OpenQodex (openqodex/openqodex, Apache-2.0); principles restated in this skill's words.
