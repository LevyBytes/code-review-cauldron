# Open Code Review tool definitions: submit_analysis and the finding filter

## submit_analysis

````json
    "name": "submit_analysis",
    "definition": {
      "name": "submit_analysis",
      "description": "Submit and freeze the Behavior/Impact Markdown report. Use [[obs-000001]] citations to observations actually returned by the tools. Completeness is an optional model self-assessment, not an execution status or correctness guarantee.",
      "parameters": {
        "type": "object",
        "properties": {
          "markdown": {
            "type": "string",
            "minLength": 1,
            "description": "A concise maintainer brief as Markdown (at most 256 KiB UTF-8). Lead with the conclusion; report each material effect once, keeping decisive conditions, consequences, and [[obs-000001]] citations. End with pre-merge maintainer decisions when evidence supports a required fix, an acceptance check or a genuine choice. Omit empty sections and investigation narration. Brevity must not hide independent risks or meaningful uncertainty."
          },
          "declared_completion": {
            "type": "string",
            "enum": [
              "complete",
              "partial",
              "unknown"
            ],
            "description": "Optional self-assessment of investigation completeness. Omission means unknown. Never infer execution status or verified correctness from this field."
          }
        },
        "required": [
          "markdown"
        ],
        "additionalProperties": false
      }
    }
  }
]
````

## Finding filter tools

````go
// filterTools defines the two mutually exclusive tools for the review filter.
// The model MUST call exactly one: either report incorrect comments, or approve all.
var filterTools = []llm.ToolDef{
	{
		Type: "function",
		Function: llm.FunctionDef{
			Name: "report_incorrect_comments",
			Description: "Report review comments that this diff proves to be factually wrong: either the code they target is absent from the diff, " +
				"or one diff line literally contradicts their central claim. For every id listed you must be able to name that line. " +
				"Do not use this for comments you merely find unconvincing, unverifiable, or low-value, nor for comments about memory safety, " +
				"concurrency, linkage consistency, unused parameters, or behavioral changes.",
			// Field order matters and is load-bearing. Go serializes these
			// properties alphabetically, so "analysis" is emitted before
			// "comment_ids" and the model reasons before it commits. With the
			// order reversed it picks ids first and cannot retract them: replaying
			// recorded sessions showed it writing "this is a protected subject, I
			// should not remove it" in the later field while the id stayed in the
			// earlier one. Do not rename these fields into a different relative
			// order.
			Parameters: map[string]any{
				"type": "object",
				"properties": map[string]any{
					"analysis": map[string]any{
						"type": "array",
						"description": "Work through every candidate comment BEFORE deciding. One entry per candidate: its id, " +
							"whether its subject hits the protected-subject veto (Step 1) or the value veto (Step 2), " +
							"the exact diff line that refutes it if any, and your final call. " +
							"Only ids you conclude here as removable may appear in comment_ids.",
						"items": map[string]any{"type": "string"},
					},
					"comment_ids": map[string]any{
						"type":        "array",
						"description": "IDs concluded removable in analysis, e.g. [\"c-0\", \"c-2\"]. Must not be empty.",
						"items":       map[string]any{"type": "string"},
					},
				},
				"required": []any{"analysis", "comment_ids"},
			},
		},
	},
	{
		Type: "function",
		Function: llm.FunctionDef{
			Name: "approve_all_comments",
			Description: "Keep every review comment. Call this whenever no comment clears the removal bar — including when comments look doubtful, " +
				"cannot be verified from the diff alone, or seem minor. This is the expected outcome for most files.",
			Parameters: map[string]any{
				"type":       "object",
				"properties": map[string]any{},
			},
		},
	},
}
````

Source: Open Code Review, `internal/config/toolsconfig/tools.json`, lines 240 to 269, Apache-2.0; Open Code Review, `internal/agent/agent.go`, lines 1640 to 1692, Apache-2.0; copied word for word inside the fence.
