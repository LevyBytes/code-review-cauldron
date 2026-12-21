# Review method

How to find, check and write defects in any file, whatever its language. [Running the review](../workflow/running-the-review.md) says when each page applies.

- Open when reviewing a change's state: listing its state chains and tracing each through success, error, timeout and cancellation paths to confirmed, ruled out or pending. [State chains](state-chains.md).
- Open when a state chain involves shared state, retries, async tasks, callbacks or threads: check-then-act, read-modify-write, publication, cancellation, stale callbacks, repeated execution or deadlock. [Interleaving checks](interleavings.md).
- Open when checking the callers of changed functions, contract changes to APIs, schemas, configuration or serialization, performance on changed paths, or whether the tests would catch a wrong answer. [Callers and tests](callers-and-tests.md).
- Open when reviewing a file's changes, to trace data flow, edge values, repetition, concurrency, partial failure, call signatures and replaced lines, follow cross-file patterns and decide whether a defect is new. [Tracing a file](tracing-a-file.md).
- Open when reviewing a file for bugs, security or performance, to check each lane's list of what to look for and what to leave out. [Review lanes](review-lanes.md).
- Open when checking findings before the report, to refute or keep each claim from the code that decides it, and to judge common false-positive classes. [Verifying findings](verifying-findings.md).
- Open when writing a finding's text, severity or confidence. [Writing findings](writing-findings.md).
