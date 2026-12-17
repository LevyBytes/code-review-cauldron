# Swift persistence, privacy, purchases, networking and security rules

#### Persistence and Data Integrity (SwiftData / Core Data)
- Persistence writes leaving stored state partially updated or inconsistent after failure.
- Schema or relationship changes without compatible migration handling for existing data.
- Relationship configuration changes causing orphaned objects, invalid references, or incorrect delete behavior.
- `@Query`/fetch predicates or sort descriptors matching incorrect data or causing avoidable expensive fetches.
- Cached or persisted values treated as authoritative when they can become stale and affect correctness.

#### Health and Privacy Data
- HealthKit access performed without required authorization handling or safe fallback behavior.
- Health or sensitive data written to logs, analytics, insecure storage, or plaintext persistence.
- Health claims introduced without required supporting source or compliance basis.
- Health queries, observer queries, or background delivery registrations missing lifecycle handling, causing missed updates or unnecessary resource use.

#### Purchases and Entitlements
- Purchase, restore, or entitlement state failing to handle pending, offline, or verification outcomes.
- Transaction listeners missing, incorrectly scoped, or failing to consume verified transactions.
- Paywall or entitlement UI using stale state instead of canonical entitlement state.
- Trial, restore, or purchase error paths granting or revoking entitlement incorrectly.

#### Combine and Reactive Streams
- Combine subscriptions causing ownership cycles or continuing after intended lifecycle.
- UI updates delivered without required scheduler guarantees (`receive(on:)`/equivalent), causing incorrect thread execution.
- Expensive upstream work executed on inappropriate schedulers where it blocks UI or causes latency.
- Streams without cancellation/backpressure handling where unbounded work or memory growth is possible.

#### Networking
- Authentication tokens, credentials, or sensitive data exposed through logs, storage, or requests.
- Signed/authenticated URLs with bypassed expiry, validation, or authorization checks.
- Retry logic causing request storms or missing backoff for transient failures.
- Cache handling serving stale or unauthorized responses.
- Disabled transport protections or weakened certificate validation where an existing security boundary depends on it.
- Client-controlled identity, authorization, or payment values trusted without server validation.

#### Web Views, Deep Links, and External Input
- WKWebView JavaScript bridges accepting unvalidated messages or exposing privileged actions.
- Navigation handlers allowing untrusted URLs or schemes without validation.
- Deep-link inputs changing authenticated state or sensitive actions without validation.

#### Performance and Resource Usage
- Expensive synchronous work on the main actor/thread blocking interaction.
- Repeated expensive work on frequently executed paths causing measurable regressions.
- Unbounded memory growth from collections, caches, tasks, streams, or retained objects.
- Inefficient algorithms on demonstrably large collections causing user-visible slowdown.

#### Security
- Secrets, credentials, tokens, private keys, or sensitive user data added to source, logs, fixtures, or insecure storage.
- User-controlled input passed into executable contexts, unsafe URLs, queries, or commands without validation.

#### Unsafe Interoperability
- Unsafe pointer, buffer, or memory APIs used without guaranteed lifetime or bounds.
- Objective-C/C bridging violating ownership, nullability, or lifetime assumptions.

#### Testing Correctness
- Tests relying on arbitrary sleeps or timing delays instead of async expectations or direct awaiting.
- Tests not exercising changed behavior paths where regressions are likely.
- Tests sharing mutable global state causing isolation failures.
- Async tests leaving tasks running after completion.
- Assertions that cannot fail for the regression they intend to detect.
- Tests depending on uncontrolled environment state (network, time, locale, global persistence) where isolation is required.

Applies to `**/*.swift`. Source: Open Code Review, `internal/config/rules/rule_docs/swift.md`, lines 47 to 105, Apache-2.0, copied word for word.
