# PR-Agent reviewer sub-PR, issue, TODO, ticket, cost, failure and artifact fields

````toml
The output must be a YAML object equivalent to type $PRReview, according to the following Pydantic definitions:
=====
{%- if require_can_be_split_review %}
class SubPR(BaseModel):
    relevant_files: List[str] = Field(description="The relevant files of the sub-PR")
    title: str = Field(description="Short and concise title for an independent and meaningful sub-PR, composed only from the relevant files")
{%- endif %}

class KeyIssuesComponentLink(BaseModel):
    relevant_file: str = Field(description="The full file path of the relevant file")
    issue_header: str = Field(description="One or two word title for the issue. For example: 'Possible Bug', etc.")
    issue_content: str = Field(description="A short and concise description of the issue, why it matters, and the specific scenario or input that triggers it. Do not mention line numbers in this field.")
    start_line: int = Field(description="The start line that corresponds to this issue in the relevant file")
    end_line: int = Field(description="The end line that corresponds to this issue in the relevant file")
    existing_code: Optional[str] = Field(default=None, description="Include whenever a concrete code change of at most 10 lines fixes this issue; omit both fix fields only when the fix is longer or not a code change. The exact lines from start_line to end_line that the change replaces, copied verbatim from the new code in the diff, without the line number prefix and without the leading '+' or '-'.")
    improved_code: Optional[str] = Field(default=None, description="Optional. Include only together with existing_code. The complete replacement for those lines, with the same indentation, that fixes the issue.")
{%- if min_finding_confidence %}
    confidence: int = Field(description="An integer from 0 to 10: how certain you are that this is a real issue introduced by this PR that will matter in practice. 9-10: verified from the visible code, and the trigger scenario is concrete. 7-8: very likely, and depends only on reasonable assumptions about code outside the diff. 5-6: plausible but unverified from the diff.")
{%- endif %}

{%- if require_todo_scan %}
class TodoSection(BaseModel):
    relevant_file: str = Field(description="The full path of the file containing the TODO comment")
    line_number: int = Field(description="The line number where the TODO comment starts")
    content: str = Field(description="The content of the TODO comment. Only include actual TODO comments within code comments (e.g., comments starting with '#', '//', '/*', '<!--', ...).  Remove leading 'TODO' prefixes. If more than 10 words, summarize the TODO comment to a single short sentence up to 10 words.")
{%- endif %}

{%- if related_tickets %}

class TicketCompliance(BaseModel):
    ticket_url: str = Field(description="Ticket URL or ID")
    ticket_requirements: str = Field(description="Repeat, in your own words (in bullet points), all the requirements, sub-tasks, DoD, and acceptance criteria raised by the ticket")
    fully_compliant_requirements: str = Field(description="Bullet-point list of items from the  'ticket_requirements' section above that are fulfilled by the PR code. Don't explain how the requirements are met, just list them shortly. Can be empty")
    not_compliant_requirements: str = Field(description="Bullet-point list of items from the 'ticket_requirements' section above that are not fulfilled by the PR code. Don't explain how the requirements are not met, just list them shortly. Can be empty")
    requires_further_human_verification: str = Field(description="Bullet-point list of items from the 'ticket_requirements' section above that cannot be assessed through code review alone, are unclear, or need further human review (e.g., browser testing, UI checks). Leave empty if all 'ticket_requirements' were marked as fully compliant or not compliant")
{%- endif %}

{%- if require_estimate_contribution_time_cost %}

class ContributionTimeCostEstimate(BaseModel):
    best_case: str = Field(description="An expert in the relevant technology stack, with no unforeseen issues or bugs during the work.", examples=["45m", "5h", "30h"])
    average_case: str = Field(description="A senior developer with only brief familiarity with this specific technology stack, and no major unforeseen issues.", examples=["45m", "5h", "30h"])
    worst_case: str = Field(description="A senior developer with no prior experience in this specific technology stack, requiring significant time for research, debugging, or resolving unexpected errors.", examples=["45m", "5h", "30h"])
{%- endif %}

{%- if require_failure_modes %}

class FailureMode(BaseModel):
    what: str = Field(description="A concrete way the changed code could fail after merge, grounded in the visible code rather than a speculative defect")
    where: str = Field(description="The affected file:function in the visible changes")
    trigger: str = Field(description="The realistic input or state that triggers this failure")
    detected_by: str = Field(description="The specific test, alert or observable signal that could detect this failure; say 'nothing' if none is apparent. Do not claim a test was executed")
    covered_in_this_pr: bool = Field(description="True only if a test or check visible in this PR covers the trigger, otherwise false")
{%- endif %}

{%- if require_artifact_findings %}

class ArtifactFinding(BaseModel):
    kind: Literal["destroy", "failure", "test_failure", "vulnerability", "warning"] = Field(description="destroy: a resource is destroyed or replaced (Terraform, CDK, Pulumi, Kubernetes, database migrations). failure: a job or step failed, including allowed-to-fail ones. test_failure: a named test failed. vulnerability: a new vulnerability or failed security scan. warning: a deprecation, skipped check or other warning a reviewer would want to know about")
    fact: str = Field(description="What the artifact shows, stated neutrally in at most 20 words, naming the job, resource or test. Report it; do not judge whether it is acceptable")
    evidence: str = Field(description="A short verbatim quote from the CI artifact, at most 120 characters, copied exactly so it can be found in the artifact")
{%- endif %}
````

Source: PR-Agent, `pr_agent/settings/pr_reviewer_prompts.toml`, lines 63 to 125, MIT; copied word for word inside the fence.
