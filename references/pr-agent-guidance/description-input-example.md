# PR-Agent description input: example output and response

````toml
{%- if duplicate_prompt_examples %}


Example output:
```yaml
type:
- Bug fix
- Enhancement
- ...
{%- if enable_pr_description %}
description: |
  - ...
  - ...
{%- endif %}
title: |
  ...
{%- if enable_pr_diagram %}
changes_diagram: |
  ```mermaid
  flowchart LR
    ...
  ```
{%- endif %}
{%- if enable_semantic_files_types %}
pr_files:
- filename: |
    ...
{%- if include_file_summary_changes %}
  changes_summary: |
    ...
{%- endif %}
  changes_title: |
    ...
  label: |
    label_key_1
...
{%- endif %}
```
(replace '...' with the actual values)
{%- endif %}


Response (should be a valid YAML, and nothing else):
```yaml
"""
````

Source: PR-Agent, `pr_agent/settings/pr_description_prompts.toml`, lines 188 to 232, MIT; copied word for word inside the fence.
