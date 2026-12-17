# Maven POM rules

In newly added code, the version must not contain the snapshot qualifier; any other version is allowed. Note: when no version is declared in the code, it is because the version is managed in the parent POM. Ignore this rule when the version number is not on a newly added line of code.

Applies to `**/pom.xml`. Source: Open Code Review, `internal/config/rules/rule_docs/pom_xml.md`, Apache-2.0, copied word for word.
