# Scala absent value, collection, future and initialization rules

#### Scala Review Principles

> Favor precision over recall: report only defects that are likely real in the changed code and its reachable context. Treat correctness, concurrency, resource-safety, and security findings as blocking; do not report style or idiom preferences.

Before making a version- or runtime-dependent claim, inspect the build configuration for `scalaVersion`, `crossScalaVersions`, compiler options, and the target platform. Verify whether the code uses the Scala standard library directly or an ecosystem abstraction such as an effect runtime, actor dispatcher, distributed collection, or framework-owned lifecycle. Do not replace the project's established abstraction with `Future`, `Option`, or a particular collection merely as a preference.

Use repository context to establish callers, value ranges, nullability, collection size, execution context, resource ownership, and initialization order. Do not duplicate compiler, linter, or static-analyzer diagnostics unless warnings are suppressed, are not fatal in the project, or the change demonstrates a concrete runtime consequence.

#### Null, Option, and Absent Values

- A value that can actually be `null`, especially from Java interop, uninitialized fields, deserialization, or legacy APIs, reaches member access, unboxing, pattern extraction, or another operation that assumes a non-null value
- `Some(nullableExpression)` preserves `null` as a present value and later code assumes the contained value is non-null; use `Option(nullableExpression)` only when `null` is intended to mean absence
- `Option.get` is called when `None` is reachable; do not report it when the same local path proves non-emptiness or the type or domain establishes the invariant
- `getOrElse(null)` or `orNull` moves absence back into Scala code and a reachable consumer assumes non-nullness; do not flag `orNull` at an interop boundary that explicitly requires `null`
- In Scala 3 code compiled with explicit nulls, `.nn` or `scala.language.unsafeNulls` bypasses a nullable type without a proven runtime check; do not assume explicit nulls is enabled merely because the project uses Scala 3
- Do not request replacing every nullable value with `Option`; confirm that the API can change and that `null` is not required by an interoperability contract

#### Collections, Iterators, and Laziness

- A partial collection operation such as `head`, `tail`, `last`, `init`, `reduce`, `min`, `max`, direct indexing, `Iterator.next`, or `Map.apply` on a map whose default is known to throw is used when an empty, missing, or out-of-bounds case is reachable and not guarded by a local invariant; account for `withDefault`, `withDefaultValue`, and an overridden `default` before reporting a missing key
- An `Iterator` is traversed by one operation and then reused as though it were a reusable collection, or the original iterator and a derived iterator are consumed independently even though they share traversal state
- The result of an immutable collection update or transformation is discarded where the code intends to mutate the original collection
- A `View`, `Iterator`, `LazyList`, `Stream`, `mapValues`, or `filterKeys` transformation contains side effects whose required timing or execution count is changed by lazy evaluation
- Code assumes a lazy view is a stable snapshot even though the underlying mutable collection can change, or assumes transformed values are computed only once; require materialization only when snapshot semantics are established
- A potentially infinite `LazyList` or `Stream` is fully forced by `size`, `sum`, `max`, sorting, strict conversion, or another whole-collection operation, causing non-termination or unbounded work
- A long-lived reference to the head of a `LazyList` or `Stream` retains an ever-growing memoized prefix in a path that continually forces new elements, causing demonstrable memory growth
- Repeated `List` indexing, `length`, or append inside a traversal creates quadratic work on a collection known to be meaningfully large; do not report complexity issues without evidence of scale or a hot path

#### Future, ExecutionContext, and Blocking

- Multiple callbacks mutate shared state while relying on callback registration order, or rely on sequential execution on an `ExecutionContext` and target that can run them concurrently; the `Future` API does not guarantee registration order, while actual concurrency depends on the execution context and platform
- `Await`, thread sleep, synchronous I/O, lock acquisition, or another blocking call runs on a bounded or latency-sensitive execution context where it can starve required work or deadlock progress
- Code assumes `blocking` will compensate for blocked threads on an execution context such as one backed by a fixed executor, even though compensation is implementation-dependent
- A synchronous execution context runs callbacks inline where correctness requires an asynchronous boundary, or recursive submission can exhaust the stack
- `map` produces a nested `Future` where callers require the inner completion or failure to be part of the returned operation; use `flatMap` or equivalent composition only when that contract is established
- A `Future` whose completion or failure matters is started and discarded, so failures are unobserved or shutdown proceeds before required work completes; do not flag intentional best-effort telemetry or explicitly supervised fire-and-forget work
- Code assumes a computation created with `Future.apply` is lazy or reruns when the returned `Future` is reused; `Future.apply` schedules its body at the call site and the returned future represents one completion. Do not infer eagerness for an arbitrary `Future` backed by a `Promise` or another abstraction
- Multiple legitimate contenders call `Promise.complete`, `success`, or `failure`, making every losing completion throw; use the corresponding `tryComplete`, `trySuccess`, or `tryFailure` operation, or establish single-writer ownership
- Do not flag bounded `Await` merely because it appears in a test or at a deliberate application shutdown boundary, and do not apply standard-library `ExecutionContext` advice to a framework dispatcher or effect runtime without confirming its contract

#### Pattern Matching, Exhaustivity, and Erasure

- A match has a reachable uncovered value, or a refutable `val` or assignment pattern can fail at runtime; identify the actual version-dependent failure, such as `MatchError` or `ClassCastException` for some Scala 2 typed bindings, and do not treat Scala 2 for-generator filtering as a thrown match failure
- A lowercase identifier intended to denote an existing stable value is written as a variable pattern, so it matches every value and makes later cases unreachable or behavior incorrect; confirm the intended constant from surrounding declarations before reporting it
- A generic type pattern such as `List[String]` is treated as if its erased runtime type checked the element type, allowing differently typed values through and causing an incorrect branch or later cast failure
- `runtimeChecked` or a scrutinee annotated with `@unchecked` hides a reachable uncovered case, or a type argument annotated with `@unchecked` hides an erased type test; `runtimeChecked` itself does not suppress unchecked type-test warnings. Do not report a suppression when the invariant is documented and established by nearby validation
- A catch-all case silently handles a known algebraic-data-type variant incorrectly after the variant set changes; do not demand removal of catch-all cases used intentionally for forward compatibility
- A non-local `return` inside an escaping or asynchronous closure is intended to return from an enclosing method after that method may have completed, or its control throwable is intercepted by broad exception handling; account for its deprecation in Scala 3.2 and later

#### Object Initialization and Lazy Values

- A superclass constructor calls an overridable method or reads an overridden `val` whose subclass field has not been initialized, yielding `null`, zero, false, or otherwise incomplete state
- A strict field initializer reads a later field in the same initialization sequence before that field is assigned
- `this` escapes from a constructor through a callback, registry, global object, or concurrent task and reachable code can observe partially initialized state
- A visible cycle among lazy values or nested objects can recurse indefinitely, overflow the stack, or deadlock during initialization; do not suggest `lazy val` as a universal initialization fix without checking for cycles
- A lazy initializer performs non-idempotent effects before it can throw, allowing a later access to retry initialization and repeat partial effects
- For Scala 3, account for whether `-Wsafe-init` is enabled; for Scala 2, `-Xcheckinit` adds runtime checks rather than making initialization safe. Do not restate an already-fatal diagnostic without additional impact

Applies to `**/*.{scala,sc}`. Source: Open Code Review, `internal/config/rules/rule_docs/scala.md`, lines 1 to 58, Apache-2.0, copied word for word.
