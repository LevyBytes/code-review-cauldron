# Verifying findings

Check every finding before it goes in the report. The check asks one thing: is the technical claim true? Whether it is worth reporting was decided when it was found. Remove a finding only when you can refute it; a doubt is not a refutation, and a claim you can neither confirm nor refute becomes a pending item, not a kept finding.

## Check the facts where they are decided

A finding rests on facts the cited lines do not show: what a value can hold, what a caller passes, what runs before the code, how a library behaves. Rereading the cited lines checks none of them.

1. Name each fact the finding depends on that the cited lines do not establish.
2. Read where each is decided: the definition, schema or type; the callers; the guard or middleware before the code; the library's source or its documentation for the version the project uses.
3. Look for a counterexample on this exact path: a parameterized query, a validation, a narrowing, a transaction, a lock, a cleanup or an authorization check, and confirm it runs before the affected operation. A guard on another route does not protect this one.
4. Look for a comment, docstring, doc page or test that says the criticized behavior is intended.
5. Give the verdict with the file and lines that settle it.

## Verdicts

- **Keep:** you traced a reachable path from the trigger to the claimed harm, and checked every fact it depends on.
- **Drop:** checked evidence, cited by file and line, blocks the path or shows the claim is wrong.
- **Pending:** neither. When a fact the claim depends on is still open, move it from the findings to the pending items, as [the report](../workflow/report-format.md) shows, with that fact and the check that would settle it.

## Grounds to drop

- The stated cause is false: the import exists, the value cannot be null, the type is correct.
- The failure path cannot run: an earlier guard prevents it, the branch is unreachable, or the value is validated before use.
- It is style, naming, documentation or formatting with no behavior effect, and no rule page or repository rule asks for it.
- It is a generic "missing X" (rate limit, validation, CSRF token, authorization) with no path where the omission produces a wrong outcome.
- The repository states the behavior is intended, and the finding shows no failure that intent does not already accept. Never drop a security hole, data loss or crash on this ground.
- It repeats a problem an earlier review of the same change already raised, judged by the harm, not the wording: the same crash, hang, wrong result or data loss in the same operation. Quote the earlier words that describe that harm before dropping; a different harm, a consequence of the earlier fix, or the same kind of bug in another operation is a new finding.

## Not grounds to drop

- The trigger is concurrent, adversarial or an edge case. Races, injection and bypasses are real defects.
- The cause sits in another file. Trace it before judging.
- The defect is not on a changed line, when the change activates, exposes or fails to guard it.
- You reasoned that timing, threads or a library make it impossible, but no code you read enforces that.

## Common false-positive classes

Treat each as a question to answer from the code, never as an automatic dismissal:

1. **Resource exhaustion and rate limits.** A missing limit alone is hardening. Report it when input size, cost or amplification is reachable and the harm is concrete, as with credential stuffing, reset abuse or an expensive operation a user can trigger.
2. **Memory safety in safe languages.** Checked safe Rust, Java or Go code rules out memory corruption, but not data races, index panics, nil dereferences or concurrent map crashes.
3. **Log injection.** Dismiss only after checking the encoding and what reads the log.
4. **Server-side requests with a fixed host.** Check redirects, proxies and credentials before treating a fixed host as safe.
5. **Regular-expression denial of service.** Check the input bound and the real backtracking cost against the service's latency.
6. **Environment variables and flags.** Ask who sets them. An administrator's choice is trusted; a tenant's, job's or CI user's value crossing a privilege boundary is not.
7. **Random-looking identifiers.** A UUID is not an authorization check.
8. **Client-side checks.** Cite the server-side check for the same operation; a UI guard protects nothing.
9. **Secrets on disk.** Check permissions, owner and who can read the file.

## Findings against repository rules

A finding that the change breaks a rule in the repository's own rule file is not a bug finding, so the style ground does not apply. Drop it only when the quoted rule is not in the file, does not apply to this path, or the cited line does not break it or was not changed.

Adapted from the verifier prompt of Kodus (kodustech/kodus-ai, AGPL-3.0) and the skeptic prompt of Bug Hunter (codexstar69/bug-hunter, MIT); principles restated in this skill's words.
