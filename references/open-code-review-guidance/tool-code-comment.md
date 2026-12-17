# Open Code Review tool definition: code_comment

````json
    "name": "code_comment",
    "definition": {
      "name": "code_comment",
      "description": "When you discover that a code change could introduce code issue, please use this tool to report the issue. The tool will pinpoint your feedback to the precise code line (or block) in the current file by inserting a code comment.\n\n**Core Mechanism:**\nThis tool uses a dynamic sliding window algorithm to match corresponding consecutive lines in diff text based on your provided 'existing_code' parameter. Therefore, you must ensure the provided 'existing_code' actually exists in the diff text with exactly matching format. It should contain one or several consecutive lines of code most relevant to your comment.",
      "parameters": {
        "type": "object",
        "properties": {
          "comments": {
            "type": "array",
            "description": "A list of comments. Each item should contain 'content' and 'existing_code'.",
            "items": {
              "type": "object",
              "properties": {
                "content": {
                  "type": "string",
                  "description": "Comment content, typically a brief description of code issues and corresponding suggestions."
                },
                "existing_code": {
                  "type": "string",
                  "description": "Code snippet used to locate comment position. Only return newly added code lines, should not include deleted code or unchanged code lines. Maintain consistent style with diff code for IDE recognition and mounting in current file."
                },
                "suggestion_code": {
                  "type": "string",
                  "description": "Corresponding suggested code snippet, maintaining consistent code style."
                },
                "category": {
                  "type": "string",
                  "enum": [
                    "bug",
                    "security",
                    "performance",
                    "maintainability",
                    "test",
                    "style",
                    "documentation",
                    "other"
                  ],
                  "description": "The category the issue belongs to."
                },
                "severity": {
                  "type": "string",
                  "enum": [
                    "critical",
                    "high",
                    "medium",
                    "low"
                  ],
                  "description": "The severity of the issue."
                },
                "path": {
                  "type": "string",
                  "description": "The relative file path this comment applies to."
                }
              },
              "required": [
                "content",
                "existing_code",
                "category",
                "severity",
                "path"
              ]
            }
          }
        },
        "required": [
          "comments"
        ]
      }
    }
  },
  {
````

Source: Open Code Review, `internal/config/toolsconfig/tools.json`, lines 26 to 96, Apache-2.0; copied word for word inside the fence.
