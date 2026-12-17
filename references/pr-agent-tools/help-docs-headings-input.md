# PR-Agent documentation heading ranking input

````toml
user="""\
Documentation url: '{{ docs_url|trim }}'
-----


User's Question:
=====
{{ question|trim }}
=====


Filenames with optional headings from documentation website content:
=====
{{ snippets|trim }}
=====


Reminder: The output must be a YAML object equivalent to type $DocHeadingsHelper, similar to the following example output:
=====


Example output:
```yaml
user_question: |
  ...
relevant_files_ranking:
- idx: 101
  file_name: "src/file1.py"
- ...
=====

Important Notes:
1. Output most relevant file names first, by descending order of relevancy.
2. Only include files with non-negative indices


Response (should be a valid YAML, and nothing else).
```yaml
"""
````

Source: PR-Agent, `pr_agent/settings/pr_help_docs_headings_prompts.toml`, lines 63 to 101, MIT; copied word for word inside the fence.
