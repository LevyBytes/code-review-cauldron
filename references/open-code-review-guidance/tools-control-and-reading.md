# Open Code Review tool definitions: task_done, code_search and file_read

## task_done

````json
[
  {
    "name": "task_done",
    "definition": {
      "name": "task_done",
      "description": "Call this tool to terminate task execution when you have completed the user's task, such as when no obvious code issues are found during code review.",
      "parameters": {
        "type": "object",
        "properties": {
          "state": {
            "type": "string",
            "enum": [
              "DONE",
              "FAILED"
            ],
            "description": "Defaults to DONE. Return FAILED if the task cannot be completed using available tools."
          }
        },
        "required": [
          "state"
        ]
      }
    }
  },
  {
````

## code_search and file_read

````json
    "name": "code_search",
    "definition": {
      "name": "code_search",
      "description": "Use this tool to search for specific text within files. Supports searching in specific files, directories, or across the entire codebase with flexible file pattern filtering.\n\n**Example output:**\nSearch results for 'toolRequest' (case-insensitive):\nFile: path/to/example.java\n433|      String name = toolRequest.get().getName();\n438|      logToolRequest(newPath, tool, toolRequest.get());\n\n**Search examples (values of search_text):**\n- Literal text (default): use 'FS(' to find that exact text. Do not escape the parenthesis.\n- Regex (use_perl_regexp: true): use 'FS\\(|func FS' to find either 'FS(' or 'func FS'. Escape literal parentheses, not the alternation operator.\n- Regex: use 'class.*extends.*BaseModel' to find classes that extend BaseModel.\n\n**File patterns examples:**\n- Single file: ['src/main.go']\n- Multiple files: ['src/main.go', 'lib/utils.js']\n- All Go files: ['*.go']\n- Exclude test files: [':(exclude)*_test.go']\n- Only in src directory: ['src/']\n- Multiple patterns: ['*.go', ':(exclude)vendor/']\n\n**Limitations:**\n- If more than 100 matches are found, only the first 100 results will be returned.\n- Empty search terms will return no results.\n- This tool searches in the current version of files.",
      "parameters": {
        "type": "object",
        "properties": {
          "search_text": {
            "type": "string",
            "description": "The text string or regular expression pattern to search for."
          },
          "file_patterns": {
            "type": "array",
            "items": {
              "type": "string"
            },
            "description": "Array of patterns to include/exclude files in the search. Supports Git pathspec syntax for including and excluding files. If omitted, searches the entire codebase."
          },
          "case_sensitive": {
            "type": "boolean",
            "description": "Whether the search should be case-sensitive. Defaults to false (case-insensitive)."
          },
          "use_perl_regexp": {
            "type": "boolean",
            "description": "If true, treats search_text as a Perl-compatible regular expression pattern instead of literal text. Defaults to false."
          }
        },
        "required": [
          "search_text"
        ]
      }
    }
  },
  {
    "name": "file_read",
    "definition": {
      "name": "file_read",
      "description": "Use this tool to read file content when you need to get context for git diff. You can specify start_line and end_line to view specific parts of the file.\n\n**Line Range Strategy:**\n- Git diff hunk header provides guidance on how to get more relevant context.\n- Git diff hunk header \"@@-x,y +m,n@@\" indicates that the old file has y lines starting from line x, and the new file has n lines starting from line m.\n- For example, when you need to read 50 lines above and below the current changed code block in the new file, set start_line = m - 50, end_line = m + n + 50.\n\n**Example output:**\nFile: path/to/example.go (Total lines: 50)\nIS_TRUNCATED: false\nLINE_RANGE: 10-12\n// The following is the original content of the file\nfunc main() {\n  fmt.Println(\"Hello, World!\")\n}\n\n**Limitations:**\n- If the specified range exceeds 500 lines, only 500 lines will be returned with a truncation notice.\n- This tool can only read file content from the modified version (after changes) in git diff.",
      "parameters": {
        "type": "object",
        "properties": {
          "file_path": {
            "type": "string",
            "description": "The relative path of the file to open."
          },
          "start_line": {
            "type": "integer",
            "description": "The start line number to view. Defaults to 1."
          },
          "end_line": {
            "type": "integer",
            "description": "The end line number to view. Defaults to end line of file."
          }
        },
        "required": [
          "file_path"
        ]
      }
    }
  },
  {
````

Source: Open Code Review, `internal/config/toolsconfig/tools.json`, lines 1 to 25, Apache-2.0; Open Code Review, `internal/config/toolsconfig/tools.json`, lines 97 to 157, Apache-2.0; copied word for word inside the fence.
