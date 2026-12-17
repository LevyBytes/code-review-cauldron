# Scala equality, numeric, exception and boundary rules

#### Equality, Hashing, Ordering, and Key Stability

- `equals` is overridden without a compatible `hashCode`, so equal objects can occupy different hash buckets
- An equality implementation violates reflexivity, symmetry, or transitivity, especially across an open inheritance hierarchy; require `canEqual` only where subclass equality can break those laws
- A field participating in equality or hashing is mutated after the object is inserted into a hash-based map or set, making later lookup or removal fail
- Array `==` or `equals` is used where element-wise equality is clearly intended; use `sameElements` or an appropriate array comparison for content semantics
- Values from unrelated domain types are compared with universal `==` and the comparison silently becomes always false after a refactor; Scala 3 strict equality can prevent this only when the project enables the relevant `CanEqual` policy
- An `Ordering` returns zero for values that must remain distinct, or disagrees with equality where callers rely on consistent sorted-map or sorted-set lookup and deduplication
- Do not request handwritten equality for case classes unless a field has special equality semantics, such as array content, or inheritance exposes a concrete law violation

#### Numeric Correctness

- A narrowing conversion such as `Long.toInt`, `Int.toByte`, or `Double.toFloat` can receive a reachable out-of-range or precision-sensitive value and silently truncates or loses precision
- Arithmetic, collection `sum`, counters, sizes, timestamps, or unit conversions can exceed the selected `Int` or `Long` range under established input bounds
- Integer division is used where the surrounding contract requires a fractional result, or promotion happens only after the division has already truncated the value
- Code tests a floating-point value against `NaN` with `==` or `!=` instead of using `isNaN`, making the intended test always false or always true
- Exact floating-point comparison controls tolerance-sensitive numeric behavior and reachable rounding makes equality unreliable; do not flag exact sentinels, integral values within the exact range, or bit-level protocols
- Decimal or financial input is first converted through `Float` or `Double`, or a `BigDecimal` operation uses a rounding context inconsistent with the stated precision contract
- A range uses inclusive `to` where an exclusive upper bound is required, or `until` where the endpoint must be included, making the boundary element incorrectly processed or skipped

#### Exceptions and Resource Safety

- A broad catch converts a meaningful failure into success, discards the cause, or catches interruption, fatal errors, or control throwables that should propagate; use `NonFatal` only when the contract is genuinely to handle all ordinary failures
- Code assumes `Try` catches every `Throwable` or that every throwable becomes a failed `Future`; `Try` catches only `NonFatal`, and a fatal throwable from a future can escape to the execution context or runtime and leave the future incomplete instead of producing an ordinary failed completion
- `Try.get`, `Failure.get`, or equivalent extraction is used where failure is reachable and callers expect recoverable propagation
- Files, streams, sockets, database handles, or other owned resources are not released on every early-return and exception path
- A lazy `Iterator`, `View`, `LazyList`, or `Stream` that still depends on a resource escapes and is traversed after the resource closes, or callback or asynchronous work can access the resource after its ownership scope closes
- Cleanup loses an operation failure, or owned resources are not closed in the required reverse-acquisition order; use an ownership abstraction with documented suppression and severity semantics, and verify which exception remains primary
- Do not flag resources transferred to a caller, framework, or manager that owns closure. `scala.util.Using` is available in Scala 2.13 and Scala 3; do not prescribe it to a Scala 2.12 source set without a compatible dependency or version-specific source

#### Interoperability and Unsafe Boundaries

- `asInstanceOf`, an erased generic cast, or `@uncheckedVariance` permits a reachable value that violates the assumed runtime type or a mutable write that violates the real element type
- An `asScala` or `asJava` adapter over a mutable Java or Scala collection is treated as an independent copy even though operations forward to the underlying collection; also account for immutable-to-Java wrappers whose mutation methods throw `UnsupportedOperationException`
- A Java API result with unspecified or nullable output is treated as non-null solely because its Scala type appears non-null; account for annotations and the project's explicit-nulls configuration
- Scala.js code invokes or casts untyped external data from `js.Dynamic` or undefined-bearing values without a check required by reachable runtime inputs, or declares a facade whose shape disagrees with the actual JavaScript API; do not demand per-call validation for ordinary use of a correctly declared facade
- Scala Native or JNI code lets a pointer, callback context, zone allocation, borrowed buffer, or native handle outlive its owner, or passes an incompatible size, layout, ownership, or callback signature
- Do not apply JVM, JavaScript, or native-runtime findings until the build establishes that the reviewed source set targets that platform

#### Published API and Compatibility

- In a library that declares binary compatibility, a public member is removed, renamed, hidden, or changed in JVM signature without the required compatibility plan or version boundary
- A public case-class parameter list changes generated `apply`, `unapply`, `copy`, and product shape in a way that breaks established downstream source, binary, serialization, or pattern-match contracts
- A new abstract trait member makes existing downstream implementations incomplete, or a change to a sealed hierarchy breaks consumers that the repository promises to keep source-compatible
- Do not report compatibility concerns for application-internal APIs or an explicitly breaking release; verify the project's compatibility policy, supported Scala lines, and tooling such as MiMa before reporting

#### Security and Dynamic Execution

- External data is interpolated into SQL, a shell command, a template, or executable code without parameterization or strict validation; verify whether a custom interpolator already provides the required escaping or binding
- Untrusted text reaches reflection, a compiler toolbox, a script engine, dynamic class loading, or deserialization that can instantiate or execute unintended code
- An external path used by an operation that promises confinement can escape the intended root through traversal, an absolute path, or symlink resolution; verify the operation's contract and symlink policy before reporting
- Secrets, tokens, private keys, credentials, or sensitive data are embedded in source or written to logs, exceptions, command arguments, or serialized diagnostics
- Security tokens, nonces, or cryptographic keys are generated with `scala.util.Random` or another predictable generator instead of a cryptographically secure source

#### Scala Test Correctness

- An asynchronous test starts assertions in a `Future` or callback but neither returns, awaits, nor registers that work through the test framework, allowing the test to pass before the assertions run
- A test result depends on callback order or on a fixed sleep being long enough; treat use of a global `ExecutionContext` as evidence only when scheduling or resource contention is shown to affect determinism
- `==`, `.equals`, or a framework assertion with reference-equality semantics is used for arrays where element-wise content semantics are intended; do not flag matchers that document deep array comparison
- Parallel tests mutate shared singleton, locale, clock, filesystem, or port state, or reconfigure or shut down a shared `ExecutionContext`, without isolation and cleanup that establish determinism

Applies to `**/*.{scala,sc}`. Source: Open Code Review, `internal/config/rules/rule_docs/scala.md`, lines 59 to 118, Apache-2.0, copied word for word.
