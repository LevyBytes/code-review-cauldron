# PR-Agent reviewer example output: score, issues and answer format

````toml
{%- if require_score %}
  score: 89
{%- endif %}
  relevant_tests: |
    No
  key_issues_to_review:
    - relevant_file: |
        directory/xxx.py
      issue_header: |
        Possible Bug
      issue_content: |
        ...
      start_line: 12
      end_line: 12
      existing_code: |
        return cache.get(key)  # may be None
      improved_code: |
        return cache.get(key, default)  # fall back to the default
{%- if min_finding_confidence %}
      confidence: 8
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

Answer should be a valid YAML, and nothing else. Each YAML output MUST be after a newline, with proper indent, and block scalar indicator ('|')
"""
````

Source: PR-Agent, `pr_agent/settings/pr_reviewer_prompts.toml`, lines 223 to 272, MIT; copied word for word inside the fence.
