# Callers, contracts and tests

## Callers of what changed

For each function whose signature, return meaning, exceptions or side effects changed, including changes made only in its body, answer:

- **Who calls it, and how many?** More callers mean a wider effect.
- **Are any callers outside the repository?** Outside callers cannot change in step, so the old contract must keep working.
- **Did each caller need a change, and did it get one?** For a caller that needed one and did not, name the call path, the trigger and the result.
- **Could overload or dispatch now pick a different function?** A same-named overload taking the call is a silent break.

Trace one level of callers by default, and go further only for a named question. Search for the function, type and factory names together, scoped to source and tests.

## Contract changes

Check whether the change alters something another party depends on:

- fields added, removed or changed in an HTTP, RPC or message body;
- a database schema change that old code or old rows cannot handle (a dropped or retyped column, not a new nullable one);
- renamed configuration keys or environment variables, across every environment that sets them;
- a changed serialization format, such as field names, date formats or enum spellings.

Report a break with the affected callers, data or deployments and what happens to them. A compatible change is not a finding because it lacks a written compatibility plan.

## Performance and structure on the changed paths

Check new queries inside loops, unbounded collections, full scans, blocking calls and batch sizes, following caches and proxies down to the real I/O before counting queries. Without measurements, describe the path, the data size it applies to and the consequence; do not claim a target is met or missed. Structural concerns (mixed responsibilities, a new dependency cycle, a broken dependency direction, an abstraction nothing needs) are findings only with a concrete breakage; otherwise they are suggestions, kept apart from defects.

Not findings: a renamed function with no callers found, or "someone could call it this way" without naming the caller. The opposite mistake is checking only callers inside the repository when the interface is public.

## Tests of the change

First decide whether a failing or missing test shows a regression in the code or a problem in the test. Then check the tests that cover the change:

- **Assertions:** would each test fail if the code returned a plausible wrong answer, such as an off-by-one, an empty result or the old behavior? A test that only runs the code, or asserts something always true, proves nothing.
- **Scenarios:** are the change's boundaries, failure paths, retries and concurrency covered, where they apply?
- **Stability:** does a test depend on run order, wall-clock time, timing or an outside service?
- **Changed tests:** was a test deleted, skipped, commented out or weakened? Judge whether a real check was lost, given the stated reason and any replacement.

Coverage numbers do not show that tests are effective, and these checks are reasoning, not executed proof. With only part of the repository at hand, say "no relevant tests in the material reviewed", never that the project has none. A missing test is not high severity by itself.

Adapted from the impact-analysis and test-coverage probes of code-review-gate (kyy-logs/code-review-gate-skill, MIT); principles restated in this skill's words.
