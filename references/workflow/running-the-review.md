# Running the review

When the plan's files talk to a protocol, device standard or platform API, scan the plan and fetch the missing specifications first, as [protocol knowledge](protocol-knowledge.md) says. Do the same for every external call the plan lists under a file's `apis`: platform and library behavior is read from saved documentation, never recalled. The [MCP server](mcp-server.md) offers these steps as tools.

Review each group in one pass, giving every file in it its own review with its rule pages open, then fact-check the findings and trace any behavior change.

## Review each file

1. Open the file's rule pages from its `pages` in the plan, or the [general checks](../general-checks.md) when it has none, and the [cross-cutting checks](../cross-cutting-checks/INDEX.md) that match what the change touches.
2. Read its diff as [preparing a review](preparing-a-review.md) shows, then the code that decides how the changed lines behave: the whole changed functions, their inputs' definitions, their callers and their tests, as [tracing a file](../review-method/tracing-a-file.md) lists.
3. List the group's [state chains](../review-method/state-chains.md), which can span several of its files, and trace each one through its success, error, timeout and cancellation paths, with the [interleaving checks](../review-method/interleavings.md) where tasks, threads or callbacks share state. Close every path as confirmed, ruled out or pending.
4. Go over each changed function once for each of the [review lanes](../review-method/review-lanes.md), bugs, security and performance, with the questions in [tracing a file](../review-method/tracing-a-file.md), and check its callers, contracts and tests as [callers and tests](../review-method/callers-and-tests.md) says.
5. Hold the findings to [Open Code Review's file review prompt](../open-code-review-guidance/review-task.md), [PR-Agent's reviewer instructions](../pr-agent-guidance/reviewer-instructions.md) and Step 4 of [Open Code Review's delegation steps](../open-code-review-guidance/delegation-review-and-report.md).
6. Record each finding in `report.json` with the fields [the report](report-format.md) lists, written, rated and given its 0 to 10 `confidence` as [writing findings](../review-method/writing-findings.md) says; `confidence` is the field that [PR-Agent's issue fields](../pr-agent-guidance/reviewer-issue-fields.md) define.
7. Mark the file `reviewed`, with a `checked` note for every page in its plan `pages`, or `skipped` with a concrete reason. Each note says what that page's checks found or ruled out in this file, with lines, such as "the loader at :88 blocks saves after a failed read; no buffer is shared across records"; a page whose checks do not apply says why. Add a note for each cross-cutting page you opened as well. The coverage checker refuses a reviewed file with a planned page and no note.
8. Give each of the file's plan `blocks` a `behavior` note, what its lines did before and do now, and a `traced` note, the function around them and the callers and success, error, timeout and cancellation paths followed through it, as [the report](report-format.md) shows. Read the whole function first: a change often makes an unchanged line elsewhere in it wrong, and that line's finding belongs to the block. Then attack the block with at least two `tried` cases on different questions from [tracing a file](../review-method/tracing-a-file.md) and the error, timeout and cancellation paths. Pick the cases most likely to break it: each mode, setting or enum value it branches on, a count above and below the expected one, a file or reply that is missing, partial or rejected, an event arriving before or after the one the code waits for. Give the exact values, what the code then does, and the verdict; a wrong outcome is a finding. The checker refuses a reviewed file with a block left out or untried.
9. Give each name in the file's plan `apis` a verdict citing the saved section it was checked against, as [the report](report-format.md) shows. The checker refuses a reviewed file with a call left out.

In tree mode there is no diff, so review each whole file under [Open Code Review's whole-file scan prompts](../open-code-review-guidance/scan-mode.md) instead: its plan task, main task, deduplication of a batch's findings and closing project summary.

Where a rule page and the general prompts disagree, the rule page decides for its file type: it is the narrower rule. For example, the Python page counts an unused import as dead code, so it is reported in a `.py` file although PR-Agent's instructions leave unused imports alone in general.

When the owner asks for a compliance pass, also check the changed code against [PR-Agent's compliance checklist](../pr-agent-guidance/compliance-checklist.md) and name the rule's `title` in each breach.

| In the upstream text | In this skill |
| --- | --- |
| `<review_files>`, `{{diffs}}`, the PR code diff | the group's files and their diffs |
| `{{ diff_hunk_format }}`, filled from [PR-Agent's prompt fragments](../pr-agent-guidance/reviewer-diff-format.md) | the plain unified diffs the Git commands print, which hold the same old and new lines without the `__new hunk__` and `__old hunk__` markers |
| `{{current_file_path}}`, `{{file_content}}` | the path and whole content of a file in tree mode |
| `{{batch_comments}}`, `{{all_comments}}` | the findings of one batch of files, or of the whole scan |
| `<other_changed_files>`, `{{change_files}}` | the plan's other files |
| Review Checklist, `{{system_rule}}`, Rule Group | the file's rule pages |
| Review Plan, `{{plan_guidance}}` | your risk sketch for the group |
| Previously Confirmed Findings | the findings already in `report.json` |
| context tools, `file_read`, `code_search`, `file_find` | reading files yourself with read-only commands |
| `code_comment` | a finding in `report.json`, its fields as [the tool's definition](../open-code-review-guidance/tool-code-comment.md) describes them |
| `task_done` | every file of the group marked `reviewed` or `skipped` |
| the YAML answer, `$PRReview` | `report.json` and the Markdown report |
| organizational standards, repository context | coding rules the owner or the repository supplies |

Template blocks such as `{%- if require_score %}` mark optional parts. Each is on or off as [PR-Agent's reviewer settings](../pr-agent-guidance/reviewer-settings.md) set it by default, so `require_tests_review=true` puts the tests question in and `require_score_review=false` leaves the score out; the owner can switch any of them. The other settings there, such as `num_max_findings`, shape PR-Agent's own comment and do not cap this report.

This skill always asks for `confidence` and keeps a finding of 7 or more, as `min_finding_confidence=7` would, unless the owner sets another bar; PR-Agent's own default of 0 keeps everything. Below the bar, read more context before deciding.

## Filter the findings

Once every group is reviewed, check each finding against the diffs of its group under Open Code Review's finding filter: [its role, task and grounds](../open-code-review-guidance/finding-filter-grounds.md) and [its protected subjects and method](../open-code-review-guidance/finding-filter-method.md). You are the fact-checker those prompts address, and the comments are your own findings.

| In the filter prompts | In this skill |
| --- | --- |
| a review comment and its `path` | a finding in `report.json` and its `path` |
| `<review_files>`, `{{diff}}` | the diffs of the finding's group |
| `{{comments}}` | the group's findings |
| `report_incorrect_comments` | remove each finding that meets Ground A or Ground B, with the disproving diff line in your notes |
| `approve_all_comments` | keep every finding |

The filter's two grounds rest on the diff alone. Then check each finding that survives against the code that decides its facts, as [verifying findings](../review-method/verifying-findings.md) says: keep it, drop it with the refuting lines in your notes, or move it to the pending items with the open fact named.

The filter judges correctness only. Which findings lead the report, and which minor ones to leave out, follows the severity grouping in [the report](report-format.md).

## Trace behavior changes

Steps 4 and 6 of the delegation steps ask for material behavior changes next to the findings. When a change's effects reach callers or users, investigate and write them up as [Open Code Review's behavior analysis prompt](../open-code-review-guidance/behavior-analysis.md) and [its task and final round prompts](../open-code-review-guidance/behavior-report.md) describe.

| In the behavior prompts | In this skill |
| --- | --- |
| the supplied comparison and its old and new revisions | the plan's sides: merge base and target, a commit and its parent, or `HEAD` and the working tree |
| `{{comparison_manifest}}`, `{{change_inventory}}` | the plan and its diffs |
| `{{background_context}}`, `{{context_index}}` | what the owner and the repository say about the change |
| a tool observation cited as `[[obs-000001]]` | a file and line you read, cited as `path:line` |
| `submit_analysis` and its markdown string | the behavior section of the Markdown report |
| `declared_completion` | a closing note: complete, partial or unknown |
| the analysis budget | the time the owner allows |
