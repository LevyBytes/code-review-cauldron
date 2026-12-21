# Interleaving checks

Use this page when a state chain involves shared state, retries, async tasks, callbacks or more than one thread or process. Pick the rows that match what the code does, map the actors, state and ordering points onto real code, and then check reachability and protection. A structural resemblance to an example is not a defect.

| Shape in the code | What goes wrong | What actually rules it out |
| --- | --- | --- |
| **Check, then act:** read a cache, flag, status or existence, then act on it | the state changes between the check and the action, even when each step holds the lock separately | one critical section around both, a recheck that proves the action's precondition, or an atomic conditional write |
| **Read, modify, write:** read a value, compute, write it back | two updates overwrite each other | a lock, an atomic operation or a transaction covering the whole sequence |
| **Publication:** one thread fills data and sets a ready flag another thread reads | the flag is seen before the data is complete or visible | a proper publication guarantee, or the data never leaving its thread |
| **Cancellation:** a cancel callback clears busy or loading | a new task starts while the old task or its subtasks still run | the old task and its subtasks have ended before the guard is released; a cancel request is not termination, and hiding the old task's result rules out only the overwrite |
| **Stale callbacks:** old and new requests share state | a late callback overwrites or clears the newer task's state | a request id or version checked before publishing, or an ordering that makes the late callback impossible |
| **Repeated execution:** retries, duplicate messages, double triggers | something that must happen once happens twice | an atomic claim, deduplication or idempotent design covering both state and side effects; equal results alone are not enough |
| **Deadlock:** several locks, or calls made while holding one | opposite lock order or a cycle of waits | a fixed lock order, no waiting while holding a lock, or another proof the cycle cannot form |

For a race, write the interleaving as numbered steps with the state after each. For publication, name the guarantee that makes the data visible. Do not list every combination, and do not force a finding.

## Example orderings

**Separate locks are not one check.** Stock is 1. A locks, sees stock above 0, unlocks. B locks, checks, decrements to 0, unlocks. A locks again and decrements on its old reading, to -1. Each access was locked; the compound step was not.

**Cancelled is not finished.** Task A runs with busy set. The user cancels; the callback clears busy, but A has not exited. The user starts B, which passes the busy check. A and B both write the same result.

**Late answers win.** The user selects X (request A), then Y (request B). B returns first and the page shows Y. A returns later and its callback shows X, because nothing checked which request was current.

**A recheck that works.** The cache is empty when A reads it under the lock. B fills the cache under the lock. A takes the lock again to decide whether to load, rechecks, finds the value and reuses it. The protection is the recheck under the same lock, not the presence of a lock.

Adapted from the concurrency matrix and interleaving examples of code-review-gate (kyy-logs/code-review-gate-skill, MIT); principles restated in this skill's words.
