# PR-Agent reviewer example output: assessment

````toml
Example output:
```yaml
review:
{%- if related_tickets %}
  ticket_compliance_check:
    - ticket_url: |
        ...
      ticket_requirements: |
        ...
      fully_compliant_requirements: |
        ...
      not_compliant_requirements: |
        ...
      requires_further_human_verification: |
        ...
{%- endif %}
{%- if require_estimate_effort_to_review %}
  estimated_effort_to_review_[1-5]: 3
{%- endif %}
{%- if require_risk_assessment %}
  risk_level: low
{%- endif %}
{%- if require_merge_recommendation %}
  merge_recommendation: no_concerns_found
{%- endif %}
{%- if require_failure_modes %}
  failure_modes:
    - what: |
        A failed write could leave partial output.
      where: |
        src/example.py:save
      trigger: |
        The output write fails midway.
      detected_by: |
        A test that injects a write failure and checks cleanup.
      covered_in_this_pr: false
{%- endif %}
{%- if require_artifact_findings %}
  artifact_findings:
    - kind: test_failure
      fact: |
        test_save fails in the test job.
      evidence: |
        FAILED tests/test_example.py::test_save
{%- endif %}
{%- if require_priority_files %}
  review_priority_files:
    - |
      src/example.py
{%- endif %}
````

Source: PR-Agent, `pr_agent/settings/pr_reviewer_prompts.toml`, lines 172 to 222, MIT; copied word for word inside the fence.
