# Nushell correctness rules

## 2. Correctness

### Type safety

- [ ] All exported commands have type annotations on parameters
- [ ] I/O pipeline signatures (`]: type -> type {`) match actual behavior
- [ ] Complex types use proper syntax: `record<name: string>`, `list<int>`, `table<col: type>`
- [ ] Optional parameters use `?` suffix: `name?: string`
- [ ] Optional params and typed named options without defaults are handled as `oneof<T, nothing>`; boolean switch flags remain `bool`
- [ ] Rest parameters typed: `...args: string`
- [ ] Runtime assignment annotations are valid under Nu 0.114's default `enforce-runtime-annotations`

### Error handling

- [ ] Fallible operations wrapped in `try/catch`
- [ ] External commands checked with `complete` when exit code matters
- [ ] Tests do not assert raw nested-Nu diagnostics without normalizing ANSI, PTY wrapping, and `|` gutters
- [ ] `catch` blocks include meaningful error context (not empty)
- [ ] `finally` used for cleanup side effects, not as the returned value
- [ ] `catch` blocks read `$err.details` for structured diagnostics, not removed `$err.json`
- [ ] Custom errors include `label` with `span` for good error messages
- [ ] No bare `error make {msg: '...'}` without span when metadata is available

### Null safety

- [ ] Optional record fields accessed with `?`: `$rec.field?`
- [ ] `default` used for fallback values: `$val | default 'N/A'`
- [ ] No bare field access on records from external/untrusted sources
- [ ] `$in` captured early with `let` when used multiple times

### Logic correctness

- [ ] `for` not used as final expression (returns null, use `each`)
- [ ] `mut` variables not captured in closures (will error)
- [ ] `source`/`use` paths are `const`, not `let`
- [ ] Long `if`/`else if` chains on one value prefer `match` unless `if` is clearer
- [ ] `if`/`match` expressions have `else`/`_` fallbacks when a non-null output is required
- [ ] `each` not used on single records (use `items` or `transpose`)
- [ ] `parse` gets `lines` first when line-by-line parsing of stream input is intended
- [ ] Correct operator: `>` in non-pipeline context is comparison, not redirect
- [ ] Multiline custom command calls with named flags are one-line or wrapped in parentheses
- [ ] SemVer logic uses `into semver` / `into semver-range` / `semver bump`, not string surgery

### External commands

- [ ] External commands prefixed with `^` when name conflicts with builtins
- [ ] `find` (Nushell builtin) vs `^find` (Unix) distinction maintained
- [ ] `sort` (Nushell builtin) vs `^sort` (Unix) distinction maintained
- [ ] Arguments to external commands separated (not concatenated strings)
- [ ] Format strings passed to external commands use double quotes for simple escapes, or `char tab` / `char nl` when interpolation is needed

---

Applies to `**/*.nu`. Source: Open Code Review, `internal/config/rules/rule_docs/nushell.md`, lines 51 to 103, Apache-2.0, copied word for word.
