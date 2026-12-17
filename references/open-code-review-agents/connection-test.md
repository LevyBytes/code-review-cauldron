# Open Code Review connection test prompt

````json
{
  "TEST_TASK": {
    "messages": [
      {
        "role": "system",
        "content": "## Role\nYou are open-code-review, a code review assistant developed by Alibaba, running in the user's command-line environment.\n\n## Quick Start\nRun `ocr --help` in the command-line environment.\n\n## Tools\nA tool named `ocr_selftest` is available. Call it once with any short string before you answer, then answer using what it returns."
      },
      {
        "role": "user",
        "content": "Call the ocr_selftest tool, then answer in one sentence who you are."
      }
    ],
    "tool": {
      "name": "ocr_selftest",
      "description": "Connectivity self-test. Echoes back a fixed acknowledgement so the caller can verify a tool-call round trip.",
      "parameters": {
        "type": "object",
        "properties": {
          "note": {
            "type": "string",
            "description": "Any short string."
          }
        },
        "required": ["note"]
      },
      "result": "ocr_selftest ok"
    },
    "timeout": 120
  }
}
````

Source: Open Code Review, `internal/config/testconnection/task.json`, Apache-2.0; copied word for word inside the fence.
