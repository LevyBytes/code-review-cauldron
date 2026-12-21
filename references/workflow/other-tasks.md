# Other tasks from the upstream prompts

Both projects ship prompts for more than the review itself. When the owner asks for one of these tasks, follow the pages named here. [PR-Agent's tool settings](../pr-agent-guidance/tool-settings.md) give each PR-Agent task's default switches.

| Task | Prompt pages |
| --- | --- |
| Settle a pull request's earlier findings: fixed, open, inherited or wrong | [following up](following-up.md) |
| Answer a question about a change | [instructions](../pr-agent-tools/questions-instructions.md), [input](../pr-agent-tools/questions-input.md) |
| Answer a question about selected lines | [instructions](../pr-agent-tools/line-questions-instructions.md), [input](../pr-agent-tools/line-questions-input.md) |
| Update a changelog for a change | [changelog prompt](../pr-agent-tools/changelog.md) |
| Write documentation for changed code | [instructions](../pr-agent-tools/add-docs-instructions.md), [input](../pr-agent-tools/add-docs-input.md) |
| Suggest labels for a change | [labels prompt](../pr-agent-tools/custom-labels.md), [label definitions](../pr-agent-tools/custom-label-definitions.md) |
| Answer a question from a tool's documentation | [help prompt](../pr-agent-tools/help.md), [documentation question prompt](../pr-agent-tools/help-docs.md), [heading ranking](../pr-agent-tools/help-docs-headings-instructions.md) and [its input](../pr-agent-tools/help-docs-headings-input.md) |
| Shorten long review notes before going on | [context compression prompts](../open-code-review-guidance/context-compression.md) |
| Use a repository context artifact or instruction files | [context instructions](../pr-agent-guidance/context-instructions.md) |

| In the task prompts | In this skill |
| --- | --- |
| PR Info, `{{ title }}`, `{{ branch }}`, `{{ description }}`, `{{ commit_messages_str }}` | the change's title, branch, description and commit messages, when there are any |
| the PR Git Diff, `{{ diff }}`, `{{ full_hunk }}`, `{{ selected_lines }}` | the plan's diffs, or the hunk and lines the owner points to |
| `{{ questions }}`, `{{ question }}` | the owner's question |
| `{{ changelog_file_str }}`, `{{ changelog_path }}` | the repository's changelog file, read from disk |
| `{{ snippets }}`, `{{ docs_url }}` | the documentation sections the owner names, read from disk or supplied |
| `{{ custom_labels_class }}` | the label definitions page, or labels the owner supplies |
| `{{context}}` in the compression prompts | your own review notes so far |
| `{{ language }}`, `{{ extra_instructions }}` | the owner's language and any extra instructions |
| the YAML answer | Markdown, or the YAML itself when the owner wants it |

A task that writes files, such as a changelog entry or documentation, changes the owner's files only when the owner asks for that; otherwise give the text in the report.

## Project rule files

Open Code Review lets a project add or replace rules per path in `.opencodereview/rule.json`; [its rule layers pages](../open-code-review-rule-layers/INDEX.md) explain the format, the priority between layers and the recipes. When the reviewed repository holds that file, read it and apply each entry to the files it matches as those pages describe. The planner does not read it, and a rule file in a user's home folder is read only when the owner points to it.

## Open Code Review's own agent prompts

[The agent prompt folder](../open-code-review-agents/INDEX.md) holds Open Code Review's agent skills, slash commands, QCA host prompt and connection test. They drive its `ocr` command, which this skill replaces with the planner and these workflow pages: never install or run `ocr`, and read those pages only for the review method they describe.
