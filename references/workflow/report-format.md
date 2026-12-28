# Writing the review report

Keep the machine-readable record in a `report.json`, check it against the plan, then write the Markdown report for people.

## The report record

Generate a fresh plan. Copy its `plan_id` into the report when starting the review. It identifies the full plan including the source snapshot, settings and prior history. A mismatch requires a fresh review. Never relabel an old report to make it pass.

```json
{
  "schema_version": 2,
  "plan_id": "<copy from plan.json>",
  "files": [
    {"path": "src/app.py", "status": "modified", "state": "reviewed"},
    {"path": "src/big.sql", "status": "added", "state": "skipped", "reason": "diff over 20 MB would not load"}
  ],
  "findings": [
    {"path": "src/app.py", "start_line": 42, "end_line": 44, "category": "bug", "severity": "high", "new": true,
     "id": "app.empty-input", "behavior": "Empty input raises TypeError", "evidence": "The empty branch passes None to len at line 44.",
     "title": "Unchecked None", "content": "Handle empty input before computing length.", "confidence": 8}
  ],
  "dispositions": [{"id":"2.1","state":"unverified","evidence":"SQL unavailable for inspection"}],
  "pending": [{"path": "src/jobs.py", "line": 88, "concern": "A cancelled job may still write its result", "gap": "Whether cancel() waits for the worker to exit", "needed": "The worker pool's cancel contract"}],
  "summary": {"total_files": 2, "reviewed_files": 1, "skipped_files": 1, "coverage_rate": 0.5}
}
```

