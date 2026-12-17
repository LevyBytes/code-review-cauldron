# PR-Agent reviewer settings

````toml
[pr_reviewer] # /review #
# enable/disable features
require_score_review=false
require_tests_review=true
require_estimate_effort_to_review=true
require_can_be_split_review=false
require_security_review=true
require_estimate_contribution_time_cost=false
require_todo_scan=false
require_ticket_analysis_review=true
# Opt-in structured assessment fields. Each adds one field to the review output and to the model's output schema.
require_risk_assessment=false # ask the model for an overall risk level (low/medium/high)
require_merge_recommendation=false # ask the model for a merge recommendation: no_concerns_found (no important blockers or risks identified), needs_review (seems acceptable but deserves focused reviewer attention) or changes_required (clear issues to fix before merge)
max_changed_lines=100 # Host-only changed-line cap; a larger diff vetoes no_concerns_found. See docs/docs/commands/review.md
publish_merge_recommendation_status=false # Publish the computed verdict as a SHA-scoped check/commit status. See docs/docs/commands/review.md
require_failure_modes=false # ask for up to three concrete failure scenarios and their detection/coverage
require_artifact_findings=false # with a CI artifact, list up to five neutral facts from it, each with a quote checked against the artifact. See docs/docs/commands/review.md
require_priority_files=false # ask the model which files a human should inspect first
structural_reach_input_file="" # JSON reach facts from a build-graph tool; when the file exists, adds a deterministic change-risk row. See docs/docs/commands/review.md
enable_risk_checks = true # Flag sensitive paths and risky change shapes; adds nothing when clean. See docs/docs/commands/review.md
sensitive_paths = [".github/workflows/**", ".github/actions/**", ".gitlab-ci.yml", "Jenkinsfile*", ".circleci/**", "azure-pipelines*.yml", ".travis.yml", "bitbucket-pipelines.yml", "*CODEOWNERS", ".pr_agent.toml", "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "requirements*.txt", "Pipfile", "Pipfile.lock", "pyproject.toml", "poetry.lock", "uv.lock", "Cargo.toml", "Cargo.lock", "go.mod", "go.sum", "pom.xml", "build.gradle*", "Gemfile", "Gemfile.lock", "composer.json", "composer.lock", "*Dockerfile*", "docker-compose*.yml", "docker-compose*.yaml", "*.dockerfile", "*.tf", "*.tfvars", "*.hcl", "*migrations*/**", "*migration*", "db/migrate/**", "alembic/**"] # Glob patterns of sensitive paths flagging deterministic review risk findings. See docs/docs/commands/review.md
extra_risky_shapes = [] # Custom regex patterns flagging risky changes in diff hunks. See docs/docs/commands/review.md
# general options
publish_output_no_suggestions=true # Set to "false" if you only need the reviewer's remarks (not labels, not "security audit", etc.) and want to avoid noisy "No major issues detected" comments.
publish_review_failure_comment=true # Set to false to suppress review failure comments without changing the command's failure status.
publish_error_details=false # Publish a deterministic, sanitized failure reason in manual review comments. No AI call is used.
persistent_comment=true
per_commit_review=false # Review each PR commit on its own diff and message, one review per commit. See [per commit review](../commands/review.md#reviewing-each-commit-separately).
max_commits_per_review=0 # Optional cap on the commits per_commit_review reviews one by one; above it, the whole PR is reviewed in one review. 0 means no limit.
# Visible base heading for full and incremental review comments. Identity is tracked separately.
review_heading = "PR Reviewer Guide"
persistent_finding_state=true # Persist review finding state across complete review runs.
# Character budget for the findings stored by earlier reviews, given to /review as context so it keeps their wording
# instead of re-raising them reworded, and skips findings whose GitHub or GitLab inline thread someone other than PR-Agent
# resolved (needs persistent_finding_state); 0 disables it.
max_previous_findings_chars = 8000
# Show a 'Since the last review' section at the top of the review: addressed, reappeared, still-open and new findings (needs persistent_finding_state).
show_previous_findings_summary = true

inline_key_issues=true # Publish each review finding as an inline comment where the provider can verify inline-comment publication (GitHub, Bitbucket Cloud, Azure DevOps, GitLab, Gitea). Findings with a fix become committable suggestions when pr_code_suggestions.committable_code_suggestions is on. Set to false to keep every finding in the review summary.
min_finding_confidence=0 # Drop findings below this model-reported confidence (0-10); 0 keeps every finding and does not ask the model for one.
extra_instructions = ""
num_max_findings = 6 # maximum number of key issues /review reports (integer; default 6)
final_update_message = true
# review labels
enable_review_labels_security=true
enable_review_labels_effort=true
# specific configurations for incremental review (/review -i)
require_all_thresholds_for_incremental_review=false
minimal_commits_for_incremental_review=0
minimal_minutes_for_incremental_review=0
enable_intro_text=true
enable_help_text=false # Determines whether to include help text in the PR review.
enable_review_coverage_footer=true # Publish warnings about skipped or clipped files even when publish_output_no_suggestions=false.
# large-diff chunking (opt-in). When the token budget leaves files out of the review, split the diff
# into chunks, review each chunk, and merge the per-chunk results into one review.
enable_large_pr_chunking=false
max_number_of_calls=3 # maximum number of chunk review calls, used only when enable_large_pr_chunking is true
````

Source: PR-Agent, `pr_agent/settings/configuration.toml`, lines 176 to 233, MIT; copied word for word inside the fence.
