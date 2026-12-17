# Open Code Review behavior task and final round prompts

## Task prompt

````markdown
# Comparison

{{comparison_manifest}}

# Background and provenance

{{background_context}}

# Visible change inventory and role scope

{{change_inventory}}

# Available captured context

{{context_index}}

# Task

Explain the demonstrated problem, mechanism, before/after behavior, affected workflows, compatibility consequences, and verification limits for this comparison. Treat stated intent as a claim until supported. Inspect the complete visible change inventory before deciding the scope. Follow important effects beyond changed files.

Use the investigation protocol, but skip inapplicable paths. Preserve the difference between a required fix, the consequences of the chosen implementation, incidental changes, and pre-existing behavior. Resolve questions answerable from the available code instead of handing them back as generic maintainer decisions.

Deliver a concise maintainer brief: conclusion first, each material effect once, decisive conditions and evidence retained. Explain the practical value and compatibility cost together. When at least two concrete scenarios have evidence-supported before/after behavior, default to a compact before/after table after the conclusion; use Scenario | Before | After columns and localize the labels. For a single change or unverified old behavior, use prose instead of inventing rows. Use ### for sections and #### for subsections, not standalone bold text. Group verification evidence and unresolved limits in one note. End with supported recommendations under a localized `### Pre-merge maintainer decisions`: a required fix, an acceptance check with an observable pass condition, or a genuine choice. Omit the section if none applies. Do not mirror the full investigation or fill every possible section.
````

## Final round prompt

````markdown
The analysis budget is exhausted. This is the final round. Only submit_analysis is available. Submit the supported report in its markdown string, using [[obs-000001]] citations to observations already returned and precise limitations. Set declared_completion to partial if required analysis remains unresolved. Do not start new investigation, fabricate missing evidence, or describe unexecuted verification as passed. An accepted report does not erase the program-recorded budget stop.

Keep the report concise: conclusion first, each material effect once, with its decisive conditions, consequences, and citations. Include material compatibility costs with the affected behavior. Omit empty sections and repeated explanations; do not recap tool calls or the investigation. Keep meaningful uncertainty and verification gaps in one short note, distinguishing test source from captured execution results. If existing observations support a required fix, an acceptance check with an observable pass condition, or a genuine choice, finish with those actions under a localized `### Pre-merge maintainer decisions`, not generic approval questions. Omit that section otherwise. Shorten repetition, not independent risks or evidence.

Use ### for sections and #### for subsections, not standalone bold text. When at least two concrete scenarios have evidence-supported before/after behavior, default to a compact before/after table after the conclusion with localized Scenario | Before | After columns. For a single change or unverified old behavior, use prose instead; do not invent rows or repeat the table in prose.
````

Source: Open Code Review, `internal/config/template/prompts/behavior_task.md`, Apache-2.0; Open Code Review, `internal/config/template/prompts/behavior_final_round.md`, Apache-2.0; copied word for word inside the fence.
