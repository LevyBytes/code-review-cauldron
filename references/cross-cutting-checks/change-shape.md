# Checks on the shape of a change

These defects show in how the change differs from the old code, in any language. Each line can read correctly on its own; the defect is in what the change removed or left unchanged.

## A replacement drops an effect

For each removed line beside a new one, list what the old line did: a condition, a call, a resource release, error handling, a slice bound, an initial value, a retry, a status, a parser key. Compare with the new code, its control flow and its callers.
- **Flag** an effect the change never restores. Name the lost effect, the input or path that needs it, and the result; cite the replacement line.
- **Leave it** when a renamed call has the same effect, when the old line moved and still runs on the paths that need it, when other code preserves the effect, or when the change removes the behavior on purpose and the code supports that.

## A returned shape loses a key

A function, endpoint, query or view returns structured data, and a key or column on the old side is gone or renamed on the new side. Nothing fails in the producer; every reader of the old key now gets nothing.
- **Flag** a removed or renamed key, or a dropped column, unless the change visibly updates every consumer. Search for the key name, the function name or the route to find consumers. When a consumer is out of view and you cannot confirm it changed, still raise it as a broken contract.

## Configuration disagrees with code or docs

A config file, environment template or schema changes on one side only. Check each changed key, default, type, enum value and required field against the code that reads it and the docs that describe it.
- **Flag** a changed line that contradicts its reader or a doc line, quoting the conflicting line. It is major when it breaks parsing or changes runtime behavior, minor when only an example or a documented default is wrong.
- **Leave it** for lockfiles, generated output, deliberate invalid test data, standard metadata keys the parser ignores, or a change that updates code, config and docs together.

## Documentation disagrees with code

Check each concrete claim in changed docs, and docs that name a symbol, flag or key the change edits: commands, flags, environment variables, config keys, defaults, limits, exit codes, paths, routes, example calls and stated behavior.
- **Flag** a doc line the code contradicts, quoting the code that proves it. It is major when a documented command, flag, default or example fails when run, minor when it only misleads.
- **Leave it** for changelogs, release notes, plans and logs that record history, marked placeholders, and differences of wording only.

## New state that nothing reads

The change adds state a user can change (a toggle, a selection, a filter, a stored setting), and an output that should depend on it (a count, a banner, a list, a payload) is computed from a constant, a duplicate copy or another source.
- **Flag** each output that should reflect the new state and does not read it. Look also for a status value no branch produces, and for the same figure computed from two sources that can disagree.
- **Leave it** when the static source is intentional and documented.

## Migration order

A migration refers to a table, column or function that a later migration creates, so a fresh database fails to apply them in order.
- **Leave it** when the object comes from an earlier migration, a baseline schema that always runs first, an extension or the database itself, or the reference sits in a comment or string.

Adapted from the change-shape, drift and migration lenses of OpenQodex (openqodex/openqodex, Apache-2.0); principles restated in this skill's words.
