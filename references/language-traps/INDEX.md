# Language traps

Short lists of code that looks correct at a glance and is not, per language. The rule map adds each page to the file's rule pages, so it is read beside the language's own rules.

- Open when reviewing Python for mutable defaults, `is` on values, zero treated as missing, broad exception handlers, unstable `hash()` keys or Django queryset indexing. [Python traps](python.md).
- Open when reviewing JavaScript or TypeScript for async `forEach`, missing awaits, `||` versus `??`, casts and non-null assertions, `Promise.all` without cancellation or ignored interface parameters. [JavaScript and TypeScript traps](javascript-and-typescript.md).
- Open when reviewing Go for captured loop variables, typed nil interfaces, deferred `Close` errors, shadowed `err`, shared slice arrays or value receivers. [Go traps](go.md).
- Open when reviewing Java for boxed-number equality, unboxing nulls, `equals` without `hashCode`, `String.split` limits, provider fallbacks or new abstract interface methods. [Java traps](java.md).
- Open when reviewing Ruby for `||=` on `false`, line-anchored regular expressions, unanchored allow lists, case-sensitive lookups, `send` or inline `rescue nil`. [Ruby traps](ruby.md).
