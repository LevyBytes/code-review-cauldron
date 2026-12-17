# Infrastructure and CI rules

Rule pages for infrastructure as code, policy, configuration languages and CI. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing GitHub Actions workflows for pull_request_target misuse, script injection, token permissions, unpinned actions, timeouts or concurrency. [GitHub Actions workflows](github-workflows.md).
- Open when reviewing issue forms, release.yml or other .github configuration for invalid input types, missing ids or catch-all categories. [GitHub repository configuration](github-repository-config.md).
- Open when reviewing Terraform or OpenTofu for hard-coded secrets, open security groups, wildcard IAM, committed state, prevent_destroy or unpinned providers. [Terraform](terraform.md).
- Open when reviewing Bicep templates for secrets without @secure, broad role assignments, open network rules, publicNetworkAccess settings or old API versions. [Bicep](bicep.md).
- Open when reviewing Nix expressions, flakes or NixOS modules for unpinned fetchers, undeclared build inputs, sandbox paths, option types or overlay arguments. [Nix](nix.md).
- Open when reviewing Dhall configuration for remote imports without integrity hashes, stale hashes, env imports without as Text or shallow record merges. [Dhall](dhall.md).
- Open when reviewing Jsonnet or libsonnet for self and $ binding, +: merge semantics, hidden fields, external variables or manifest output. [Jsonnet](jsonnet.md).
- Open when reviewing OPA Rego policies for missing default deny, undefined versus false, unification mistakes, trusted input claims or untested deny paths. [Rego](rego.md).
