# Writing findings

## One problem per finding

Each finding describes one defect: one cause and the failure it leads to. Count problems by fixes: if correcting it takes two independent edits, even on the same line, it is two findings, each anchored to its own lines. A second sentence that starts "also", "additionally" or "the same applies to" is the sign that a second finding has crept in; split it out or drop it. The fix covers that one defect and adds no unrelated hardening.

## What, why, how

Write `content` in at most three sentences:

1. **What:** the exact problem, naming the value, call or path. "`processItem` receives `None` when the collection is empty."
2. **Why:** the concrete consequence. "That raises `TypeError` on every request with no configured items."
3. **How:** the fix, only when the correct code is clear from what you read. Leave it out rather than guess.

No filler and no vague claims such as "this could cause issues". `behavior` holds the observed failure and `evidence` the lines that prove it, as [the report](../workflow/report-format.md) lists.

## Scenario, check and fix

Give each finding these fields as well:

- `scenario`: one sentence naming the input, event or ordering and what then happens, written before any explanation. "If Windows reports two completed files but lists one, cleanup deletes the second page and the caller gets no warning."
- `verified_by`: how the claim was checked, naming the lines, callers, spec section or documentation read. "The existing `vsmb-empty` path goes from `ERROR_ALREADY_EXISTS` straight to the grant at `vm_mappings.c:720`."
- `fix`: an object with `lines` (the ranges to change, such as `src/scan.rs:785-824`), `change` (the fix in a sentence or two) and `test` (the test that would fail before the fix and pass after). Leave out `change` when the right fix is not clear, never `test`.
- `outside_diff`: `true` when the defect sits in unchanged code that the change makes reachable or newly harmful; anchor it with a `dependency` on the changed line, as [the report](../workflow/report-format.md) says.
- `new`: `true` when no earlier review of the same change raised it, judged as [verifying findings](verifying-findings.md) judges repeats.

## Severity

Judge severity by impact, not by category, and take the highest level whose description fits.

- **Critical:** a failure or exception in normal operation; a security hole that grants access without authorization; data lost or corrupted; a core feature that does not do its job; a hang or endless loop; a value computed and thrown away when the feature needs it.
- **High:** a crash or wrong output on a common input; a leak of memory, connections or files; a logic error in a business rule; a likely null dereference; a race under normal load; severe slowdown under normal load; privilege escalation by a signed-in user.
- **Medium:** a wrong result for some valid inputs; a silent failure in a reachable edge case; inconsistent error handling on a secondary path; a moderate inefficiency; a deprecated API.
- **Low:** style, documentation, naming, unused declarations or a refactoring suggestion with no behavior effect.

A finding rated high or critical because it breaks a contract cites the contract it breaks: the full signature and the file and line of the interface or method declaration, the documentation, the test or the code invariant. Without that, it is at most medium and says "contract not checked". Once a break at a public boundary (an API, a cache, a state query, a state machine) is shown for a reachable input, unchecked effects further downstream do not lower it.

Every security problem is at least high, and critical when it is easy to exploit. A runtime exception is at least high, and critical on the main path. A missing `try`/`catch` is usually medium, since another layer may handle the error. These are the four `severity` values that [Open Code Review's delegation steps](../open-code-review-guidance/delegation-review-and-report.md) allow.

## Confidence

`confidence` from 0 to 10 estimates how likely full verification is to confirm the finding at its stated severity:

- **9 to 10:** the trigger is traced end to end, both sides of each boundary are read, and the impact is shown.
- **7 to 8:** strong evidence in the code, with some doubt left; an untraced caller keeps it here.
- **5 to 6:** plausible, with a named precondition still unchecked. It goes to the pending items, not the findings, until that check is done.
- **Below 5:** leave it out.

Never raise a score to clear the bar; do the check instead.

Adapted from the writing rules and severity prompt of Kodus (kodustech/kodus-ai, AGPL-3.0) and the severity and confidence guidance of Bug Hunter (codexstar69/bug-hunter, MIT); principles restated in this skill's words.
