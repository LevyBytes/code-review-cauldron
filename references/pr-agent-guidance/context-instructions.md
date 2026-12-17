# PR-Agent context instructions

## Review context artifact instructions

````text
This artifact is repository context built at the PR head by a static code-graph step; "Changed symbols" shows only signatures and the body lines the diff omits. Before writing the review, work through it in this order and decide on each entry, because the most valuable findings are usually outside the diff:
1. If there is a "Review leads" list, check every lead against the code shown for it, and keep the ones that hold.
2. "Similar code elsewhere" and "Same pattern elsewhere": does the PR add logic that already exists (name the existing file and function, and say to reuse it), or fix one site of a pattern that other listed sites share?
3. "Sibling implementations" and "Sibling config/prompt/doc files": does a sibling need the same change, or does the docs/config text now disagree with the code?
4. "Still uses the pattern this PR replaced": is any listed site now inconsistent or left unfixed?
5. "1-hop inbound callers", "1-hop callees", "Module-level constants" and "Imported by": does any caller break on the new arguments, return values, types or exceptions?
6. "Tests that exercise the changed symbols": is changed behaviour untested, or would the new tests still pass with the source change reverted?
Report each confirmed cross-file finding as a key issue that names the other file and function. Raise only what the artifact or the diff supports, and say nothing about entries that check out.
````

## Default CI artifact instructions

````python
DEFAULT_ARTIFACT_INSTRUCTIONS = (
    "Consider this CI artifact as additional context when analyzing the PR. "
    "It was produced by a prior CI step."
)
````

## Instruction files introduction

````python
INSTRUCTION_FILES_INTRO = (
    "You are being given instruction files. Follow them as project-specific guidance when reviewing code."
)
````

Source: PR-Agent, `scripts/review_context/instructions.txt`, MIT; PR-Agent, `pr_agent/algo/artifacts.py`, lines 14 to 17, MIT; PR-Agent, `pr_agent/algo/repo_context.py`, lines 16 to 18, MIT; copied word for word inside the fence.
