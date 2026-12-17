# PR-Agent guidance

PR-Agent's reviewer and description prompts, their prompt fragments and settings, its context instructions and its compliance checklist, word for word inside fences. The workflow pages say what each upstream term means in this skill.

- Open when reviewing a change, for PR-Agent's rules on what to flag, what to leave alone and how to word an issue. [Reviewer instructions](reviewer-instructions.md).
- Open when recording a finding's header, content, lines, confidence and fix, or failure modes, TODO sections, a split, ticket compliance or a time estimate. [Reviewer issue fields](reviewer-issue-fields.md).
- Open when writing the review summary: effort, risk level, merge recommendation, security concerns, tests, priority files and score. [Reviewer review fields](reviewer-review-fields.md).
- Open when checking the system prompt's example of ticket compliance, effort, risk, merge recommendation, failure modes, artifact findings and priority files. [Reviewer example: assessment](reviewer-example-assessment.md).
- Open when checking the system prompt's example of score, tests, key issues, security concerns, TODO sections, splits and time estimates, and its answer format. [Reviewer example: issues](reviewer-example-issues.md).
- Open when a review has tickets, CI artifacts, a PR description, a single commit under review or commit messages, for how they are presented and trusted. [Reviewer input: tickets and PR](reviewer-input-tickets-and-pr.md).
- Open when a change was reviewed before, for how active, resolved and dismissed findings are carried forward. [Reviewer input: earlier findings](reviewer-input-findings-and-diff.md).
- Open when checking the user prompt's closing example of score, issues, TODO sections, splits and time estimates. [Reviewer input: example and response](reviewer-input-example-issues.md).
- Open when writing a pull request description, for PR-Agent's rules on title, type, summary and file walkthrough. [Description instructions](description-instructions.md).
- Open when filling a description's type, title, summary, diagram and per-file fields, with the example answer. [Description fields](description-fields.md).
- Open when a description draws on tickets, CI artifacts, the previous title and description, commit messages or the diff. [Description input](description-input.md).
- Open when checking the example answer that closes the description prompt. [Description input example](description-input-example.md).
- Open when checking changed code against naming, dead code, error handling, single responsibility and early return rules. [Compliance checklist](compliance-checklist.md).
- Open when a PR-Agent prompt's diff_hunk_format or skills context needs its full text: the __new hunk__ and __old hunk__ layout. [Diff format and skills prefix](reviewer-diff-format.md).
- Open when deciding which optional review sections are on by default, or what the other review settings do. [Reviewer settings](reviewer-settings.md).
- Open when deciding the default switches for descriptions, questions, documentation, changelogs and help. [Description and tool settings](tool-settings.md).
- Open when a large change's description is split and the per-file walkthrough is written on its own. [File walkthrough instructions](description-files-instructions.md).
- Open when laying out the input for a file walkthrough of a large change. [File walkthrough input](description-files-input.md).
- Open when a large change's description is split and the type, title and summary are written on their own. [Summary-only description instructions](description-summary-instructions.md).
- Open when laying out the files and changes a summary-only description reads. [Summary-only description input](description-summary-input.md).
- Open when checking the example answer of a summary-only description. [Summary-only description example](description-summary-example.md).
- Open when a review gets a repository context artifact, CI artifacts or instruction files, for how PR-Agent tells the model to use them. [Context instructions](context-instructions.md).
