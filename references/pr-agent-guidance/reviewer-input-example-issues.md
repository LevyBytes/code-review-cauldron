# PR-Agent reviewer input: example score, issues and response

````toml
{%- if require_score %}
  score: 89
{%- endif %}
  relevant_tests: |
    No
  key_issues_to_review:
    - relevant_file: |
        ...
      issue_header: |
        ...
      issue_content: |
        ...
      start_line: ...
      end_line: ...
      existing_code: |
        ...
      improved_code: |
        ...
{%- if min_finding_confidence %}
      confidence: ...
{%- endif %}
    - ...
  security_concerns: |
    No
{%- if require_todo_scan %}
  todo_sections: |
    No
{%- endif %}
{%- if require_can_be_split_review %}
  can_be_split:
  - relevant_files:
    - ...
    - ...
    title: ...
  - ...
{%- endif %}
{%- if require_estimate_contribution_time_cost %}
  contribution_time_cost_estimate:
    best_case: |
      ...
    average_case: |
      ...
    worst_case: |
      ...
{%- endif %}
```
(replace '...' with the actual values)
{%- endif %}


Response (should be a valid YAML, and nothing else):
```yaml
"""
````

Source: PR-Agent, `pr_agent/settings/pr_reviewer_prompts.toml`, lines 434 to 486, MIT; copied word for word inside the fence.
