# Functional language rules

Rule pages for functional and ML-family languages. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing Scala code for null and Option handling, collections and laziness, Future and ExecutionContext blocking, pattern exhaustivity and erasure, or initialization order. [Scala options, collections and futures](scala-options-collections-and-futures.md).
- Open when reviewing Scala equality and hashing, numeric conversions, exceptions and resource safety, Java or native interop, binary compatibility, dynamic execution or test correctness. [Scala equality, errors and boundaries](scala-equality-errors-and-boundaries.md).
- Open when reviewing Clojure, ClojureScript or EDN for lazy sequences escaping resource scope, swap! side effects, dynamic bindings, macro hygiene or read-string on untrusted data. [Clojure](clojure.md).
- Open when reviewing F# code for incomplete matches, Option.get, disposal with use, task cancellation, sequence re-enumeration or .NET interop nulls. [F#](fsharp.md).
- Open when reviewing Elm code for dropped update messages, Maybe defaults, port decoding, JSON decoder drift, leftover Debug calls or elm.json versioning. [Elm](elm.md).
- Open when reviewing Haskell code for partial functions, space leaks from laziness, bracket-safe resources, async exceptions, STM misuse, orphan instances or unsafe FFI. [Haskell](haskell.md).
- Open when reviewing OCaml, ReasonML or dune files for non-exhaustive matches, aliasing of mutable values, exception-versus-result handling, functor contracts or Obj.magic. [OCaml and ReasonML](ocaml.md).
