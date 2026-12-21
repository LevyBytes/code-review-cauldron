# Ruby traps

Code that looks right at a glance and is not. Each entry names the trap; the fix usually follows once it is seen.

- **`||=` with `false`.** `x ||= default` recomputes whenever `x` is `false`, not only when it is `nil`.
- **Line anchors in regular expressions.** `^` and `$` match at line breaks, so `"foo\nbar"` matches `/^bar$/`; use `\A` and `\z` to anchor the whole string.
- **Domain allow lists without anchors.** `/@(#{domains})/` also matches `evil-example.com` and `example.com.attacker.tld`; escape each domain and anchor the end with `\z`.
- **Case-sensitive lookups of emails, usernames or domains.** `User@Example.com` slips past a block-list entry for `user@example.com`; normalize case on both stored and queried values.
- **`send` bypasses visibility.** `send` calls private and protected methods; use `public_send` unless bypassing is the point.
- **Inline `rescue nil`.** `value = risky rescue nil` hides every `StandardError`, typos and nil errors included.
- **Predicate methods with side effects.** A `foo?` method that writes, mutates or records something is called freely as a pure check, multiplying its effect.
- **`map` for side effects.** `map` builds a new array; when the result is discarded, use `each`.
- **Callbacks that do I/O.** New `before_save` or `after_commit` callbacks that write records or call services make plain `save` and `update` calls do hidden work.

Applies to Ruby files, beside [the Ruby rules](../application-languages/ruby.md). Adapted from the framework footgun list of Mira (miracodeai/mira, Apache-2.0); principles restated in this skill's words.
