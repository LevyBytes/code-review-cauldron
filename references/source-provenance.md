# Source provenance

This skill is an independent work that collects the review rule sets and prompts of two open source projects for coding agents, copied word for word with attribution, and restates principles from five more in its own words. It is not a product of any of these projects, and none endorses it. The skill bundles no program from either project, and using it needs neither installed.

## Open Code Review

- Upstream source: [alibaba/open-code-review](https://github.com/alibaba/open-code-review), revision [`2b11672e6a8613c3feccde776f8c2bc1d217e089`](https://github.com/alibaba/open-code-review/tree/2b11672e6a8613c3feccde776f8c2bc1d217e089)
- Copyright 2026 alibaba/open-code-review Contributors; licensed under Apache-2.0.

Copied material:

- every rule document in `internal/config/rules/rule_docs/`, word for word, as the rule pages under `references/`, and `default.md` as the [general checks](general-checks.md);
- all 17 prompts in `internal/config/template/prompts/` (review, planning, grouping, finding filter, line location, behavior, and memory and behavior compression), `internal/config/template/scan_template.json`, the tool definitions in `internal/config/toolsconfig/tools.json` and the filter tool lists in `internal/agent/agent.go`, unchanged inside fences, under `references/open-code-review-guidance/`;
- Steps 3 to 7 of `skills/open-code-review-delegate/SKILL.md`, word for word, under `references/open-code-review-guidance/`;
- `skills/open-code-review/SKILL.md`, the rest of `skills/open-code-review-delegate/SKILL.md`, the Claude Code commands `review.md` and `delegate-review.md` and the QCA `system-prompt.md` under `plugins/open-code-review/`, and `internal/config/testconnection/task.json`, unchanged inside fences, under `references/open-code-review-agents/`;
- the rule-layering guide `pages/src/content/docs/en/review-rules.md`, lines 6 to 527, word for word, under `references/open-code-review-rule-layers/`;
- the path-to-rule map and the Objective-C and MATLAB first-line test, as `assets/rule-map.json`;
- the default exclusion patterns, secret-path patterns and supported file types, grouped by reason in `assets/review-exclusions.json`.

## PR-Agent

- Upstream source: [The-PR-Agent/pr-agent](https://github.com/The-PR-Agent/pr-agent), revision [`e34269a5faca6de7c5ef29b0a8eee417ee3019d0`](https://github.com/The-PR-Agent/pr-agent/tree/e34269a5faca6de7c5ef29b0a8eee417ee3019d0)
- Copyright (c) 2026 The PR Agent; licensed under MIT. The license text is bundled as `assets/licenses/MIT-pr-agent.txt`.

Copied material:

- under `references/pr-agent-guidance/`, unchanged inside fences: `pr_reviewer_prompts.toml`, `pr_description_prompts.toml`, `pr_description_only_files_prompts.toml`, `pr_description_only_description_prompts.toml` and `prompt_fragments.toml` from `pr_agent/settings/`, the `[pr_reviewer]` through `[pr_help_docs]` sections of `configuration.toml`, `scripts/review_context/instructions.txt`, and the instruction constants in `pr_agent/algo/artifacts.py` and `pr_agent/algo/repo_context.py`;
- under `references/pr-agent-tools/`, unchanged inside fences, the prompts in `pr_agent/settings/` for questions, line questions, changelog updates, documentation, custom labels and their definitions, help, documentation answers and heading ranking;
- `pr_compliance_checklist.yaml`, unchanged inside a fence, as the compliance checklist page;
- the generated-code and ignore patterns, merged into `assets/review-exclusions.json`.

## Adapted principles

These sources informed pages written in this skill's own words. No text from them is copied, and none of their code or prompts is bundled.

- [Kodus](https://github.com/kodustech/kodus-ai) (AGPL-3.0, with an enterprise license for its `ee` files): the bug, security and performance lanes, the method of tracing execution and deciding whether a defect is new, the one-problem and what-why-how writing rules, the severity levels, and a verifier that drops a finding only on refutation, in [the review method](review-method/INDEX.md).
- [Bug Hunter](https://github.com/codexstar69/bug-hunter) (MIT): the cross-file patterns, the keep, drop and pending verdicts with cited evidence, the false-positive classes, and the confidence anchors, in [the review method](review-method/INDEX.md).
- [code-review-gate](https://github.com/kyy-logs/code-review-gate-skill) (MIT): review by state chains with each path closed as confirmed, ruled out or pending, the interleaving table and examples, the caller, contract and test-quality checks, pending items in the report, and the rule that a contract break is rated high only with its contract cited, in [the review method](review-method/INDEX.md).
- CodeRabbit, Greptile and Qodo reviews of the skill owner's own pull requests: the defect patterns in [state and data integrity](cross-cutting-checks/state-and-data-integrity.md), drawn from findings that were confirmed and fixed, and the report's verdict line, scenario, verified-by line, fix block, outside-the-diff section and New marks. No review text is copied.
- [OpenQodex](https://github.com/openqodex/openqodex) (Apache-2.0): the flag-and-suppress review lenses, regrouped by theme in [the cross-cutting checks](cross-cutting-checks/INDEX.md).
- [Mira](https://github.com/miracodeai/mira) (Apache-2.0): the per-language footgun lists, in [the language traps](language-traps/INDEX.md).

## How the material was copied

- Each page holds one upstream file or a contiguous run of its lines; its last line names the file, the line range and the license.
- A document longer than one page is split at its section headings, never inside a code fence. Splits: `kotlin.md`, `swift.md`, `objc.md`, `scala.md` and `matlab.md` into two pages each, `starlark.md` into three, `nushell.md` into four, the rule-layering guide into nine, and each prompt, skill or settings file at its section boundaries.
- Rule pages, the delegation steps and the rule-layer pages carry a title line where the upstream text has none. Outside code fences, each em dash is written as a hyphen; each page's last line gives the count. No other character changes.
- Prompts, templates, settings, tool definitions, agent skills, commands and the checklist sit inside fences exactly as the files hold them, template syntax and em dashes included.
- The workflow pages are this skill's own: they run the review with the bundled scripts and say what each upstream term, variable and tool call means here.
- The rule map adds file extensions of the same languages and formats: `.sc`, `.handlebars`, `.jinja`, `.jade`, `.nunjucks`, `.Rmd`, `.bicepparam`, `.zon`, `.svh`, `.vyi`, `.vert`, `.frag`, `.comp`, and the dune build files.
- The secret paths add `secrets/` folders and `*.pem`, `*.key`, `*.p12` and `*.pfx` files.
- The planner and coverage checker are new scripts. The planner runs only read-only Git commands and refuses option-like revisions; neither script installs anything or uses the network.

## License and marks

The skill is dual-licensed under MIT or Apache-2.0, at the user's option; see `LICENSE-MIT`, `LICENSE-APACHE` and `NOTICE`. Alibaba, Open Code Review, PR-Agent and other names identify their owners and projects; no trademark license or affiliation is claimed.
