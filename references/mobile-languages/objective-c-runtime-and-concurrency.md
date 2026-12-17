# Objective-C runtime and concurrency rules

#### Protocols, Delegates, and Selectors

- An `@optional` protocol method is sent to a non-`nil` object without first verifying `respondsToSelector:`, making an unimplemented selector reachable
- A weak or concurrently replaceable delegate is read once for `respondsToSelector:` and again for invocation, allowing a different object to receive the unchecked selector; hold one strong local across the check and call
- A class claims protocol conformance while a required method is a stub, returns a placeholder, or violates a required behavior visible in the protocol or its callers
- A target-action, notification, timer, callback, or `performSelector:` use supplies a selector with the wrong arity or an incompatible parameter/return ABI
- A method declaration and implementation use incompatible parameter or return types for the same selector, and runtime dispatch can therefore pass or interpret values incorrectly
- A framework class, selector, constant, or enum case introduced after the verified minimum deployment target is reachable without an availability guard or supported fallback; name the exact platform version when reporting it
- `conformsToProtocol:` is used in place of `respondsToSelector:` before an optional method call; protocol conformance does not guarantee that optional methods are implemented
- Do not report optional protocol methods that are guarded by a wrapper or forwarding implementation verified in the repository

#### Categories and Runtime Modification

- A category on a class defined in this repository implements a selector that the original class, a superclass, or another category on the same class also implements, so which implementation runs is undefined; confirm the collision with `code_search` before reporting it
- A category on a framework class implements a selector that the framework itself already defines, which Apple documents as undefined behavior; `code_search` cannot see the SDK, so treat the override itself as the reportable signal and never read an empty search result as proof that no collision exists
- A category declares a property but provides neither accessors nor associated storage, making the property compile as a declaration but fail when messaged
- Associated-object storage uses a key already used for a different value, or an association policy that conflicts with the value's required ownership or thread behavior
- Method swizzling can execute more than once, so repeated exchanges toggle or corrupt the installed behavior; one-time installation must be explicit
- Swizzling an inherited method exchanges an implementation on the superclass rather than isolating the change to the intended subclass
- A `+load` hook waits for work that cannot run until image loading completes, acquires a lock that initialization can re-enter, or depends on category/class load order
- A cast of `IMP` or `objc_msgSend` does not exactly match the method's calling convention, parameter types, and return type
- Do not report categories or swizzling merely because they are used; identify the concrete selector collision, global side effect, or ABI/lifecycle failure

#### Core Foundation and C Interoperability

- A Core Foundation result returned under the Create Rule, for example by a function whose name contains `Create` or `Copy`, is neither released nor transferred on every exit path
- A non-owned Core Foundation result returned under the Get Rule is released or transferred as though owned, or is used after the owner that guarantees its lifetime can disappear
- `__bridge_retained`/`CFBridgingRetain` is not balanced by a release, or `__bridge_transfer`/`CFBridgingRelease` is followed by another release of the same ownership
- A plain `__bridge` pointer escapes beyond the Objective-C object's lifetime even though no ownership was transferred
- A C callback's function-pointer type has an incompatible signature or calling convention, so the caller and callback disagree about argument or return-value representation
- A callback context or another stored `void *` uses the wrong bridge/retain convention, leaving a dangling Objective-C object or leaking a retained context
- A C API receives a stack address, temporary buffer, or borrowed Foundation bytes that can outlive the backing storage during asynchronous use
- A buffer length, element count, or struct layout passed across the C boundary is computed in the wrong unit or with a narrowing conversion, allowing out-of-bounds access
- Do not request ownership changes without first applying the called API's documented Create Rule or Get Rule and its callback-context contract

#### Error Handling and Exceptions

- A caller reads an `NSError *` without first checking the method's primary `BOOL`, object, or sentinel return value, so a stale or unspecified error controls behavior
- An implementation writes through an `NSError **` without checking whether the caller passed `NULL`
- A failure return is ignored and the code continues with nil, partial, or stale output as though the operation succeeded
- A method reports success while also setting an error, reports failure without the error required by its contract, or invokes a completion with contradictory result/error values
- An `@catch` block swallows an exception and continues with potentially corrupted state, or catches programmer exceptions as though they were ordinary recoverable errors
- Recoverable I/O, validation, or service failures are converted into exceptions across an API that otherwise uses `NSError` or explicit result values
- Wrapping an error discards the domain/code or underlying error that existing callers use to choose recovery behavior
- Do not report an unused optional `NSError` detail when the primary failure is handled completely and no caller needs the additional distinction

