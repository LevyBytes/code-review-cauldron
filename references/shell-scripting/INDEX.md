# Shell scripting rules

Rule pages for PowerShell and Nushell scripts and modules. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing PowerShell scripts or modules for Invoke-Expression injection, parameter validation, errors and native exit codes, pipeline output, credentials, remoting, module manifests or Pester tests. [PowerShell](powershell.md).
- Open when reviewing Nushell scripts for code injection, path safety, credential handling, destructive operations, temp files or environment safety. [Nushell security](nushell-security.md).
- Open when reviewing Nushell type signatures, error handling, null safety, logic errors or external command calls. [Nushell correctness](nushell-correctness.md).
- Open when reviewing Nushell naming, string format choices, pipeline and functional style, formatting, documentation comments or modules. [Nushell style and idiom](nushell-style-and-idiom.md).
- Open when reviewing Nushell parallelism, streaming and memory, caching, input validation, file operations, process management, or the checklist's review workflow. [Nushell performance and robustness](nushell-performance-and-robustness.md).
