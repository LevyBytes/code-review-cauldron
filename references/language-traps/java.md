# Java traps

Code that looks right at a glance and is not. Each entry names the trap; the fix usually follows once it is seen.

- **`==` on boxed numbers.** Two `Integer` values outside the cached range -128 to 127 are different objects; compare with `equals`.
- **Unboxing a missing value.** `int x = map.get(key)` throws `NullPointerException` when the key is absent, as does any `Integer` or `Boolean` unboxed in a condition or arithmetic.
- **`Optional.get()` unchecked.** It throws when the value is empty; the same goes for dereferencing a `Map.get` result without a null check.
- **`equals` without `hashCode`.** Hash-based collections then lose or duplicate entries without any error.
- **Changing a collection while iterating it.** Anything but `Iterator.remove` throws `ConcurrentModificationException`.
- **`String.split` drops trailing empties.** Empty strings at the end are removed; pass `-1` as the limit to keep them.
- **`SimpleDateFormat` across threads.** It is not thread-safe; use `DateTimeFormatter`.
- **A lookup that falls back to a default.** Resolving a named provider (cryptography, key store, data source) that quietly uses the platform default when the name is not found returns the wrong provider instead of failing.
- **A sentinel used in arithmetic.** A length or index of `-1` meaning "unknown", later used in a subtraction or loop bound without a guard, gives a negative or endless range.
- **Discarded encoder output.** An encoder or stream is written to, then the method returns a new one, so the earlier work is lost and one of the two encodings is usually wrong.
- **A new abstract method on a public interface.** Every outside implementation stops compiling; look for a default method or a new sub-interface instead.

Applies to Java files, beside [the Java rules](../application-languages/java.md). Adapted from the framework footgun list of Mira (miracodeai/mira, Apache-2.0); principles restated in this skill's words.
