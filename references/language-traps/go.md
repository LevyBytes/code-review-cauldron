# Go traps

Code that looks right at a glance and is not. Each entry names the trap; the fix usually follows once it is seen.

- **Loop variables captured by goroutines.** Before Go 1.22, `for _, v := range xs { go func() { use(v) }() }` shares one `v` among all goroutines; check the module's Go version, or pass `v` as an argument.
- **Typed nil in an interface.** A nil `*T` stored in an interface, including an `error` return, is not `== nil`.
- **`defer` arguments are evaluated at once.** `defer log.Print(time.Now())` records the time the `defer` line ran, not the time the function returned.
- **Errors from a deferred `Close`.** `defer f.Close()` drops the error; when `Close` flushes writes, that error matters.
- **A return before the `defer`.** Returning between acquiring a resource and its `defer` cleanup leaks it.
- **`err` shadowed by `:=`.** `if x, err := f(); ...` declares a new `err` inside the block; the outer `err` checked later never sees it.
- **Slices share their backing array.** Writing to `b := a[2:5]` changes `a`; copy when the two must be independent.
- **Value receivers.** A method with a value receiver cannot change the receiver, and copies any `sync.Mutex` inside it, so the lock protects nothing.
- **A sentinel error that fails everything.** `if err != nil { return err }` also returns on an error value that should degrade gracefully, such as a limit-reached sentinel.
- **A method returning a fresh object instead of its receiver.** Callers then record logs or options on an object nobody else holds.
- **A nil guard lost in a refactor.** A new shared helper dereferences a request the old code checked for `nil` first.
- **Trace ids no longer logged.** A refactor stops copying the trace, span or request id from the context into log fields, and request tracing breaks silently.

Applies to Go files, beside [the Go rules](../application-languages/go.md). Adapted from the framework footgun list of Mira (miracodeai/mira, Apache-2.0); principles restated in this skill's words.
