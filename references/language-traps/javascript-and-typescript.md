# JavaScript and TypeScript traps

Code that looks right at a glance and is not. Each entry names the trap; the fix usually follows once it is seen.

- **Async callbacks in `forEach`.** `items.forEach(async x => ...)` does not wait for any of them; use `for...of` with `await`, or `Promise.all(items.map(...))`.
- **A missing `await`.** An unawaited call returns a promise, which is always truthy and never throws where the caller expects.
- **Zero, empty and false treated as missing.** `if (count)` skips `0`, and `value || fallback` replaces `0`, `''` and `false`. Use `!= null` checks or `??` when only `null` and `undefined` mean missing.
- **Loose equality.** `==` converts types (`'0' == false`, `null == undefined`); use `===` unless conversion is wanted.
- **Key order.** Object keys that look like integers are listed first in numeric order, before string keys in insertion order.
- **Casts that assert.** `x as Foo` and the non-null `x!` silence the type checker without checking anything at runtime; flag them on values that can really be another type or nullish.
- **`Promise.all` does not cancel.** It rejects on the first failure while the others keep running; use `allSettled` or explicit cancellation when partial work needs cleanup.
- **Destructuring an empty array.** `const [first] = list ?? []` gives `undefined` for `[]`, and `first.prop` throws; `?? []` guards only against `null`.
- **A lookup that compares a value with itself.** `items.find(x => x.id === id)` in a branch where `id` is already known to be absent, or is itself the thing sought, never matches, so the fallback is dead code.
- **An interface parameter an implementation ignores.** When an interface method gains a parameter, an implementation that still declares fewer parameters compiles and silently drops the new value.

Applies to JavaScript and TypeScript files, beside [the JavaScript and TypeScript rules](../application-languages/javascript-and-typescript.md). Adapted from the framework footgun list of Mira (miracodeai/mira, Apache-2.0); principles restated in this skill's words.
