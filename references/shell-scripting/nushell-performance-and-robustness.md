# Nushell performance, robustness and review workflow rules

## 4. Performance

### Parallelism

- [ ] `par-each` used for I/O-bound work (file reads, HTTP requests)
- [ ] `par-each` used for CPU-bound work (data processing)
- [ ] `--threads` specified when controlling concurrency matters
- [ ] `each` used only when order matters or list is tiny

### Streaming & memory

- [ ] `each --flatten` for streaming nested results
- [ ] Large files not loaded entirely when streaming suffices
- [ ] `lines` + pipeline for line-by-line processing of large files
- [ ] `peek` used for stream metadata/sample inspection instead of collecting
- [ ] `first N` / `take while` to limit processing early

### Caching & computation

- [ ] Expensive results cached in `let` bindings, not recomputed
- [ ] `glob` with `--depth` to avoid scanning huge trees
- [ ] Built-in commands preferred over external for small data
- [ ] External tools (`^rg`, `^jq`) used for large-scale operations

---

## 5. Robustness

### Input validation

- [ ] Parameter types annotated (catches misuse at parse time)
- [ ] Range/value checks at function entry for critical params
- [ ] User-facing commands validate inputs before processing
- [ ] Consistent return types (don't mix null and value unexpectedly)

### File operations

- [ ] `path exists` checked before `open` when file may not exist
- [ ] `save --force` used intentionally (overwrites without warning)
- [ ] File encoding handled appropriately (`open --raw` for binary)
- [ ] `from xlsx` / `from ods` output handled as a record of sheet tables
- [ ] Spreadsheet imports use `--noheaders`, `--first-row`, or `--prefer-integers` instead of removed `--header-row`
- [ ] `mkdir -v` / `mv -v` / `rm -v` outputs treated as tables, not parsed text
- [ ] `rm` / `mkdir` partial-success behavior considered when multiple paths are passed

### Process management

- [ ] Long-running external processes have timeouts or cancellation
- [ ] Background jobs (`job spawn`) tracked and cleaned up
- [ ] Exit codes checked for critical external commands

---

## Review Workflow

1. **Skim the entire script** - Understand purpose, entry points, data flow
2. **Security pass** - Check Section 1 items systematically
3. **Correctness pass** - Verify types, error handling, null safety
4. **Style pass** - Naming, strings, formatting, documentation
5. **Performance pass** - Parallelism, streaming, caching opportunities
6. **Robustness pass** - Input validation, file safety, process management
7. **Summarize findings** - Group by severity, highlight security issues first

Applies to `**/*.nu`. Source: Open Code Review, `internal/config/rules/rule_docs/nushell.md`, lines 159 to 220, Apache-2.0, copied word for word; its 7 em dashes are written as hyphens.
