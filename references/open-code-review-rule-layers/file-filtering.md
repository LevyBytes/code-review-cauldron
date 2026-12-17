# Open Code Review rule layers: how files are filtered and secret paths

## How files are filtered

The filter is a six-gate algorithm in
[`internal/agent/selection.go`](https://github.com/alibaba/open-code-review/blob/main/internal/agent/selection.go).
For each diff, OCR asks:

1. **`binary`** - Is the file binary? Excluded.
2. **`secret_exclude`** - Does either path match a built-in secret-path
   protection? Excluded. This protection runs before user rules and cannot
   be overridden by an `include` pattern; the patterns are listed under
   [Built-in secret paths](#built-in-secret-paths) below.

3. **`user_exclude`** - Does the path match any user `exclude` pattern?
   Excluded.
4. **`user_include`** - If the user defined `include`, does the path
   match? If yes, **kept immediately** (bypasses the `unsupported_ext`
   and `default_path` gates below).
5. **`unsupported_ext`** - Is the file extension in the
   [allowlist](https://github.com/alibaba/open-code-review/blob/main/internal/config/allowlist/supported_file_types.json)?
   Excluded if not.
6. **`default_path`** - Does the path match a built-in exclude pattern?
   Excluded. These cover test files (`**/*_test.go`,
   `**/*.test.{js,jsx,ts,tsx}`, `**/*_spec.rb`, …) and dependency or
   build-output directories (`**/node_modules/**`, `**/vendor/**`,
   `**/target/**`, …).

Files that survive all six gates are sent to the LLM, unless the diff
alone exceeds 80% of `max_tokens`: `selectFiles` applies that ceiling
after the gates and excludes the file as `too_large`. It also marks a
file whose new path is `/dev/null` as `deleted`; there's no new content
to review. Use `ocr review --preview` to print the result of this filter
without spending a token.

### Built-in secret paths

The built-in secret paths are not reviewed (see
[`internal/config/allowlist/default_secret_patterns.json`](https://github.com/alibaba/open-code-review/blob/main/internal/config/allowlist/default_secret_patterns.json)):

- `**/.ssh/**`
- `**/id_rsa`
- `**/id_dsa`
- `**/id_ecdsa`
- `**/id_ed25519`
- `**/.netrc`
- `**/_netrc`
- `**/.npmrc`
- `**/.pypirc`
- `**/.dockercfg`

`.env` and any `.env.*` variant is likewise treated as a secret path, except the templates `.env.example`, `.env.sample`, and `.env.template`.

Source: Open Code Review, `pages/src/content/docs/en/review-rules.md`, lines 154 to 204, Apache-2.0, copied word for word; its 6 em dashes are written as hyphens.
