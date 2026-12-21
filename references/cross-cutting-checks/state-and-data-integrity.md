# State and data integrity checks

Defects that leave data or state wrong after a path that looks finished. They recur in every language, and most surface only on a failure, a retry or an unusually large input. Trace each with the [state chains](../review-method/state-chains.md) method.

## Incomplete data treated as complete

A read that failed, timed out or was cut short produces an empty or partial result, and later code treats it as the whole. The classic loss: an unreadable settings file loads as an empty list, and the next save writes that list back, deleting everything else.
- **Flag** a load whose failure (other than "the file does not exist") falls through to an empty or partial value that a later save, sync, cleanup or report can act on; a list truncated by a buffer or page limit that is saved or shown as complete; results gathered until a deadline that are reported as complete.
- **Leave it** when a failed or partial load blocks later writes, or the result carries a completeness flag every consumer checks.

## A count that disagrees with its list

An API returns a count and a list (completed files, affected rows, pages), and the code trusts one without checking the other, then acts on it: deleting the files it did not list, or reporting the count as success.
- **Flag** cleanup, deletion or a success report that relies on the list or count alone when the two can disagree. Reconcile them, recover or report what is missing, and only then clean up.

## Limits checked at one stage only

A size, count or length limit is checked when data enters, but a later step can change the data: a rewrite, an inspection callback, a merge, a transform or a format conversion. Or a per-item limit is checked while a shared buffer for all items is not.
- **Flag** a value that is transformed after its limit check and never checked again; a fixed buffer shared by a variable number of records whose sum can exceed it; a per-item reserve that does not account for the items after it.
- **Check:** after every step that can enlarge the data, every limit that applies to the result.

## Buffers against the longest input

Compare each fixed buffer with the longest value that can reach it: the platform's path limit, a protocol field's maximum, a guest-supplied string, and a message that combines several of them. Formatting functions that refuse to truncate (the secure CRT's `_s` family without `_TRUNCATE`, `snprintf` whose result is not checked) end the process or lose the message on overflow.
- **Flag** a buffer smaller than the sum of the values formatted into it, with the arithmetic in the finding: "two 120-character paths plus the text exceed the 256-character buffer".

## Side effects before a check that can fail

A request changes several things, and one change happens before a check that is already known to fail, so the request is refused after it has partly applied, such as a disk that grows before the mapping save that refuses the request.
- **Flag** any change applied before the validation of the rest of the same request. Check everything first, then change anything, or roll back on refusal.

## A later failure overwrites an earlier success

A status, error or state field is set from the latest event without regard to what already succeeded, so a failure in a later, unrelated step marks working items as failed (or a late success hides an earlier failure).
- **Flag** a write that replaces a terminal or healthy state without checking it. Only items still in progress should take the new status.

## A retry that succeeds keeps the failure state

The first attempt fails and the code records the failure (a lock kept, a marker set, a resource flagged as unclean). The retry succeeds, but nothing clears the record, so later operations stay blocked until a restart.
- **Flag** failure bookkeeping done before the final attempt. Decide on the outcome of the last attempt only.

## The same rule on one path only

A guard (a reservation, a lease, a lock, a validation, an authorization check) is honored by the main path but not by a second path that touches the same resource: a settings probe, an open, a status query, a recovery path, a headless or API entry point.
- **Flag** each path to the resource that skips a guard another path applies. List every entry point that reaches the resource, not only the changed one.

## Results read from text that echoes input

The code looks for a marker (`OK`, `FAIL`, `READY`, `hr=0x`, an exit line) anywhere in output that also contains user-chosen text, such as a folder name, a file name or a message. A name containing the marker changes the result.
- **Flag** a search of the whole line or stream. Read the marker only from its fixed position, or use a structured result.

## Errors raised before the reporting block

A step that can fail runs before the `try`, handler or wrapper that reports errors (a compile step, an import, an early setup call), so a failure ends the process silently and the caller only sees a timeout.
- **Flag** a failing step outside the block whose job is to report failures.

## Identity not rechecked between check and use

A path, handle or name is checked (not a link, inside the allowed root, empty, owned by the right user) and then used again by its name, so it can be replaced in between. An existing object reused without the checks a new one gets is the same flaw.
- **Flag** a check followed by a use through the name. Hold the handle, or compare the object's identity (file id, inode) after use, and apply the same checks to an object that already exists.

Patterns drawn from CodeRabbit, Greptile and Qodo findings confirmed and fixed in the skill owner's pull requests; restated in this skill's words.
