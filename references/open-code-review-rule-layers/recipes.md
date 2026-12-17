# Open Code Review rule layers: recipes

## Recipes

### Project-level: enforce a coding standard

Save as `<repo>/.opencodereview/rule.json` and commit:

```json
{
  "rules": [
    {
      "path": "src/api/**/*.go",
      "rule": "Every public handler must `defer tx.Rollback()` immediately after starting a transaction."
    },
    {
      "path": "**/*mapper*.xml",
      "rule": "Check SQL for injection risks, missing parameter binding, and unclosed XML tags."
    }
  ]
}
```

### Project-level: skip generated code, focus on src

```json
{
  "include": ["src/**/*.{ts,tsx,js,jsx}"],
  "exclude": ["**/*.gen.ts", "**/generated/**"]
}
```

With `include` set, files inside `src/` are kept even if they'd otherwise
be dropped by a built-in default exclude pattern (e.g., a test file).
Files outside `src/` still go through the normal ext / default checks - 
`include` is a bypass, not a whitelist.

### Per-PR override

```bash
ocr review --rule ./.review-rules-only-for-this-pr.json
```

Bypasses both the project and global layers - handy when a single PR
needs a totally different review checklist (e.g., security-only review).

### Global personal preferences

Put them at `~/.opencodereview/rule.json` so every repo on your machine
inherits them:

```json
{
  "rules": [
    {
      "path": "**/*.{ts,tsx,js,jsx}",
      "rule": "Always check for unhandled promise rejections; warn on `// eslint-disable` without a reason comment."
    }
  ]
}
```

### Global security rules on top of the built-in language rules

A catch-all user rule **replaces** the built-in per-language rules by
default, so adding one entry for `**/*` would quietly drop `java.md`,
`python.md` and the rest everywhere. Set `merge_system_rule` to keep
both:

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

Save it at `~/.opencodereview/rule.json` to apply it to every repo, or
in `<repo>/.opencodereview/rule.json` to apply it to one. Because the
system half is resolved per file, each language still gets its own
built-in rules alongside yours - no need to enumerate extensions.

The global file is the **lowest** of the three user layers. If `--rule`
or the project's `.opencodereview/rule.json` has an entry that matches
the same file, that entry wins and the global one is never reached, so
put the catch-all rule in only one place.

Source: Open Code Review, `pages/src/content/docs/en/review-rules.md`, lines 439 to 527, Apache-2.0, copied word for word; its 3 em dashes are written as hyphens.
