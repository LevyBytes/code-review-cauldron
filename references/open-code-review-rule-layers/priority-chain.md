# Open Code Review rule layers: overview and priority chain

Rules tell OCR **what to focus on** when reviewing each file. They live
in JSON files at three layers, plus an embedded system default that ships
with the binary.

## Priority chain

OCR resolves rules using a **four-layer priority chain**. For each file
path, the layers are tried in order; the first matching pattern wins.

| Priority    | Source         | Path                                  | Notes                                     |
| ----------- | -------------- | ------------------------------------- | ----------------------------------------- |
| 1 (highest) | `--rule` flag  | user-specified                        | CLI override; always wins when supplied.  |
| 2           | Project config | `<repoDir>/.opencodereview/rule.json` | Per-project rules - safe to commit.       |
| 3           | Global config  | `~/.opencodereview/rule.json`         | User-wide preferences.                    |
| 4 (lowest)  | System default | embedded `system_rules.json`          | Built-in rules covering common languages. |

If a higher-priority layer's file doesn't exist, it's silently skipped - 
not an error. So a project that never adds `.opencodereview/rule.json`
just falls through to the global / system layers.

The system layer is **always** present (it ships in the binary), so there
is always _some_ rule resolved.

Source: Open Code Review, `pages/src/content/docs/en/review-rules.md`, lines 6 to 29, Apache-2.0, copied word for word; its 2 em dashes are written as hyphens.
