# PR-Agent reviewer review fields

````toml
class Review(BaseModel):
{%- if related_tickets %}
    ticket_compliance_check: List[TicketCompliance] = Field(description="A list of compliance checks for the related tickets")
{%- endif %}
{%- if require_estimate_effort_to_review %}
    estimated_effort_to_review_[1-5]: int = Field(description="Estimate, on a scale of 1-5 (inclusive), the time and effort required to review this PR by an experienced and knowledgeable developer. 1 means short and easy review, 5 means long and hard review. Take into account the size, complexity, quality, and the needed changes of the PR code diff.")
{%- endif %}
{%- if require_risk_assessment %}
    risk_level: Literal["low", "medium", "high"] = Field(description="Overall risk level of this PR. Answer with exactly one of: low, medium, high. Use high only when the PR introduces a clear bug, security concern, or major logic risk. Use medium when the PR is not clearly broken but contains non-trivial areas that require careful human verification. Use low when the PR is small, low-impact, and no important issues are identified.")
{%- endif %}
{%- if require_merge_recommendation %}
    merge_recommendation: Literal["no_concerns_found", "needs_review", "changes_required"] = Field(description="Overall merge recommendation for this PR. Answer with exactly one of: no_concerns_found, needs_review, changes_required. Use changes_required when there are clear issues that should be fixed before merge. Use needs_review when the PR seems acceptable but still deserves focused reviewer attention. Use no_concerns_found when no important blockers or risks are identified.{% if artifact_context is defined and artifact_context %} Consider the CI artifact as well as the diff. If it reports any concern, choose needs_review at best, even when the overall pipeline is green. Concerns include failed jobs (including allowed-to-fail jobs), planned destroys, and new vulnerabilities. Use no_concerns_found only when both the diff and the CI artifact report no concerns.{% endif %}")
{%- endif %}
{%- if require_failure_modes %}
    failure_modes: List[FailureMode] = Field(min_items=0, max_items=3, description="How could this PR break after merge, and what would catch it? Return up to three specific failure scenarios grounded in the visible changes, not generic risks. These scenarios guide review and do not decide whether merging is safe. Return an empty list when no concrete scenario is supported")
{%- endif %}
{%- if require_artifact_findings %}
    artifact_findings: List[ArtifactFinding] = Field(min_items=0, max_items=5, description="Facts from the CI artifact that a reviewer should see before merging: destroyed or replaced resources, failed jobs, failed tests, new vulnerabilities and notable warnings. Up to five, most consequential first. List what the artifact shows even when it is expected; the reviewer decides. Return an empty list when the artifact shows none of these")
{%- endif %}
{%- if require_priority_files %}
    review_priority_files: List[str] = Field(description="A short list of the most important files a human reviewer should inspect first. Return an empty list if the PR is too small or no file deserves special attention.")
{%- endif %}
{%- if require_estimate_contribution_time_cost %}
    contribution_time_cost_estimate: ContributionTimeCostEstimate = Field(description="An estimate of the time required to implement the changes, based on the quantity, quality, and complexity of the contribution, as well as the context from the PR description and commit messages.")
{%- endif %}
{%- if require_score %}
    score: int = Field(description="Rate this PR on a scale of 0-100 (inclusive), where 0 means the worst possible PR code, and 100 means PR code of the highest quality, without any bugs or performance issues, that is ready to be merged immediately and run in production at scale.")
{%- endif %}
{%- if require_tests %}
    relevant_tests: Literal["Yes", "No"] = Field(description="Does this PR have relevant tests added or updated? Answer exactly Yes or No.")
{%- endif %}
    key_issues_to_review: List[KeyIssuesComponentLink] = Field("A concise list (0-{{ num_max_findings }} issues) of bugs, security vulnerabilities, or significant performance concerns introduced in this PR. Each issue must identify a concrete problem with a realistic trigger scenario. An empty list is acceptable if no clear issues are found.")
{%- if require_security_review %}
    security_concerns: str = Field(description="Does this PR code introduce vulnerabilities such as exposure of sensitive information (e.g., API keys, secrets, passwords), or security concerns like SQL injection, XSS, CSRF, and others? Answer 'No' (without explaining why) if there are no possible issues. Answer with the exact English literal 'No', and do not translate it into another language, even if extra instructions ask you to write your response in another language. If there are security concerns or issues, start your answer with a short header, such as: 'Sensitive information exposure: ...', 'SQL injection: ...', etc. Explain your answer. Be specific and give examples if possible")
{%- endif %}
{%- if require_todo_scan %}
    todo_sections: Union[List[TodoSection], str] = Field(description="A list of TODO comments found in the PR code. Return 'No' (as a string) if there are no TODO comments in the PR")
{%- endif %}
{%- if require_can_be_split_review %}
    can_be_split: List[SubPR] = Field(min_items=0, max_items=3, description="Can this PR, which contains {{ num_pr_files }} changed files in total, be divided into smaller sub-PRs with distinct tasks that can be reviewed and merged independently, regardless of the order? Make sure that the sub-PRs are indeed independent, with no code dependencies between them, and that each sub-PR represents a meaningful independent task. Output an empty list if the PR code does not need to be split.")
{%- endif %}

class PRReview(BaseModel):
    review: Review
=====
````

Source: PR-Agent, `pr_agent/settings/pr_reviewer_prompts.toml`, lines 126 to 171, MIT; copied word for word inside the fence.
