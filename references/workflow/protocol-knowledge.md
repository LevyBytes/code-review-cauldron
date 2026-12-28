# Protocol and spec knowledge

Code that talks to a protocol, a device standard or a platform API is right only if it follows that specification: which states allow which calls, what each error code means, when to retry, what cancellation guarantees, how text is encoded, what order results come in. The diff cannot show these rules. Before reviewing such code, get the specification into the shared research store and review against it.

The store is the folder in the `RESEARCH` environment variable, shared by every project and laid out as the context management skill's research store describes: one folder per saved page under `documentation/<main subject>/<sub topic>/<name>/`, each with its record and a `SUMMARY_<id>.md`.

## Scan the plan

After the planner, run the scan on the plan:

```powershell
python "<skill>/scripts/protocol_scan.py" --plan "<work folder>/plan.json" --out "<work folder>/protocols.json"
```

It searches the changed lines and the 20 lines around them, and the 20 lines around each deleted line in the old version of the file, for the signals in [the signal list](../../assets/protocol-signals.json) (API names, constants, message types, URL paths, service types), plus any `Signals:` line in a store summary that names the protocol. For each protocol it finds, `protocols.json` lists the matching lines, the summaries already in the store, and under `fetch` the official sources no stored summary or record cites yet. A file whose bytes changed since the plan is listed under `unread`; plan again. Without `RESEARCH`, give `--research`.

A protocol the list does not know still counts. When the changed code calls a device, network or platform API, add it by hand: its name, the version the code targets, and its specification or platform documentation.

## Fetch what is missing

Fetch every proposed source before reviewing, without waiting to ask: the agent finds and saves the official specification the review needs. Save each page with the context management skill's study script, one at a time and within its pauses and site limits:

```powershell
python "$env:DEVSKILLS/context-management-with-markdown/scripts/self_improvement/research/studies/study_fetch.py" --out-dir "$env:RESEARCH" --kind documentation --field "<field from protocols.json>" "<url>"
```

Prefer, in this order: the official specification, the platform vendor's documentation, then the reference implementation's source (such as SANE's backends or Microsoft's hcsshim) where the specification is silent. Find the page the code's version needs: a specification's landing page often links to the PDF or section that holds the rules, so follow it and save that too. A page that refuses scripts is opened in a browser and saved with `--page`, as the research store page says. When no official copy can be had, use the most authoritative copy found and say so in the summary.

## External calls

The planner lists, under each file's `apis`, the names its changed lines call that the repository does not define, such as `MoveFileExW`, `strtok_s` or `querySelector`. Each needs official documentation in the store before the review is complete. `resolve_apis` on the [MCP server](mcp-server.md) gives the saved sections about each name and the names still missing. For each missing name, find its official reference page, such as Microsoft Learn for Win32 and the C runtime, MDN for web APIs or the language's own library reference, and save it with `fetch_docs`, giving in `signals` the missing names that page documents. One page often covers a family, such as `strcpy_s, wcscpy_s, _mbscpy_s`. Read the sections the code depends on with `read_sections` and cite them in the file's verdicts. A name the inventory took for external but the repository defines is marked `internal` with its definition's line.

## Write the summary

Read each saved source in full, then write the body of its `SUMMARY_<id>.md`:

- the version the source covers;
- the obligations the code must meet, numbered and each citing its section or page: required call order and states, preconditions, what each status or error code means and what the caller must do, retry, timeout and back-off rules, cancellation and cleanup, limits, encodings and byte order, ordering guarantees and the ones the source does not give;
- a `Signals:` line of literal names (functions, constants, message names, paths) that show code using this protocol, so later scans find it.

Write the obligations in your own words and quote only short phrases. Update the summary when a later review needs a part not yet covered.

## Review against it

When a [state chain](../review-method/state-chains.md) crosses a protocol boundary, check each step against the summary's obligations. A finding cites the obligation and its source section in `verified_by`, such as "TWAIN 2.5, chapter 3, State 6: the source may be closed only after `MSG_ENDXFER`". A path whose rule no saved source covers is a pending item naming the specification and section needed. An ordering or encoding the code assumes but the specification does not promise is a finding.