- `files` holds every file in the plan exactly once, keyed by path and status, with `state` `reviewed` or `skipped`; a skipped file needs a `reason`. A reviewed file needs `checked`, an object from each page path to a note on what it found or ruled out in that file, covering every page the plan lists for it; the checker reports `unchecked_page` for each one missing or empty.
- A reviewed file whose plan lists `blocks` needs `blocks` too: an object from each block, such as `"120-134"` or `"old:40-52"` for lines a change only removed, to `{"behavior": "...", "traced": "..."}`. `behavior` says what those lines did before the change and do now, with line numbers; `traced` names the function around them and the callers, branches and error, timeout or cancellation paths followed through it, and what each showed. Example: `"120-134": {"behavior": "Before, only captured payments were refunded; now authorized ones are refunded too (:126-130).", "traced": "refund_order at :110-150, called by cancel_order (:88) and the payment webhook (:240); a gateway error at :131 returns before the order is marked."}`. A finding in unchanged code that the block makes wrong belongs to that block. Each block also needs `tried`, a list of at least two cases that attack it, on different questions: `{"question": "edge-values", "case": "an order discounted to 0.00, so its authorized amount is zero", "outcome": "the new branch calls gateway.refund(0), the gateway rejects it, and cancel_order fails", "verdict": "finding"}`. `question` is one of `data-flow`, `edge-values`, `repetition`, `concurrency`, `partial-failure`, `signatures`, `delegation`, `replacements`, `error-path`, `timeout`, `cancellation` or `callers`; `case` gives exact values, settings or the order of events; `outcome` says what the code then does; `verdict` is `holds`, `finding` or `pending`. A `finding` case also goes into `findings`. The checker reports `unchecked_block` for a block without `behavior` and `traced`, and `untried_block` for one without enough tried cases.
- A reviewed file whose plan lists `apis` needs `apis` too: an object from each listed name to its verdict. `conforms` or `finding` cites `source`, a saved file's path in the research store, and `section`, a section id that `read_sections` gives for it, with a `note` on what the section requires and what the code does, such as `{"verdict": "finding", "source": "documentation/computer_science/operating_systems/movefileexw/<id>.page.html", "section": "remarks", "note": "MOVEFILE_REPLACE_EXISTING is not set at :412, so a second save fails"}`. The source must be a page under `documentation/` whose summary `Signals:` line names the call, or whose title names it as code (`CreateFileW`, `strcpy_s`, `any()`, `dict.get`; a plain word such as "any" in "Import any Linux distribution" does not count), and the section must name it. `internal` instead gives `defined_at`, the `path:line` of a definition the inventory missed. The checker reports `unchecked_api`, `bad_api_verdict`, `bad_api_source`, `source_not_about_api`, `api_not_in_section`, `bad_api_definition` or `no_research_store`.
- With prior findings from `prior_findings`, `prior` maps each finding's `id` to its verdict: `fixed`, `open`, `inherited`, `inherited_reachable` or `invalid`, with a `note`, `evidence` (a list of the tool calls, lines and sections that decided it) and, for a fix made elsewhere, `fixed_at`. [Following up](following-up.md) says when each applies. The checker reports `unchecked_prior`, `bad_prior_verdict`, `prior_without_evidence`, `prior_not_inherited`, `prior_fix_not_shown` or `prior_mismatch`.
- A finding's `path`, `content`, `start_line`, `end_line`, `category` and `severity` are the comment fields of Step 5 in [Open Code Review's delegation steps](../open-code-review-guidance/delegation-review-and-report.md), with the same allowed values.
- `title`, `confidence`, `existing_code` and `improved_code` are `issue_header`, `confidence`, `existing_code` and `improved_code` from [PR-Agent's issue fields](../pr-agent-guidance/reviewer-issue-fields.md). Give `improved_code` only together with `existing_code`.
- `coverage_rate` is reviewed files divided by total files.
- `pending` holds concerns that a named gap keeps from being confirmed or ruled out: `path` and `line`, the `concern` (what was seen and what could follow, facts kept apart from inference), the `gap` (for a contract dispute, both sides) and the evidence or decision `needed`. Pending items have no severity, are not findings and do not count toward them. A general limit such as tests not run is not a pending item. The coverage checker does not read this field; with groups, keep it at the top level.

## Line numbers

Use the plan's status names. Git letters such as `M` and `A` are accepted in file records. Use a stable finding `id` independent of line numbers, with different IDs for distinct failures at the same location. Supply observed `behavior` and supporting `evidence` separately. Never use a match alone as proof.

Anchor the finding on a changed line or add a `dependency` object with the changed `path`, `line` and `reason` linking it to the finding. Set `side` to `old` for a removed line in a reviewed file. Check the relationship yourself. Tree mode allows any valid source range. Quote `existing_code` exactly including indentation, with LF separators and no final newline.

With `improved_code`, give `fix_status` (supported, ineffective or unverified) and `fix_evidence` explaining the failure path and remaining uncertainty. The checker compares indentation and compiles Python in memory without executing it. An unavailable parser or preexisting syntax error leaves the replacement unverified. A valid replacement still needs behavioral review.

## Combine groups and preserve history

Anchor each finding on a file marked reviewed by its own group. Record dependencies across groups in `interactions`. Reconcile differences in observed behavior even when other finding fields agree. When the plan has no groups, give ticket results at the top level; they are checked like grouped tickets.

For multiple groups replace top level files, findings and tickets with `groups`. Supply each group's one based `group` number, `state` (reviewed, skipped or failed), `files`, `findings` and optional `tickets`. Keep the global summary, dispositions and a top level `interactions` account of producer and consumer behavior across groups. `interactions` is one non-empty string, such as `"checkout.py (group 2) reserves stock through inventory.reserve in stock.py (group 1) before payment; a declined payment calls inventory.release, so no reservation outlives a failed checkout."`, not a list or an object. Missing, failed or skipped groups need follow up before acceptance.

For each ticket provide `ticket`, `conclusion` and `evidence`. Supply top level `project` such as `org/repo` to match shorthand with GitHub URLs. Findings sharing an ID retain all observations and the strongest severity. Resolve conflicting observations in `reconciliations` with a written explanation keyed by `finding:ID` or `ticket:org/repo#12`. Ticket keys are lowercase, and GitHub links reduce to the same `org/repo#12` form. Separate unrelated failures before merging.

For every inventory signal supply exactly one `dispositions` entry using its current ID, evidence and a state of confirmed, harmless or unverified. Retain all signals in the human report. Keep skipped files distinct from exclusions.

Reuse prior IDs when lines move. Supply `decisions` keyed by absent prior ID, each with `state` (resolved or dismissed) and `evidence` explaining the correction or dismissal. Confirm the actual correction before recording resolution. An omitted open issue becomes unverified. A recurring closed issue reopens. Link supplied CodeRabbit observations in `coderabbit` as objects with finding `id`, comment `source` and `evidence`.

`start_line` and `end_line` count lines of the file after the change, from 1. In a diff, take them from the `@@ -a,b +c,d @@` hunk header: new-side numbering starts at `c` and advances on context and `+` lines, never on `-` lines. In tree mode and for untracked files, number the file as it is on disk. When a quote of the code does not match the file, recover it as [Open Code Review's line location prompt](../open-code-review-guidance/line-location.md) describes.

## Coverage check

```powershell
python "<skill>/scripts/review_coverage.py" --repo "<repository>" --plan "<work folder>/plan.json" --report "<work folder>/report.json"
```

For the first review, save the accepted JSON output in a private history folder outside the repository. Keep one folder per history and all earlier files intact. For subsequent reviews pass the same `--previous FILE` to the planner and checker. The checker publishes one successor beside that file using a hard link. Use the returned `history_file` for the next review. This requires a writable filesystem supporting hard links. The successor is always named `review-<previous_digest>.json`, with the plan's `previous_digest`, in the same folder. If a run is interrupted, look for that file before retrying; the checker refuses to validate once it exists. Where hard links are unavailable, `--check-only` checks and reconciles against `--previous` without publishing, and the accepted result can be saved to a new history folder. The successor safeguard does not cover `--check-only`: two such runs against one predecessor both pass and would start divergent histories. Run check-only reviews one at a time, and plan each next review from the latest accepted result.

If another review advanced the history, keep your report, replan from the indicated successor and reconcile both sets of findings and decisions. Do not continue from copies in separate folders. They have independent histories.

Exit 0 means the record was accepted. Inspect `complete` separately for skipped files, skipped patterns or unverified evidence, including unverified fixes and unavailable syntax checks. Use the merged report, history and replacement checks for the human report. Older version 1 plans get structural checks only.

## The Markdown report

- Open with a verdict line, this skill's own and always present: a confidence from 1 to 5 that the change is safe to merge, the impact if it ships as is, and the one finding to fix first, or "no blockers found". A short sequence or flow diagram of that finding's failure may follow it when the failure involves several steps or actors.
- Show each finding's `scenario` first, then its text, its `verified_by` line and its `fix` block with line ranges, change and test, as [writing findings](../review-method/writing-findings.md) defines them. Mark findings with `new` as New. List findings with `outside_diff` under their own "Outside the diff" heading.
- Group the findings by severity, report behavior changes and coverage, and fix afterwards only when asked, as Steps 6 and 7 of the delegation steps say. [Running the review](running-the-review.md) covers tracing the behavior changes.
- Follow it with the summary fields that [PR-Agent's reviewer settings](../pr-agent-guidance/reviewer-settings.md) turn on by default, as [its review fields](../pr-agent-guidance/reviewer-review-fields.md) define them: `estimated_effort_to_review_[1-5]`, `relevant_tests`, `security_concerns`, and `ticket_compliance_check` when the change has a ticket.
- The settings also turn on `enable_risk_checks`, which PR-Agent computes in code rather than asking a model. Add a Risk checks line naming the changed or renamed files that match the settings' `sensitive_paths`, deleted files, and changes of a risky shape: dropped, altered, truncated or revoked database objects, credential or password assignments, cache flushes and cache decorators, removed functions, removed configuration defaults, and edited prompt files. Leave the line out when nothing matches.
- The settings leave `score`, `risk_level`, `merge_recommendation`, `review_priority_files`, `failure_modes`, `artifact_findings`, `todo_sections`, `can_be_split` and `contribution_time_cost_estimate` off; add any of them when the owner asks, as the review and [issue fields](../pr-agent-guidance/reviewer-issue-fields.md) define them. [The reviewer input](../pr-agent-guidance/reviewer-input-findings-and-diff.md) says how to carry findings from earlier reviews forward.
- After the findings, list the pending items under a "Pending confirmation" heading, each with its gap and what would settle it.
- List each skipped file with its reason, and name excluded files with the planner's reasons when the owner asks.

## Pull request descriptions

When the owner asks for a description of a change, follow [PR-Agent's description instructions](../pr-agent-guidance/description-instructions.md) and produce [its fields](../pr-agent-guidance/description-fields.md) from the plan's diffs.

| In the description prompts | In this skill |
| --- | --- |
| The PR Git Diff, `{{ diff }}` | the diffs of every planned file |
| Previous title and description, commit messages | the change's current title, description and commit messages, when there are any |
| ticket and artifact blocks | tickets or CI results the owner supplies |
| the YAML answer, `$PRDescription` | Markdown sections in the fields' order, or the YAML itself when the owner wants it |
| `enable_pr_diagram`, `enable_semantic_files_types` and the other switches | on or off as [PR-Agent's tool settings](../pr-agent-guidance/tool-settings.md) set them by default, unless the owner says otherwise |

[The description input](../pr-agent-guidance/description-input.md) shows how those inputs are laid out, and [its example](../pr-agent-guidance/description-input-example.md) shows the answer's shape. For a change too large for one pass, `enable_large_pr_handling=true` splits the work in two: [the file walkthrough instructions](../pr-agent-guidance/description-files-instructions.md) and [the summary-only instructions](../pr-agent-guidance/description-summary-instructions.md), each with its input pages.
