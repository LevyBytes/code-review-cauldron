# Nushell style and idiom rules

## 3. Style & Idiom

### Naming

- [ ] Commands: `kebab-case` (`fetch-user`, not `fetchUser` or `fetch_user`)
- [ ] Variables/params: `snake_case` (`$user_id`, not `$userId`)
- [ ] Env vars: `SCREAMING_SNAKE_CASE` (`$env.APP_VERSION`)
- [ ] Flags: `kebab-case` (`--output-dir`, not `--output_dir`)
- [ ] Full words preferred (`$user_name`, not `$usr_nm`)

### String format priority

- [ ] Bare words in arrays: `[foo bar]` not `["foo" "bar"]`
- [ ] Single quotes for simple strings: `'hello'` not `"hello"`
- [ ] Single-quoted interpolation preferred: `$'val: ($x)'` not `$"val: ($x)"`
- [ ] Strings needing a **literal** `(` use `$"...\(..."`, never `$'...'` - in
      `$'...'` the paren always opens an expression and `\(` does not escape it
- [ ] Double quotes only when escape sequences needed: `"\n"`, `"\t"`
- [ ] Raw strings for regex: `r#'pattern'#`
- [ ] `str uppercase` / `str lowercase` used instead of deprecated `str upcase` / `str downcase`

### Pipeline & functional style

- [ ] Pipelines preferred over imperative loops
- [ ] `$items | get price | math sum` instead of `mut total; for ...`
- [ ] `ls | where size > 1mb` instead of manual filtering
- [ ] `enumerate` instead of manual index counters
- [ ] `reduce` instead of `mut` accumulator + `for`
- [ ] `match` preferred for multi-branch dispatch on a single value

### Formatting

- [ ] No space before `|params|` in closures: `{|x| ...}` not `{ |x| ...}`
- [ ] Spaces around pipe: `cmd | cmd` not `cmd|cmd`
- [ ] Commas omitted in lists: `[1 2 3]` not `[1, 2, 3]`
- [ ] One space after `:` in records: `{x: 1}` not `{x:1}`
- [ ] Multi-line format for expressions >80 chars

### Documentation

- [ ] Exported commands have `#` comment above `def`
- [ ] Parameter descriptions as inline `#` comments
- [ ] `@example` attributes for non-trivial commands
- [ ] `@category` for organization when applicable

### Modules

- [ ] Only necessary definitions are `export`-ed
- [ ] `export def main` used when command matches module name
- [ ] Submodules are re-exported explicitly when callers need the submodule namespace in Nu 0.114+
- [ ] Private helpers are not exported
- [ ] `export-env` for environment setup blocks

---

Applies to `**/*.nu`. Source: Open Code Review, `internal/config/rules/rule_docs/nushell.md`, lines 104 to 158, Apache-2.0, copied word for word; its 1 em dash are written as hyphens.