#### Concurrency, Queues, and Main-Thread UI Access

- Mutable state or a mutable Foundation collection is read and written from concurrently reachable queues without a single proven synchronization strategy
- UIKit or AppKit state is read or mutated from a background queue where the framework requires main-thread access
- `dispatch_sync` targets the current serial queue, including synchronously dispatching to the main queue from the main thread, causing a deterministic deadlock
- The main thread waits on a semaphore, operation, or condition whose completion is scheduled onto the main queue
- `@synchronized(lock)` can receive `nil`, in which case the critical section is not synchronized at all, or the lock object can be replaced so callers protect the same state with different locks
- A lock is held while sending an externally implemented Objective-C message or callback that can synchronously re-enter and acquire the same non-recursive lock
- `dispatch_group_enter` lacks a matching `dispatch_group_leave` on a return, error, or cancellation path, so group completion never fires
- A Core Data managed object or context crosses its confinement queue instead of using the context's queue and object IDs
- A long-running background loop creates many autoreleased objects without a scoped `@autoreleasepool`, causing memory growth until the thread or outer pool drains
- Do not infer concurrency from an asynchronous-looking method name; verify queue creation, call sites, or framework callback guarantees

#### KVC, KVO, and Notifications

- A string key/key path does not name a KVC-compliant property, including a stale literal left by a rename or refactor, causing the runtime lookup to raise an exception or silently target the wrong member
- `setValue:nil forKey:` can reach a non-object property without a valid `setNilValueForKey:` policy
- Direct ivar mutation bypasses automatic KVO notifications for a property whose observers are verified to require the change
- A setter or KVC mutation triggers automatic KVO while the same change is also wrapped in manual `willChange...`/`didChange...` calls, causing duplicate observations, or the manual calls are unbalanced on an exit path
- A derived observable property changes when one of its inputs changes, but its dependent keys are not registered and existing observers therefore remain stale
- Observer registration and removal use mismatched objects, key paths, contexts, or lifetimes, leaving a callback to a dead observer or removing another registration
- `observeValueForKeyPath:...` consumes unknown contexts instead of forwarding them to `super`, breaking observations installed by a superclass
- KVO change dictionaries are assumed to contain domain objects even though old/new nil values are represented by `NSNull`
- A block-based notification observer token is discarded or retained by an owner captured by its block, preventing correct removal or completing a retain cycle
- A notification callback performs thread-confined work without accounting for the posting thread on which notification delivery occurs
- Do not demand manual observer removal when the verified API and deployment runtime provide token-scoped or automatic teardown

#### Archiving and External Dynamic Input

- Data from an untrusted or replaceable source is decoded with unrestricted `NSKeyedUnarchiver` APIs instead of secure coding with an explicit allowed-class set
- A class claims `NSSecureCoding` support but decodes an enclosed object with untyped `decodeObjectForKey:` rather than `decodeObjectOfClass:forKey:` or `decodeObjectOfClasses:forKey:`, so the expected class is not constrained before object construction
- `initWithCoder:` accepts decoded types, ranges, enum values, or object graphs that violate invariants enforced by normal initializers
- Selector or class names derived from external input are passed to `NSSelectorFromString`, `NSClassFromString`, `performSelector:`, or runtime invocation without an allowlist, exposing unintended code paths
- Deserialization failure is replaced with a partially populated object that callers cannot distinguish from valid persisted state
- Do not report unrestricted decoding for data whose integrity and provenance are both established within the same trust boundary

#### Objective-C Test Correctness

- `XCTAssertEqual`/`XCTAssertNotEqual` is used to test value equality of Objective-C objects, so the test compares identity instead of using `XCTAssertEqualObjects`/`XCTAssertNotEqualObjects`
- An asynchronous test can finish before its completion assertions run, or fulfills its expectation before the behavior under test has completed
- A retain-cycle or deallocation test accidentally keeps an additional strong local reference, making its lifetime assertion incapable of detecting the regression
- A test expects an Objective-C exception for an API that reports ordinary failure through `NSError`, a Boolean, nil, or a sentinel, so it does not exercise the real failure contract

Applies to `**/*.m` (first line starts with a preprocessor or Objective-C keyword), `**/*.mm`. Source: Open Code Review, `internal/config/rules/rule_docs/objc.md`, lines 65 to 152, Apache-2.0, copied word for word.
