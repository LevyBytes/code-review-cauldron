# Open Code Review rule layers: checking which rule wins

## Inspecting which rule wins: `ocr rules check`

```bash
$ ocr rules check src/main/java/com/example/UserService.java
File: src/main/java/com/example/UserService.java
Source: System built-in
Pattern: **/*.java
Rule:
────────────────────────────────────────
…contents of java.md…
────────────────────────────────────────
```

```bash
$ ocr rules check --rule custom.json src/main/resources/mapper/UserMapper.xml
File: src/main/resources/mapper/UserMapper.xml
Source: Custom (--rule)
Pattern: **/*mapper*.xml
Rule:
────────────────────────────────────────
…contents of your custom rule…
────────────────────────────────────────
```

Use this whenever a rule isn't behaving the way you expected - it tells
you the **layer** and the **pattern** that won.

Source: Open Code Review, `pages/src/content/docs/en/review-rules.md`, lines 412 to 438, Apache-2.0, copied word for word; its 1 em dash are written as hyphens.
