# Kotlin coroutine, class design, resource and interop rules

### 4. Proper Use of Coroutines
- **Issue**: Coroutine leaks or improper exception handling.
- **Key checks**:
  - Use structured concurrency (`coroutineScope` or `supervisorScope` to manage lifecycle).
  - Avoid `GlobalScope` (prone to resource leaks).
  - Exception handling: wrap `withContext` or `async` in `try/catch`.
- **Bad example**:
  ```kotlin
  GlobalScope.launch { // escapes scope, may leak
      fetchData()
  }
  ```
- **Improvement**:
  ```kotlin
  viewModelScope.launch { // structured concurrency
      try {
          withContext(Dispatchers.IO) { fetchData() }
      } catch (e: Exception) { /* handle exception */ }
  }
  ```

### 5. Class and Object Design
- **Issue**: Not leveraging Kotlin features leads to redundancy.
- **Key checks**:
  - **Data classes**: Use `data class` for pure data objects (auto-generates `equals`/`hashCode`).
  - **Sealed classes/interfaces**: Use `sealed class` for restricted type hierarchies (enables exhaustive `when` branch checking).
  - **Delegation**: Property delegation (e.g., `by lazy`) or class delegation (`by` for the decorator pattern).
- **Bad example**:
  ```kotlin
  class User(val name: String) {
      // manually implementing toString()/equals()...
  }
  ```
- **Improvement**:
  ```kotlin
  data class User(val name: String) // standard methods auto-generated
  ```

### 6. Resource Management and Scope Functions
- **Issue**: Resources not released or scope functions misused.
- **Key checks**:
  - Use `use` to auto-close file/network resources (e.g., `FileInputStream().use { ... }`).
  - Scope functions (`let`, `apply`, etc.) should maintain readability; avoid excessive nesting.
- **Bad example**:
  ```kotlin
  val file = File("path")
  val reader = BufferedReader(FileReader(file))
  // forgot to call reader.close()
  ```
- **Improvement**:
  ```kotlin
  File("path").inputStream().use { stream ->
      // resource auto-closed
  }
  ```

### 7. Performance Pitfalls
- **Issue**: Hidden performance overhead.
- **Key checks**:
  - Inline functions: Use `inline` for higher-order functions to reduce lambda overhead (but avoid inlining large functions).
  - Constants: Use `const val` for compile-time constants (instead of `val`).
  - Avoid creating objects inside loops (e.g., `Regex` instances).

### 8. Interoperability (Java Interaction)
- **Issue**: Compatibility problems when Java code calls Kotlin code.
- **Key checks**:
  - Use `@JvmStatic` and `@JvmOverloads` to optimize APIs exposed to Java callers.
  - Null safety annotations: Use `@Nullable`/`@NonNull` to help Java recognize nullability.

### 9. Other Key Points
- **Immutability**: Prefer `val` over `var`.
- **String handling**: Use string templates (`"Value: $value"`) instead of concatenation.

Applies to `**/*.{kt,kts}`. Source: Open Code Review, `internal/config/rules/rule_docs/kotlin.md`, lines 63 to 134, Apache-2.0, copied word for word.
