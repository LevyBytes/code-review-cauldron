# Open Code Review rule layers

Open Code Review's documentation of its rule layers, word for word: how project, user and system rules combine, how files are filtered, and recipes for project rule files.

- Open when working out which rule layer wins for a file: per-run rule, project file, user file or system default. [Overview and priority chain](priority-chain.md).
- Open when writing or reading a rule.json with include, exclude and rules entries. [Rule file format](rule-file-format.md).
- Open when a project rule should add to the built-in language rule with merge_system_rule, or a glob pattern needs checking. [Merging and globs](merging-and-globs.md).
- Open when tracing why a file was excluded, filtered or treated as a secret path. [File filtering and secret paths](file-filtering.md).
- Open when checking the built-in test, fixture, snapshot and generated-code patterns. [Default test and generated-code exclusions](default-test-exclusions.md).
- Open when checking the built-in dependency and build-output directories and how include brings a file back, or the order in which rule layers are tried for a file. [Default directory exclusions and resolution order](default-directory-exclusions.md).
- Open when finding which built-in rule document a path matches, or when a .m file's rule depends on its first line. [System rule patterns and .m sniffing](rule-resolution.md).
- Open when reading how Open Code Review reports the rule that wins for a path; this skill never runs that command. [Checking which rule wins](rule-check.md).
- Open when setting up a coding standard, skipping generated code, a per-change override, personal preferences or added security rules. [Rule recipes](recipes.md).
