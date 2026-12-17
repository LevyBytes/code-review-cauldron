# Nushell Script Review Checklist

Comprehensive checklist for reviewing Nushell scripts. Check items in order of priority.

---

## 1. Security (Critical)

### Code injection

- [ ] No `nu -c $variable` with untrusted input
- [ ] No `source $variable` with runtime paths (must be `const`)
- [ ] No `run` of untrusted `.nu` script paths; `run` targets must be parse-time constants
- [ ] No `^sh -c`, `^bash -c`, or `^cmd.exe /C` with interpolated user input
- [ ] No `run-external` with user-controlled command names

### Path safety

- [ ] Existing user-provided paths validated with strict expansion + `path relative-to`; no string-prefix containment checks
- [ ] No raw `open $user_input` without path traversal guard
- [ ] `..` sequences in user paths detected and rejected
- [ ] Base directory enforcement for file operations

### Credential handling

- [ ] No hardcoded secrets in source code
- [ ] Credentials scoped with `with-env`, not set on `$env` directly
- [ ] Secrets read from files/stdin, not passed as command-line arguments
- [ ] No credentials logged via `print` or written to non-secure files

### Destructive operations

- [ ] `rm` operations validate target path (not `/`, not `$nu.home-dir`)
- [ ] Glob patterns from user input are validated (no unintended expansion)
- [ ] `--depth` limits on `glob` to prevent DoS on large trees

### Temp files

- [ ] Temp files created with built-in `mktemp`, not predictable paths
- [ ] Temp files cleaned up in `try/catch` or equivalent
- [ ] Temp directories use `mktemp --directory`

### Environment safety

- [ ] `$env.PATH` not modifiable by untrusted input
- [ ] Dangerous env vars (`LD_PRELOAD`, `DYLD_INSERT_LIBRARIES`) cleared before running untrusted commands
- [ ] `with-env` used for scoped environment changes in security-sensitive contexts

---

Applies to `**/*.nu`. Source: Open Code Review, `internal/config/rules/rule_docs/nushell.md`, lines 1 to 50, Apache-2.0, copied word for word.
