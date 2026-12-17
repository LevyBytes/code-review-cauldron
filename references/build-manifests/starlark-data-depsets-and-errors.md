# Starlark data handling, depset and error reporting rules

## Safe Data Handling (Python Differences)

**Key checks:**

- Ordered comparisons (`<`, `<=`, `>`, `>=`) generally require operands of the
  same type, but mixed `int`/`float` comparisons are also supported.
  `==` and `!=` may compare across types.
- Strings are not iterable; use `s.elems()` to iterate over characters.
- Dictionary literals cannot contain duplicate keys.
- Dictionary iteration order is deterministic.
- There is no implicit string concatenation; use `+`.
- Modern Bazel Starlark integers have arbitrary precision and exact integer
  arithmetic. Check bounds required by a particular API separately; do not
  assume a language-wide signed 32-bit limit.
- Use `struct()` instead of `class`; use `provider()` for rule outputs.
- Bazel 5.0 and later support lambda expressions and nested `def` statements
  in `.bzl` files. Check the repository's supported versions and file context
  before reporting these constructs; `BUILD` files restrict function definitions.
- There is no `import`; use `load()`, placed at the top of the file.
- There is no `global` or `nonlocal`.

**Example:**

```python
# Bad: Python-style exception handling does not exist
def lookup(data, key):
    try:
        return data[key]
    except KeyError:
        return None

# Good: check first and fail with a clear message
def lookup(data, key):
    if key not in data:
        fail("missing key %r in %r" % (key, data))
    return data[key]
```

## Depsets and Efficiency

**Key checks:**

- Aggregate transitive information with `depset`; do not flatten transitive
  depsets with `to_list()` inside a loop, which is O(N^2) over the dependency
  graph.
- Avoid `depset.to_list()` except for debugging.
- Build a depset in a single call; do not construct depsets inside a loop.
- Use `ctx.actions.args()` for command lines instead of flattening depsets or
  building giant strings.
- Pass depsets directly as action inputs; do not convert them to lists.

**Example:**

```python
# Bad: repeatedly flattening depsets with to_list() is O(N^2)
files = []
for dep in ctx.attr.deps:
    files += dep[MyProvider].files.to_list()

# Good: keep the depsets nested and merge once
files = depset(
    direct = ctx.files.srcs,
    transitive = [dep[MyProvider].files for dep in ctx.attr.deps],
)
```

## Error Reporting

**Key checks:**

- Use `fail()` to report validation errors and unrecoverable conditions.
- `print()` is for debugging only; it must not appear in production code, or it
  must be gated behind a hardcoded `DEBUG` flag.
- Error messages should name the offending value and the expected condition.
- Do not silently swallow errors, and do not return `None` where the caller
  expects a value without documenting that behavior.

Applies to `**/*.{bzl,bazel,star}`, `**/{BUILD,WORKSPACE}`. Source: Open Code Review, `internal/config/rules/rule_docs/starlark.md`, lines 96 to 172, Apache-2.0, copied word for word.
