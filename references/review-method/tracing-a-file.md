# Tracing a file for defects

Find defects by following what the code does, not by matching shapes. A line that looks like a known bug is a lead; it becomes a finding only once you have followed it to a wrong outcome.

## Read before judging

1. Read the whole changed function, not only the hunk. A condition starts at its `if` and ends after its last branch; a hunk that cuts through one is not enough to judge it.
2. Read the inputs: where each parameter, field and return value comes from, and what values it can hold. Read the definition, schema or type that decides this, not the line that uses it.
3. Read the callers of anything whose signature, return shape or behavior changed, and the callees the change starts using.
4. Read the tests that exercise the code. They say what the author meant; compare that with what the code does.

## Questions for each changed function

- **Data flow.** Follow each value through assignments, branches and returns. Does the value checked match the value used? A guard on `request` that protects a later use of `resolved_request` protects nothing.
- **Edge values.** What happens with null, empty, zero, `false`, negative, the maximum, or a string with separators in it? Does a truthiness check treat a valid zero as missing?
- **Repetition.** What happens on the second call, a retry, a replayed webhook, or a double click? Does persisted state from the first call change the second?
- **Concurrency.** Can two requests, threads or tasks interleave between a check and the write that depends on it?
- **Partial failure.** When step three of five fails, what did steps one and two leave behind? Is cleanup skipped when one cleanup step throws?
- **Signatures.** Does each call pass the number, order and types of arguments the definition takes? Is a new option passed at the boundary but never threaded through to where it is used?
- **Delegation.** Does a wrapper, proxy or cache call the object it wraps, or itself?
- **Replacements.** For each removed line beside a new one, name what the old line did (a check, a call, a release, a default, a fallback) and confirm the new code still does it on every path that needs it.

## Cross-file patterns

Trace both sides of each boundary the change touches:

- The caller assumes a value is validated or non-null; the callee assumes the caller checked.
- An error is caught and swallowed, and the caller reports success.
- `"0"`, `0` and `false` mean different things on the two sides of a boundary.
- A later step fails and nothing rolls back the earlier side effects.
- A second route or entry point reaches the same operation without the guard the first one has.
- Shared state is read and written by more than one path with no coordination.

## New or older

Decide whether each defect was introduced by the change. An older defect belongs in the report only when the change makes it reachable, removes the guard that kept it out of reach, or makes it much more likely. Otherwise leave it out or mention it apart from the findings.

## Keep going

A file can hold several independent defects. After the first, challenge the remaining changed functions in the same file. Do not reread the same lines for reassurance; reread only to answer a new, concrete question.

## What is not a finding

Style, naming and formatting that no rule page asks for; a speculative risk with no path you can name; a defect that exists only in unchanged code; and missing hardening with no reachable harm.

Adapted from the review prompts of Kodus (kodustech/kodus-ai, AGPL-3.0) and the hunter prompt of Bug Hunter (codexstar69/bug-hunter, MIT); principles restated in this skill's words.
