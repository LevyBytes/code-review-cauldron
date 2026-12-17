# Objective-C ownership and object rules

> Favor precision over recall: report only defects demonstrable within the supplied review scope and relevant repository context. Do not infer retain cycles, nullability, thread use, or availability from names alone, and do not restate compiler or static-analyzer diagnostics unless the reviewed code creates a concrete runtime consequence.

#### ARC and Object Ownership

- A strong ownership edge completes a cycle that keeps an object graph alive after its intended lifecycle; verify both directions of the cycle rather than flagging every strong reference
- An object-valued `assign` or `unsafe_unretained` reference is dereferenced after the referenced object can deallocate, creating a dangling pointer; do not recommend `weak` unless the target and build mode support zeroing weak references
- A `weak` reference is the only reference to an object that must remain alive to complete required work, so the work can silently disappear before it runs
- In a file proven to use manual reference counting: a result owned through `alloc`, `new`, `copy`, `mutableCopy`, or `retain` is not released on every path, an autoreleased object is stored without retain/copy, or an owned object is over-released. Do not apply MRC rules to ARC-managed files
- A custom accessor or instance-variable assignment violates the declared `strong`, `weak`, `copy`, or MRC `retain` ownership contract; property attributes do not enforce semantics inside a hand-written setter
- `dealloc` leaves owned non-Objective-C resources, observation registrations, timers, or callbacks active after the object dies. Under ARC, do not request `[super dealloc]` or manual releases of Objective-C objects

#### Blocks, Callbacks, and Timers

- An escaping block stored by an object strongly captures that same object, directly or through another captured owner, completing a retain cycle
- `__block` is used as though it made an Objective-C object non-retaining under ARC; ARC retains object-valued `__block` captures unless they are explicitly weak
- A weak reference is converted to a strong reference outside the escaping block, so the block still captures and retains the object it was intended not to own
- Several reads of a weak capture must refer to the same live object for the operation to be valid, but the block does not first promote the capture to a strong local and use that local for all dependent reads
- An escaping block is stored by raw assignment in MRC, or by a custom setter that fails to honor a `copy` contract, allowing a stack block to outlive its scope
- An `NSTimer`, `CADisplayLink`, block-based observer, operation, or subscription retains its target/block while its owner retains the registration object, and no invalidation or ownership break occurs on every lifecycle exit
- An asynchronous completion applies stale state or updates an owner after that operation has been cancelled, replaced, or made irrelevant by lifecycle teardown
- Do not report a strong capture when the captured object does not own the block or other context proves there is no cycle

#### Properties and Encapsulation

- A delegate, data source, child-to-parent link, or callback owner is strong when the surrounding ownership graph proves that the other side already owns it
- An immutable value property such as `NSString`, `NSArray`, or `NSDictionary` is retained instead of copied when callers can pass a mutable subclass and later mutation would violate the property's snapshot contract
- A custom setter releases the old MRC value before safely retaining/copying an aliased new value, or invokes callbacks/KVO while the property is in a partially updated state
- Code treats an `atomic` property as protection for a compound invariant, a mutable pointee, or a read-modify-write sequence; atomic accessors do not make the owning object thread-safe
- Direct instance-variable mutation bypasses a custom setter whose validation, cache invalidation, observation, or ownership side effect is required for correctness
- A readonly API returns its internal mutable collection directly, allowing callers to mutate state that the class assumes it controls
- Do not report `nonatomic` by itself; require evidence that the property is accessed concurrently without other synchronization

#### Initialization and Object Construction

- An initializer uses the original receiver after `[super init...]` instead of assigning and checking the object returned by the superclass initializer
- A designated initializer skips the superclass's designated initializer, or a convenience initializer bypasses the class's designated initializer, leaving required inherited or local state unset
- A construction path, including an initializer, `initWithCoder:`, or factory method, returns an object without establishing invariants that other construction paths establish
- An initializer invokes an overridable method before the instance is fully initialized, and an existing or permitted subclass override can observe or act on partial state
- Initialization failure returns a partially usable object instead of `nil`, or a factory method silently substitutes a fallback that violates its documented failure contract
- A subclass inherits an initializer that cannot establish the subclass's mandatory state and does not override or mark that initializer unavailable
- Do not require an `init` override when the superclass initializer already establishes every invariant and the subclass adds no construction requirement

#### Nil, NSNull, and Object Semantics

- Messaging `nil` silently yields `nil`, zero, or `NO` in a path where that value is interpreted as successful or valid, masking a missing required object
- An `NSNumber *` is tested as a Boolean pointer, so `@NO` is treated as true; use `boolValue` when the contained value controls the branch
- `NSNull` from JSON, collections, or KVO is treated as `nil` or sent a domain-object selector, causing incorrect branching or an unrecognized-selector exception
- `==` or `!=` is used where semantic equality of strings, numbers, dates, or collections is required; do not flag identity comparisons that are intentional
- `NSNotFound` is narrowed, used in arithmetic, or passed into a range/index operation before it is checked
- A nullable result flows into a Foundation initializer, collection, attributed-string, or other API that requires a nonnull argument and raises an exception
- Do not report intentional nil messaging when the zero/nil result is explicitly the desired optional behavior

#### Foundation Collections, Strings, and Ranges

- A possibly nil object or key is inserted into an array, set, dictionary, or collection literal, causing an `NSInvalidArgumentException`
- A mutable collection is changed during fast enumeration, including mutation through an alias or callback invoked by the loop
- Code casts an immutable collection to a mutable type and mutates it instead of obtaining a mutable copy
- An index or `NSRange` can exceed the current collection/string bounds after filtering, asynchronous mutation, failed search, or unchecked external input
- `NSString.length` or raw `NSRange` offsets split a surrogate pair or composed character sequence in user-visible text where grapheme boundaries matter
- A C string returned by `UTF8String` is used after the temporary conversion buffer's lifetime, including after the surrounding autorelease pool drains; retaining the `NSString` alone is insufficient, so copy the bytes before the pointer escapes that context
- A pointer returned by `bytes` or another borrowed-buffer accessor is stored or used asynchronously after its owning object can deallocate or its mutable backing store can change
- A runtime-derived or user-controlled string is used directly as the format argument to `NSLog`, `stringWithFormat:`, or another variadic formatter rather than supplied as a value argument to a literal format such as `%@`
- A nonliteral format string and its arguments have incompatible types or widths, such as using fixed-width integer specifiers for `NSInteger`, `NSUInteger`, or `size_t`, causing undefined varargs reads

Applies to `**/*.m` (first line starts with a preprocessor or Objective-C keyword), `**/*.mm`. Source: Open Code Review, `internal/config/rules/rule_docs/objc.md`, lines 1 to 64, Apache-2.0, copied word for word.
