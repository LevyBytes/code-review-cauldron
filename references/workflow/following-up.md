# Following up on earlier findings

When a pull request already has review findings, from a bot, a person or an earlier cauldron run, a follow-up review settles each one. A finding is fixed, still open, written by another change, or wrong. Each verdict rests on evidence that someone else can repeat.

## Place each finding

Plan the pull request in range mode from its base to its head, then call `prior_findings` on the [MCP server](mcp-server.md) with the plan, the repository as `owner/name` and the pull request number. It reads the review threads and the heads of earlier pull requests with read-only GitHub queries of 50 items each. It writes `prior.json` with each thread's first comment: its author, claim, file and lines, the commit it was made on, and whether the thread is resolved or outdated. Each finding also gets two facts from read-only Git:

- `origin` comes from `git blame` of the finding's lines at its commit. `in_change` means one of the pull request's own commits wrote a line: those on its first-parent line from the base. `merged_in` means the lines came in through a merge from another branch, such as an earlier pull request merged into this one. `earlier_pull_request` means every commit that wrote them is part of the head of an earlier pull request this one is stacked on, listed in `pull_requests`. Those come from "stacked on #N", "built on #N" or "based on #N" in the description, plus any given in `earlier_pull_requests`. This covers a branch started from an earlier pull request's branch, where Git alone cannot tell the two apart. `inherited` means the lines are older than the base. `introduced_by` lists each writing commit with its subject and pull request.
- `since` says whether the lines changed between the finding's commit and the head: `changed`, `unchanged` with their place at the head in `head_lines`, or `file_removed`.

A comment on deleted lines has origin `removed_side`. A finding whose commit is not in the local repository has both facts `unavailable`; say so in its verdict rather than guessing.

## Decide each finding

The facts only say where the lines came from. Read the code to decide what the claim means now:

| Verdict | When |
| --- | --- |
| `fixed` | The claim no longer holds at the head. When its lines are unchanged, the fix is somewhere else: give `fixed_at`, a `path:line` this change made, such as a new guard in the caller. |
| `open` | The claim still holds and this change is responsible for it. |
| `inherited` | The claim still holds, but another change wrote the lines (origin `merged_in`, `earlier_pull_request` or `inherited`). It belongs in a follow-up issue, not in this pull request. |
| `inherited_reachable` | Another change wrote the lines, but this change's code now reaches them, so the defect can show up through this change. Name the path in the note. |
| `invalid` | The claim was wrong. The note says which fact disproves it. |

Record the verdicts in `report.json` under `prior`, as [the report](report-format.md) shows. Each verdict has a `note` and `evidence`: the tool calls, lines and sections that decided it.

## Show the chain

Pass the same `log` file to every tool call. `analysis_chain` renders it as a collapsible Markdown section that lists each call, its arguments and what it returned. Paste that section into the reply or the report, so the reader can check how each verdict was reached. Then call `check_coverage` with `prior`. It refuses a finding left without a verdict, a verdict without evidence, an inherited verdict for lines this change's own commits wrote, and a fixed verdict on unchanged lines without `fixed_at`.
