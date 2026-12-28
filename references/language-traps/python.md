# Python traps

Code that looks right at a glance and is not. Each entry names the trap; the fix usually follows once it is seen.

- **Mutable defaults.** `def f(items=[])` shares one list across every call.
- **Shared values from `dict.fromkeys`.** `dict.fromkeys(keys, [])` gives every key the same list; build the dict with a comprehension.
- **`is` for values.** `is` compares identity. Small-integer and string caching make it pass sometimes; compare values with `==`.
- **Truthiness on numbers.** `if rate:` or `if count:` treats a valid `0` or `0.0` as missing; use `is not None` when zero is allowed.
- **Checking one value, using another.** A guard tests an outer value such as `source` or `config`, while the code below uses a value derived from it, such as `resolved_source` or `effective_config`.
- **Broad exception handlers.** A bare `except:` also catches `KeyboardInterrupt` and `SystemExit`; `except Exception` hides ordinary bugs. Catch the exceptions the code expects.
- **`hash()` as a stable key.** String hashes change between processes; use `hashlib` for cache keys and ids that must persist.
- **Async functions passed to sync helpers.** A coroutine function handed to `map`, a callback hook or another sync helper is never awaited; await inside a loop or gather the coroutines.
- **Negative indexes on Django querysets.** `qs[-1]` and `qs[:-1]` raise; order the queryset and use `.first()` or `.last()`.

Applies to Python files, beside [the Python rules](../application-languages/python.md). Adapted from the framework footgun list of Mira (miracodeai/mira, Apache-2.0); principles restated in this skill's words.
