# Smart contract rules

Rule pages for Solidity, Vyper and Move contracts and packages. Each page holds one Open Code Review rule document, or part of one, word for word; the rule map picks the pages from the file's path.

- Open when reviewing Solidity contracts for reentrancy, unchecked calls, delegatecall and proxies, access control, arithmetic, storage, Ether and tokens, oracles, MEV, gas, signatures, assembly or tests. [Solidity](solidity.md).
- Open when reviewing Vyper contracts for @nonreentrant use, version-specific syntax, raw_call results, unsafe arithmetic builtins, module exports or forced Ether. [Vyper](vyper.md).
- Open when reviewing Sui or Aptos Move modules for ability grants, global storage aborts, object sharing, visibility widening, abort codes or test-only helpers. [Move](move.md).
- Open when reviewing Move.toml dependency pinning, named addresses, Sui dependency replacements or upgrade policy changes. [Move package manifest](move-package-manifest.md).
