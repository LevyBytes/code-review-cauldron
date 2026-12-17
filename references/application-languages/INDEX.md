# Application language rules

Rule pages for general-purpose application languages. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing Python modules, stubs or notebooks for mutable defaults, None handling, exception scope, async blocking or unsafe deserialization. [Python](python.md).
- Open when reviewing JavaScript, TypeScript or React code for loose equality, any types, hook rules, effect cleanup, async errors or XSS sinks. [JavaScript and TypeScript](javascript-and-typescript.md).
- Open when reviewing Java classes for condition logic, null dereferences, queries in loops or thread-safety defects. [Java](java.md).
- Open when reviewing Kotlin code for null safety, dead code, expression conciseness or collection operation chains. [Kotlin null safety and collections](kotlin-null-safety-and-collections.md).
- Open when reviewing Kotlin coroutines, class and object design, resources and scope functions, performance pitfalls or Java interoperability. [Kotlin coroutines, design and interop](kotlin-coroutines-design-and-interop.md).
- Open when reviewing C# code for nullability, disposal, async void and blocking waits, LINQ enumeration, equality or trust-boundary defects. [C#](csharp.md).
- Open when reviewing Go code for ignored errors, typed nil interfaces, context propagation, goroutine leaks, lock misuse, resource closing or injection. [Go](go.md).
- Open when reviewing Ruby, Rake, gemspec or Rails code for nil and false handling, frozen string mutation, rescue scope, ActiveRecord queries or unsafe evaluation. [Ruby](ruby.md).
- Open when reviewing PHP or PHTML code for type juggling, array references, swallowed exceptions, transactions, SQL binding, output escaping or unserialize. [PHP](php.md).
