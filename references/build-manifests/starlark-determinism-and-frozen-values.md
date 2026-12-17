# Starlark Code Review Guide

> Guidance for AI reviewers. Starlark is a deterministic, hermetic configuration
> language (a dialect of Python) used primarily by Bazel. It is **not** Python:
> the syntax is a strict subset, but the semantics differ, and many Python
> features are intentionally absent. Unless noted, this guide assumes Bazel's
> Starlark dialect. Check the repository's Bazel version (for example in
> `.bazelversion`) before reporting version-dependent language or API issues.

## Obvious Typos or Spelling Errors

- Spelling errors in variable, function, provider, rule, attribute, and target
  names **at their declaration sites**. At call sites, ignore harmless naming
  preferences when the referenced symbol or attribute is valid; report
  unresolved symbols, invalid labels, and incorrect attribute names.
- Spelling errors in `fail()` or `print()` messages, comments, and docstrings
  that affect readability.
- Typos in `load()` symbol names and label strings (these can cause load or
  analysis failures).
- Misspelled attribute names in rule or macro calls (for example `sorce` instead
  of `srcs`), because they are usually a runtime error or are silently ignored.

## Determinism and Purity

Starlark is designed to be deterministic and side-effect free. Review code that
could break hermeticity.

**Key checks:**

- No reliance on wall-clock time, randomness, host filesystem state,
  environment variables, or network access in ordinary `.bzl` or `BUILD` code.
- Rule implementations must produce the same result for the same inputs and
  `ctx`.
- Repository rules may perform network or filesystem access, but their result
  must still be deterministic for a given set of inputs.
- No `print()` in production code (see Error Reporting).

## Recursion and Termination

**Key checks:**

- No direct or mutual recursion; Starlark rejects recursion at runtime.
- No `while` loops; Starlark has only `for` loops over finite sequences.
- Starlark `for` loops always terminate because they iterate over finite
  collections; `break` and `continue` cannot make a loop non-terminating, so
  flag excessive iteration cost instead (see Depsets and Efficiency).
- Avoid deeply nested comprehensions that make termination or cost hard to
  reason about.

## Frozen Values and Mutation

Starlark favors immutability. Only `list` and `dict` are mutable, and only
inside the evaluation context that created them. Bazel 8.1 also added a
mutable core `set` type, so `set` values are subject to the same rules.

**Key checks:**

- Do not mutate a value loaded from another `.bzl` file, a rule attribute, or a
  value returned by a rule or provider; those values are frozen.
- Do not mutate a collection while iterating over it (a dynamic error).
- Avoid mutable default arguments; defaults are evaluated once and shared
  across calls.
- Do not rely on object identity; Starlark has no `is` operator.

**Example:**

```python
# Bad: mutates a frozen value
# other.bzl
load(":defs.bzl", "registry")

def use():
    registry.append("x")  # runtime error: registry is frozen

# Good: the function owns the mutable value; loaded module globals are frozen
# after evaluation and cannot be mutated from another file
def register(name):
    registry = []
    registry.append(name)
    return registry
```

```python
# Bad: mutable default argument is shared between calls
def add(name, names=[]):
    names.append(name)
    return names

# Good: use None and create the list inside
def add(name, names=None):
    names = names or []
    names.append(name)
    return names
```

Applies to `**/*.{bzl,bazel,star}`, `**/{BUILD,WORKSPACE}`. Source: Open Code Review, `internal/config/rules/rule_docs/starlark.md`, lines 1 to 95, Apache-2.0, copied word for word.
