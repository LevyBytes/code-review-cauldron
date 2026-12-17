# Open Code Review rule layers: merging with system rules and glob features

Each `rules` entry also accepts an optional third field:

- `merge_system_rule` - optional, defaults to `false`. When `false`
  (the default), a matching entry **replaces** the built-in system rule
  for that file. When `true`, the matched system rule is kept and the
  user rule is **combined** with it.

```json
{
  "rules": [
    {
      "path": "**/*",
      "rule": "Security review: flag hardcoded secrets, unvalidated redirects, and missing authz checks.",
      "merge_system_rule": true
    }
  ]
}
```

With that entry in place, `ocr rules check src/main/java/com/example/UserService.java`
reports both halves:

```
$ ocr rules check src/main/java/com/example/UserService.java
Source: Project (.opencodereview/rule.json)
Pattern: **/*
Rule:
────────────────────────────────────────
## System-Specific Rules (Mandatory)

…contents of java.md…

---

## User-Specific Rules (Mandatory)

Security review: flag hardcoded secrets, unvalidated redirects, and missing authz checks.
────────────────────────────────────────
```

Two things are worth knowing about how the merge is assembled:

- The **system half is resolved per file**, not once for the run. The
  entry above is a catch-all, yet a `.java` file gets `java.md`, a `.py`
  file gets `python.md`, an unrecognized extension uses `default.md`.
  One entry therefore adds your rule on top of the right language rules
  everywhere, without repeating it per extension.
- Either half may be empty. If the system layer resolves to nothing for
  a file, you get your rule alone; if your rule text is empty, you get
  the system rule alone. In neither case is the other half replaced by a
  placeholder.

The field is read from all three user layers - `--rule`, the project's
`.opencodereview/rule.json`, and `~/.opencodereview/rule.json`. Layer
priority is unchanged: the first matching entry still wins, and a
matching layer still shadows the layers below it.

The limitation to keep in mind: merging reaches the **system** layer
only. If two of your own entries match the same file, the first one
still wins outright - `merge_system_rule` does not combine them with
each other.

### Glob features

OCR uses [`bmatcuk/doublestar/v4`](https://pkg.go.dev/github.com/bmatcuk/doublestar/v4)
for matching:

- `*` - match any characters except `/`.
- `**` - match across directory boundaries (`src/**/*.go` covers any
  depth).
- `{a,b,c}` - brace expansion. `*.{ts,tsx,js,jsx}` is expanded to four
  patterns and matched in turn.
- `?` - match a single character.
- `[abc]` - character class.

> Patterns are matched **case-insensitively** (file path is lowercased
> before matching). When in doubt, use `ocr rules check <path>` to confirm.

Source: Open Code Review, `pages/src/content/docs/en/review-rules.md`, lines 76 to 153, Apache-2.0, copied word for word; its 8 em dashes are written as hyphens.
