# Security policy

Code Review Cauldron includes review guidance, a local planner and a coverage checker.

## Supported versions

The latest commit on the default branch is supported.

## Reporting a vulnerability

Report a vulnerability privately through this repository's [Security tab](https://github.com/LevyBytes/code-review-cauldron/security/advisories/new) ("Report a vulnerability"). This keeps the report private until a fix is ready.

Include what you observed and why it is a security problem, the page or script and the prompt or command that reproduce it, the commit you installed (`git rev-parse --short HEAD` in the skill's folder), your agent and its version, and your operating system.

Keep working exploits, and files made to trigger a problem, out of public issues; send them only in the private report. A bug with no security risk is welcome as a normal [issue](https://github.com/LevyBytes/code-review-cauldron/issues/new).

## Software design

- **Pages are read as text.** Installing or loading the skill runs nothing: an agent reads `SKILL.md` and the reference pages as text when a task calls for them. A page that tells an agent to send your data somewhere, to turn off its permission prompts, or to run a command without showing it to you is in scope for a report.
- **Commands in pages are examples.** Your agent runs a command or code from a page only through its own tools, as its permission settings allow.
- **Review planning.** The planner uses read-only Git operations to list changes and read source snapshots. It inspects eligible files, including old and new content, and can read a supplied dependency graph and previous review. It excludes protected paths and writes the requested plan outside the reviewed repository.
- **Coverage.** The checker reads plans, reports and optional prior results. For version 2 it verifies local source or reads pinned Git blobs. It can compile Python suggestions in memory without executing them. With `--previous` it saves an accepted successor beside the prior result unless `--check-only` is given. Keep the history in one trusted private folder outside the reviewed repository. These files can contain private source and review evidence.
- **Tests.** The tests use temporary fixtures and do not change Git history.
