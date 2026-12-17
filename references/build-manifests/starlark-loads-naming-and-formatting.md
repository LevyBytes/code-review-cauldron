# Starlark load, naming, documentation and formatting rules

## Loads, Symbols, and Encapsulation

**Key checks:**

- Use `load()` (not `import`), with all loads at the top of the file.
- Minimize exported symbols per `.bzl` file; mark file-private top-level
  symbols with a leading `_`.
- Remove unused loads, variables, and parameters.
- Use macros for simple reuse of target declarations, preferring symbolic
  macros where the supported Bazel versions allow them. Use custom rules when
  analysis-time logic, actions, or provider propagation is needed; report a
  mismatch with those needs rather than the use of a macro alone.
- Flag macro-generated helper targets that are not prefixed with the main
  target's `name` (for example `name_bar` or `_name_bar`).
- Check the effective visibility of helper targets. Targets in symbolic macros
  default to private visibility; targets in `BUILD` files or legacy macros use
  the package's `default_visibility`, falling back to private. Flag unintended
  exposure rather than the absence of an explicit visibility attribute.
- Require a `manual` tag only when a target must be excluded from wildcard
  expansion (such as `:all` or `//...`) for `build`, `test`, or `coverage`.
  The tag does not prevent explicit builds or builds as a dependency, and does
  not filter `query` wildcards. Base findings on the intended target behavior.
- Keep `BUILD` files simple and explicit (DAMP over DRY); avoid top-level list
  comprehensions and shared `deps` variables.

## Naming Conventions

**Requirements:**

- Variables, functions, rules, attributes, and targets use `snake_case`.
- Constants use `UPPER_SNAKE_CASE`.
- File-private top-level symbols start with `_`.
- Rule and macro implementation functions are named `_<name>_impl`.
- Rule names are nouns describing the produced artifact; common suffixes
  include `_library`, `_binary`, `_test`, and `_import`.
- Common attributes follow standard names and types: `srcs` is a `label_list`
  (typically source files), `deps` is a `label_list` (typically _not_ files),
  `data` is a `label_list` (runtime/test data), and `runtime_deps` is a
  `label_list` for dependencies not needed at compile time.
- A macro's `name` parameter is first, and generated targets are prefixed with
  `name` plus `_`.
- Call rules and macros with keyword arguments, spaces around `=`, and `name`
  first.

## Documentation

- Add a docstring at the top of each `.bzl` file and for each public function.
- Document rules, aspects, providers, and attributes using the `doc` argument.
- Rules pass data through well-defined providers; flag provider fields that
  are undeclared or undocumented.
- Use comments to explain _why_, not what the code does.

## Formatting

- Formatting must match `buildifier`; do not nitpick formatting it would
  produce.
- Prefer double quotes for strings.
- Use four-space indentation.
- Use a single blank line between top-level definitions.

## Do Not Report

- Code that already avoids Python-isms correctly, such as using `==` instead of
  `is`, or `fail()` instead of `try`/`except`.
- Formatting that `buildifier` is responsible for.
- Harmless spelling or naming preferences at call sites that resolve correctly.
  Unresolved symbols, invalid labels, and incorrect attribute names remain
  correctness issues.
- The absence of features Starlark intentionally omits (`class`, `while`,
  `import`, recursion, and so on).

Applies to `**/*.{bzl,bazel,star}`, `**/{BUILD,WORKSPACE}`. Source: Open Code Review, `internal/config/rules/rule_docs/starlark.md`, lines 173 to 242, Apache-2.0, copied word for word.
