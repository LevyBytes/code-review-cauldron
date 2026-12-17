# Open Code Review guidance

Open Code Review's prompts and delegation steps, word for word: prompts inside fences, the delegation steps as Markdown. The workflow pages say what each upstream term means in this skill.

- Open when reading a file's diff or history with plain read-only Git commands for range, commit or workspace scope. [Delegation: getting diffs](delegation-diffs.md).
- Open when grouping changed files for review, for Open Code Review's grouping rules. [File grouping prompt](file-grouping.md).
- Open when sketching a group's risks, for Open Code Review's plain-text plan and its severity definitions. [Review planning prompt](review-planning.md).
- Open when reviewing a group's files, for Open Code Review's reviewer role, focus rules and reply limits. [File review prompt](review-task.md).
- Open when working through the file checklist, formatting findings, grouping them by severity, reporting coverage and behavior changes, or fixing after a review. [Delegation: review, report and fix](delegation-review-and-report.md).
- Open when fact-checking findings, for the filter's role, its default to approve and the two grounds for removal. [Finding filter: grounds](finding-filter-grounds.md).
- Open when a finding touches memory safety, concurrency, linkage or a behavior change, for the protected subjects, what is no ground for removal and the step order. [Finding filter: method](finding-filter-method.md).
- Open when a finding's quoted code does not match the file, for the rules on copying the exact lines. [Line location prompt](line-location.md).
- Open when tracing a change's effect on callers and users, for the evidence, scope, completion and report rules and the investigation protocol. [Behavior analysis prompt](behavior-analysis.md).
- Open when writing up a behavior analysis as a maintainer brief with a before and after table and pre-merge decisions. [Behavior task and final round](behavior-report.md).
- Open when reviewing whole files in tree mode, for the scan plan, review, deduplication and project summary prompts. [Whole-file scan prompts](scan-mode.md).
- Open when a finding's fields need their exact meaning: path, content, lines, quoted code and suggested fix. [code_comment tool definition](tool-code-comment.md).
- Open when an upstream prompt names task_done, code_search or file_read and you need what each call does. [task_done, code_search and file_read definitions](tools-control-and-reading.md).
- Open when an upstream prompt names file_read_diff, file_find or context_read and you need what each call does. [file_read_diff, file_find and context_read definitions](tools-diff-find-and-context.md).
- Open when the behavior or filter prompts name submit_analysis, report_incorrect_comments or approve_all_comments. [submit_analysis and filter tool definitions](tools-analysis-and-filter.md).
- Open when long review or behavior notes need shortening without losing findings, evidence or open questions. [Context compression prompts](context-compression.md).
