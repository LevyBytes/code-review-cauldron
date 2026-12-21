# Reviewing by state chains

Review a change one state chain at a time. A chain is a piece of state the change touches (a job, a lease, a cache entry, a flag, a file, a session) together with every entry point that reads or writes it. Most serious review findings are about what a chain is left holding after a path finishes, fails, times out, retries or is cancelled.

## Find the chains

1. From the diff, list the entry points and branches whose behavior changed: public functions, handlers, callbacks, loops, state machine steps.
2. Name the state each one reads or writes, and group entry points that share state into one chain.
3. For each piece of state, write down its contract before judging: what values it may hold, who may change it, and what must hold after each step. Take the contract from the interface, its documentation, the tests or a clear invariant in the code. If no contract can be established, that is a pending item, not a finding.

## Trace each chain

Trace every write as **entry point → state read → guard → state write → what runs next**, and compare it with the contract:

- Is the guard checked against the state as it is when the write happens, or against an earlier copy?
- Does the write happen only when its condition is met, and do side effects (messages, files, callbacks, reports) run only after it?
- Judge the success, error, timeout and cancellation paths **separately**, even when one wrapper handles all of them. A path that ends in an error must not report success, keep partial results it promised to drop, or drop results it promised to keep.
- After a partial failure, what state and resources remain? Is a retry or a second call safe with that state, or does it repeat a side effect that must happen once?
- When a validation range, default or branch changed, list the inputs newly accepted and newly rejected, and check each against the change's purpose.
- Where async work, threads or callbacks are involved, name the thread or task each step runs on, whether a callback runs at once or later, and when a task actually ends. Use the [interleaving checks](interleavings.md).

## Fill gaps only on purpose

Read more only to answer a named question that could change the judgment, and decide first where the answer lives.

- For a library or framework call the judgment depends on, read the declaration, documentation or source for the version the project uses; never judge from the method's name or a same-named overload.
- For a model, cache or factory, follow how the object is obtained to the actual implementation and any overrides.
- For a protocol or platform API, read its specification or the platform's documentation for the version the code targets, and cite the section.
- When two sources disagree and nothing new can settle it, stop. Record a pending item stating both sides and what happens under each reading; do not pick one to dismiss the risk.

## Close each path

Every traced path ends in one of three states:

- **Confirmed:** a reachable input or ordering leads to a contract break. Write a finding.
- **Ruled out:** cited code blocks it. A ruling covers only the consequence its evidence covers; other contracts on the same path are judged on their own.
- **Pending:** a named gap remains (a missing contract, an unknown caller, an unconfirmed library or protocol behavior, a version that decides reachability). Record it as a pending item, as [the report](../workflow/report-format.md) shows, with what evidence or decision would settle it.

A path the repository's own calls or tests establish is not pending just because no outside caller was found. Move on when a chain is closed, and return only with new evidence or a concrete counterexample.

## Two input checks

- **Parsing and validation.** When regular expressions or string operations pull out fields, build a pair of inputs that differ only in a way the syntax allows, such as spaces around `=` or a different quote, and trace both to the parsed value and the validation after it.
- **Encoding and decoding.** When a value is written into text (a template, a query, a config file, a command line) and later read back, pick a reachable value with a quote, a backslash or a newline and follow it through the writer, the renderer and the reader on the old and new paths.

Adapted from the behavior-review probe of code-review-gate (kyy-logs/code-review-gate-skill, MIT); principles restated in this skill's words.
