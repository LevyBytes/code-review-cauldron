# PR-Agent summary-only description example and response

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
```
(replace '...' with the actual values)
{%- endif %}


Response (should be a valid YAML, and nothing else):
```yaml
"""
````

Source: PR-Agent, `pr_agent/settings/pr_description_only_description_prompts.toml`, lines 157 to 187, MIT; copied word for word inside the fence.
