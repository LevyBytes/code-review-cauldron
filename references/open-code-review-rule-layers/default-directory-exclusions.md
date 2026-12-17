# Open Code Review rule layers: default dependency and build-output exclusions, and the rule resolution order

…and dependency or build-output directories:

- `**/node_modules/**`
- `**/bower_components/**`
- `**/vendor/**`
- `**/target/**`
- `**/dist/**`
- `**/__pycache__/**`, `**/.venv/**`, `**/site-packages/**`
- `**/Pods/**`, `**/Carthage/**`
- `**/.next/**`, `**/.nuxt/**`, `**/.gradle/**`, `**/.terraform/**`, …

`**/build/**` and `**/bin/**` are deliberately absent: projects keep
hand-written sources in both.

The same noisy directories are also filtered earlier, at the diff level in
[`internal/diff/git.go`](https://github.com/alibaba/open-code-review/blob/main/internal/diff/git.go).
That list matches by path prefix, so it catches only a directory at the
**repository root**. `vendor/pkg/x.go` never reaches the per-file filter and
is reported as `provider_directory`; `api/vendor/pkg/x.go` does reach it and
is reported as `default_path`. Only the second can be brought back by an
`include` rule.

To **review** a file that matches one of these patterns, add
it to the user `include` list - that overrides the default-path gate (and, for
a file whose extension is not on the built-in allowlist, the `unsupported_ext`
gate).

## Rule resolution per file

After filtering decides a file _will_ be reviewed, OCR picks the rule
text the agent should follow:

1. Try `--rule` (custom) layer in declaration order.
2. Try `<repo>/.opencodereview/rule.json` in declaration order.
3. Try `~/.opencodereview/rule.json` in declaration order.
4. Fall back to the embedded system rule layer.

Source: Open Code Review, `pages/src/content/docs/en/review-rules.md`, lines 282 to 318, Apache-2.0, copied word for word; its 1 em dash are written as hyphens.
