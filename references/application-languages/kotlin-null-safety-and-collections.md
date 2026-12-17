# Kotlin null safety, conciseness and collection rules

### 1. Null Safety
- **Issue**: Nullable types not handled correctly, leading to potential `NullPointerException`.
- **Key checks**:
  - Avoid overusing `!!` (non-null assertion); prefer safe calls `?.` or the Elvis operator `?:`.
  - Ensure nullable properties from data classes or API responses are handled properly.
- **Bad example**:
  ```kotlin
  val length: Int = text!!.length // Risk: text may be null
  ```
- **Improvement**:
  ```kotlin
  val length: Int = text?.length ?: 0 // Safe handling
  ```

#### Dead Code
- Code blocks that can never be reached (e.g., branches where the condition is always false, code after a return statement)
- Variables that are declared but never read or referenced
- Large blocks of commented-out code (with no apparent intent to preserve)

### 2. Function and Expression Conciseness
- **Issue**: Redundant code undermines Kotlin's conciseness.
- **Key checks**:
  - Use `=` to simplify single-expression functions (e.g., `fun sum(a: Int, b: Int) = a + b`).
  - Replace complex `if-else` chains with `when`.
  - Avoid unnecessary `return` (e.g., use expression results directly in lambdas).
- **Bad example**:
  ```kotlin
  fun getGrade(score: Int): String {
      if (score >= 90) return "A"
      else if (score >= 80) return "B"
      else return "C"
  }
  ```
- **Improvement**:
  ```kotlin
  fun getGrade(score: Int) = when {
      score >= 90 -> "A"
      score >= 80 -> "B"
      else -> "C"
  }
  ```

### 3. Collection Operation Optimization
- **Issue**: Inefficient collection operations causing performance problems.
- **Key checks**:
  - Prefer `Sequence` for large collections (lazy evaluation reduces intermediate objects).
  - Avoid redundant operations (e.g., merge multiple `filter` calls into one).
  - Use `groupBy`, `associate`, etc. instead of manual iteration.
- **Bad example**:
  ```kotlin
  val evenSquares = listOf(1, 2, 3).map { it * it }.filter { it % 2 == 0 } // creates intermediate collections
  ```
- **Improvement**:
  ```kotlin
  val evenSquares = listOf(1, 2, 3).asSequence()
      .map { it * it }
      .filter { it % 2 == 0 }
      .toList() // lazy evaluation
  ```

---

Applies to `**/*.{kt,kts}`. Source: Open Code Review, `internal/config/rules/rule_docs/kotlin.md`, lines 1 to 62, Apache-2.0, copied word for word.
