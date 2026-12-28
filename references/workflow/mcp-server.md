# MCP server

`scripts/mcp_server.py` offers the review scripts as tools of a [Model Context Protocol](https://modelcontextprotocol.io/specification/2026-07-28) server, so an agent calls them as tools instead of composing command lines. It speaks revision 2026-07-28 over stdio and needs only the Python standard library.

## Register it

Add it as a stdio server in the harness's MCP settings, with the RESEARCH store and the skills folder in its environment. For Claude Code, in a project's `.mcp.json`:

```json
{"mcpServers": {"code-review-cauldron": {
  "command": "python", "args": ["-X", "utf8", "-I", "-B", "<skill>/scripts/mcp_server.py"],
  "env": {"RESEARCH": "<research store>", "DEVSKILLS": "<skills folder>"}}}}
```

For Codex, in `config.toml`:

```toml
[mcp_servers.code-review-cauldron]
command = "python"
args = ["-X", "utf8", "-I", "-B", "<skill>/scripts/mcp_server.py"]
env = { RESEARCH = "<research store>", DEVSKILLS = "<skills folder>" }
```

`DEVSKILLS` is the folder that holds the context management skill, whose study script `fetch_docs` runs.

## Tools

Call them in this order for a review:

1. `plan_review` runs the planner and writes the plan to `out`, outside the reviewed folder. Its result lists each file's pages, changed lines, the `blocks` the report explains and attacks one by one, and the external calls (`apis`) its changed lines make. A change's test files are in the plan unless `skip_tests` is set.
2. `scan_protocols` runs the protocol scan on the plan, as [protocol knowledge](protocol-knowledge.md) describes.
3. `resolve_apis` lists, for each external call, the saved documentation sections about it, and the calls no saved page documents yet.
4. `fetch_docs` saves one official page into the store and returns that page's path. Call it for each source `scan_protocols` proposes and for an official page for each unresolved call, passing in `signals` the unresolved calls the page documents, such as `["any", "isinstance", "len"]` for Python's built-in functions page; they go on the summary's `Signals:` line, which is what counts a page as a call's documentation unless its title names the call as code. Then call `resolve_apis` again. Fetching a saved page again with more `signals` adds them to the line.
5. `read_sections` lists a saved page's sections, or returns one section, or every section that names a word. A page splits at its headings and at definition entries that carry an id, such as one function's entry in Python's library reference. Read the sections a verdict will cite.
6. `check_coverage` checks `report.json` against the plan, without publishing history. Fix each problem it lists and check again until `ok` and `complete` are both true. `ok` alone means the record is well formed; `complete` stays false while a skipped file, an unverified disposition or an unverified fix remains, and the report then names each one and why it could not be settled.

To follow up on a pull request's earlier findings, call `prior_findings` after `plan_review` and pass its `prior.json` to `check_coverage`, as [following up](following-up.md) describes. Every tool but `analysis_chain` takes an optional `log` file and appends its call there. `analysis_chain` renders that log as a collapsible Markdown section for a reply or report; a `check_coverage` call that ran but found problems reads "ran, not ok".

Every result is a complete tool result whose `structuredContent` matches the tool's output schema. A failure the agent can fix, such as a bad argument, an unreadable plan or a fetch that did not finish, comes back as a tool result with `isError` set and the reason in its text.

## Protocol behavior

- There is no `initialize` handshake. Each request names its version in `params._meta["io.modelcontextprotocol/protocolVersion"]` and carries `io.modelcontextprotocol/clientCapabilities`. A request without them gets `-32602`. A version other than `2026-07-28` gets `-32022` with the supported versions in `data.supported`. A legacy `initialize` gets the same error, naming the supported version in its message.
- `server/discover` returns the supported versions, the `tools` capability, the server's name and version in `_meta`, and usage instructions. It and `tools/list` carry `ttlMs` and `cacheScope: "public"`. `tools/list` returns the tools in the same order every time and does not paginate, so it refuses any `cursor`.
- Messages are one JSON object per line. Only protocol messages go to standard output. Diagnostics go to standard error, and so does any output a wrapped script prints. Notifications, `notifications/cancelled` among them, get no reply. Calls run one at a time, so a cancelled call has already finished.
- The server keeps no state between requests and exits when standard input closes. A `tools/call` whose `name` is not a known tool's name, or not a string, gets `-32602`.
- `prior_findings` runs `gh api graphql` with read-only queries, so `gh` must be signed in to read the repository. It never writes to GitHub.
