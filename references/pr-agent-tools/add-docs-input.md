# PR-Agent documentation input

````toml
user="""PR Info:

Title: '{{ title }}'

Branch: '{{ branch }}'

{%- if description %}

Description:
======
{{ description|trim }}
======
{%- endif %}

{%- if language %}

Main PR language: '{{language}}'
{%- endif %}


The PR Diff:
======
{{ diff }}
======


Response (should be a valid YAML, and nothing else):
```yaml
"""
````

Source: PR-Agent, `pr_agent/settings/pr_add_docs.toml`, lines 74 to 102, MIT; copied word for word inside the fence.
