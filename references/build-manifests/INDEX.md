# Build manifest rules

Rule pages for package manifests and build definitions. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing package.json changes for latest or wildcard versions, a dependency declared twice, or script tools missing from devDependencies. [npm package manifest](package-json.md).
- Open when reviewing pom.xml changes that add a SNAPSHOT version on a new line. [Maven POM](pom-xml.md).
- Open when reviewing build.gradle changes that bring in snapshot dependency versions. [Gradle build script](build-gradle.md).
- Open when reviewing Cargo.toml changes for wildcard or unpinned git dependencies, edition and rust-version, feature additivity or publish metadata. [Cargo manifest](cargo-manifest.md).
- Open when reviewing composer.json changes for constraint drift, PHP and extension requirements, autoload paths, plugin permissions or repository trust. [Composer manifest](composer-manifest.md).
- Open when reviewing Bazel BUILD, WORKSPACE or .bzl code for spelling errors, non-determinism, recursion and termination, or mutation of frozen values. [Starlark determinism and frozen values](starlark-determinism-and-frozen-values.md).
- Open when reviewing Starlark code for Python habits Starlark lacks, depset flattening with to_list, or fail() error reporting. [Starlark data, depsets and errors](starlark-data-depsets-and-errors.md).
- Open when reviewing Starlark load statements and private symbols, naming conventions, docstrings, buildifier formatting, or what not to report. [Starlark loads, naming and formatting](starlark-loads-naming-and-formatting.md).
