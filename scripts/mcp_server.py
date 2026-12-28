"""Code Review Cauldron's review tools as a Model Context Protocol server over stdio.

Usage:
  python mcp_server.py

Speaks MCP revision 2026-07-28 with the Python standard library only: one JSON-RPC message per
line on standard input and output, logs on standard error. Every request carries its protocol
version and client capabilities in params._meta; there is no initialize handshake. It answers
server/discover, tools/list and tools/call, ignores notifications such as notifications/cancelled
(each call runs to completion before the next line is read), and exits when standard input closes.

Each tool runs the matching script's own command line, so the scripts' checks apply unchanged:
plan_review (review_plan.py), scan_protocols (protocol_scan.py), resolve_apis and read_sections
(api_contracts.py), fetch_docs (the context management skill's study_fetch.py, found through
DEVSKILLS), prior_findings (prior_findings.py, which reads a pull request's review threads with gh)
and check_coverage (review_coverage.py, check only). Every tool but analysis_chain takes an optional
log file and appends its call there; analysis_chain renders that log as Markdown. The research store comes from the
call's research argument, else the RESEARCH environment variable.

Only fetch_docs and prior_findings use the network, and only fetch_docs writes to the research
store; plan_review and prior_findings write only their out files, and every tool its log. Git runs read-only, through the planner's allowlist.
"""
from __future__ import annotations

import contextlib
import datetime
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import api_contracts  # noqa: E402
import prior_findings  # noqa: E402
import protocol_scan  # noqa: E402
import review_coverage  # noqa: E402
import review_plan  # noqa: E402

PROTOCOL = "2026-07-28"
SUPPORTED = [PROTOCOL]
SERVER = {"name": "code-review-cauldron", "version": "1.0.0"}
TTL = {"ttlMs": 3_600_000, "cacheScope": "public"}
INSTRUCTIONS = (
    "Review a change in this order: plan_review; scan_protocols; resolve_apis; for each unresolved name, "
    "find its official documentation page and save it with fetch_docs, passing in signals the unresolved names "
    "that page documents, then call resolve_apis again; read_sections to read what the "
    "saved pages say; review every block plan_review lists: read the whole function around it, say what it did "
    "before and does now, trace its callers and its error, timeout and cancellation paths, and give it a blocks "
    "note with behavior, traced and tried in report.json. tried attacks the block: at least two concrete cases on "
    "different questions (edge-values, repetition, concurrency, partial-failure, error-path, timeout, cancellation, "
    "data-flow, replacements, callers, signatures, delegation), each with the exact values, settings or order of "
    "events, what the code then does, and the verdict holds, finding or pending; try the cases most likely to "
    "break it, such as each mode or enum value the block branches on, a count above and below the expected one, "
    "and a file or reply that is missing, partial or rejected. A case whose outcome is wrong is a finding; then check_coverage until it reports ok and complete, or the "
    "report names each item left unverified and why. To follow up on a pull request's earlier "
    "review, also call prior_findings after plan_review and give every finding a verdict. Pass the same log file "
    "to every call and render it with analysis_chain to show how each verdict was reached. Platform and library behavior is "
    "never assumed: every external call in the plan needs a verdict citing a saved section that names it.")
STUDY_FETCH = Path("context-management-with-markdown/scripts/self_improvement/research/studies/study_fetch.py")


def string(description, **extra):
    return {"type": "string", "description": description, **extra}


RESEARCH_ARG = string("Research store folder; defaults to the RESEARCH environment variable.")
TOOLS = [
    {"name": "plan_review", "title": "Plan a review",
     "description": "Choose the files to review, their rule pages, groups, risk signals and the external calls "
                    "their changed lines make. Writes the plan JSON to out, outside the reviewed folder.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["repo", "out"], "properties": {
         "repo": string("Repository or folder to review."),
         "out": string("Where to write plan.json; must be outside the reviewed folder."),
         "mode": string("What to review.", enum=["workspace", "range", "commit", "tree"], default="workspace"),
         "from": string("Range mode: the branch or commit the change starts from."),
         "to": string("Range mode: the target; defaults to HEAD."),
         "commit": string("Commit mode: the commit to review."),
         "exclude": {"type": "array", "items": {"type": "string"}, "description": "Extra globs to leave out."},
         "include_tests": {"type": "boolean", "description": "Tree mode: review test code and fixtures too."},
         "skip_tests": {"type": "boolean",
                        "description": "Leave a change's test files out; they are reviewed by default."},
         "group_size": {"type": "integer", "minimum": 1, "description": "Most files per group (default 10)."},
         "previous": string("Prior successful coverage result.")}},
     "outputSchema": {"type": "object", "required": ["plan", "plan_id", "files"], "properties": {
         "plan": {"type": "string"}, "plan_id": {"type": "string"},
         "files": {"type": "array", "items": {"type": "object"}}, "excluded": {"type": "integer"},
         "groups": {"type": "array"}}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}},
    {"name": "scan_protocols", "title": "Find protocols and platform APIs",
     "description": "Search the plan's changed lines and the lines near them for protocol and platform API "
                    "signals; list the matching lines, the store summaries that cover each protocol, and the "
                    "official sources still to fetch.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["plan"], "properties": {
         "plan": string("plan.json from plan_review."), "research": RESEARCH_ARG,
         "window": {"type": "integer", "minimum": 0, "description": "Lines searched around each change (default 20)."}}},
     "outputSchema": {"type": "object", "required": ["protocols", "unread"], "properties": {
         "protocols": {"type": "array"}, "unread": {"type": "array"}}},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "resolve_apis", "title": "Find documentation for external calls",
     "description": "For every external call in the plan, list the saved documentation sections that name it, "
                    "and the names no saved source covers yet. Fetch an official page for each unresolved name.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["plan"], "properties": {
         "plan": string("plan.json from plan_review."), "research": RESEARCH_ARG}},
     "outputSchema": {"type": "object", "required": ["resolved", "unresolved"], "properties": {
         "resolved": {"type": "object"}, "unresolved": {"type": "array", "items": {"type": "string"}},
         "calls": {"type": "object"}}},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "fetch_docs", "title": "Save a documentation page",
     "description": "Save one official documentation or specification page into the research store with the "
                    "context management skill's study script, and return the saved source file. signals adds "
                    "the calls the page documents to its summary's Signals line, so resolve_apis and "
                    "check_coverage count the page as their documentation.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["url", "field"], "properties": {
         "url": string("The official page to save.", format="uri"),
         "field": string("Store field such as computer_science/operating_systems."),
         "name": string("Folder name for a new page whose title gives none; a saved page keeps its folder."),
         "signals": {"type": "array", "items": {"type": "string"},
                     "description": "Calls this page documents, such as any or isinstance, for its Signals line."},
         "research": RESEARCH_ARG}},
     "outputSchema": {"type": "object", "required": ["exit", "sources"], "properties": {
         "exit": {"type": "integer"}, "sources": {"type": "array", "items": {"type": "string"}},
         "output": {"type": "string"}}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True}},
    {"name": "read_sections", "title": "Read a saved page by section",
     "description": "Split a saved source into sections. Without section or contains, list the section ids and "
                    "titles; with section, return that section's text; with contains, return every section "
                    "that names that word. Verdicts cite a source and one of these section ids.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["source"], "properties": {
         "source": string("Saved source file, relative to the research store."),
         "section": string("A section id to return in full."),
         "contains": string("Return the sections that name this word."), "research": RESEARCH_ARG}},
     "outputSchema": {"type": "object", "required": ["source", "sections"], "properties": {
         "source": {"type": "string"}, "sections": {"type": "array", "items": {"type": "object"}}}},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "prior_findings", "title": "Place a pull request's earlier findings",
     "description": "Fetch a pull request's review threads with a read-only GitHub query and, for each finding, "
                    "whether this change touched its lines before it was made (origin) and whether they changed "
                    "since (since). Writes prior.json for check_coverage.",
     "inputSchema": {"type": "object", "additionalProperties": False,
                     "required": ["plan", "repository", "pull_request", "out"], "properties": {
         "plan": string("plan.json from plan_review, in range or commit mode."),
         "repository": string("The GitHub repository as owner/name."),
         "pull_request": {"type": "integer", "minimum": 1, "description": "The pull request number."},
         "earlier_pull_requests": {"type": "array", "items": {"type": "integer"},
                                  "description": "Pull requests this one is stacked on, besides those its description names."},
         "out": string("Where to write prior.json, outside the reviewed folder.")}},
     "outputSchema": {"type": "object", "required": ["prior", "findings"], "properties": {
         "prior": {"type": "string"}, "findings": {"type": "array", "items": {"type": "object"}}}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True}},
    {"name": "analysis_chain", "title": "Show the analysis chain",
     "description": "Render a call log written through the log argument as a collapsible Markdown section listing "
                    "each tool call, its arguments and what it returned, for a report or a reply.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["log"], "properties": {
         "log": string("The call log file.")}},
     "outputSchema": {"type": "object", "required": ["markdown", "calls"], "properties": {
         "markdown": {"type": "string"}, "calls": {"type": "integer"}}},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "check_coverage", "title": "Check a review report",
     "description": "Check report.json against its plan: every planned file reviewed or skipped, a note for "
                    "each rule page, a cited verdict for each external call, dispositions for risk signals "
                    "and valid findings. Publishes no history.",
     "inputSchema": {"type": "object", "additionalProperties": False, "required": ["plan", "report", "repo"],
                     "properties": {"plan": string("plan.json"), "report": string("report.json"),
                                    "repo": string("The reviewed repository."),
                                    "previous": string("Same previous result given to plan_review."),
                                    "prior": string("prior.json from prior_findings."),
                                    "research": RESEARCH_ARG}},
     "outputSchema": {"type": "object", "required": ["ok"], "properties": {
         "ok": {"type": "boolean"}, "complete": {"type": "boolean"}, "problems": {"type": "array"},
         "expected_summary": {"type": "object"}, "error": {"type": "string"}}},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
]
LOG_ARG = string("Append this call to this log file (JSON lines), for analysis_chain.")
for _tool in TOOLS:
    if _tool["name"] != "analysis_chain":
        _tool["inputSchema"]["properties"]["log"] = LOG_ARG
BY_NAME = {tool["name"]: tool for tool in TOOLS}


class RpcError(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.code, self.message, self.data = code, message, data


class ToolError(Exception):
    """A failure the model can act on; returned as a tool result with isError set."""


def log(text):
    print(f"cauldron-mcp: {text}", file=sys.stderr, flush=True)


def check_arguments(schema, arguments):
    """The schema checks these tools need: an object, required keys, no unknown keys, types, enums, minimums."""
    if not isinstance(arguments, dict):
        raise ToolError("arguments must be an object")
    for key in schema.get("required", []):
        if key not in arguments:
            raise ToolError(f"missing argument: {key}")
    types = {"string": str, "boolean": bool, "array": list, "object": dict}
    for key, value in arguments.items():
        spec = schema["properties"].get(key)
        if spec is None:
            raise ToolError(f"unknown argument: {key}")
        kind = spec["type"]
        if kind == "integer":
            if type(value) is not int:
                raise ToolError(f"{key} must be an integer")
            if value < spec.get("minimum", value):
                raise ToolError(f"{key} must be at least {spec['minimum']}")
        elif not isinstance(value, types[kind]) or (kind != "boolean" and isinstance(value, bool)):
            raise ToolError(f"{key} must be a {kind}")
        if kind == "array":
            item = spec.get("items", {}).get("type", "string")
            ok = (lambda v: type(v) is int) if item == "integer" else (lambda v: isinstance(v, str))
            if not all(ok(v) for v in value):
                raise ToolError(f"{key} must hold {item}s")
        if "enum" in spec and value not in spec["enum"]:
            raise ToolError(f"{key} must be one of {spec['enum']}")
        if kind == "string" and any(c in value for c in "\0\r\n"):
            raise ToolError(f"{key} holds a control character")


def run_main(function, argv):
    """Run a script's main() with its output captured; return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = function(argv)
        except SystemExit as error:
            code = error.code if isinstance(error.code, int) else 2
    return code, out.getvalue(), err.getvalue()


def store_path(arguments) -> Path:
    value = arguments.get("research") or os.environ.get("RESEARCH")
    if not value:
        raise ToolError("no research store: pass research or set RESEARCH")
    path = Path(value)
    if not path.is_dir():
        raise ToolError(f"research store not found: {path}")
    return path


def load_plan(path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ToolError(f"cannot read plan: {error}") from None


def plan_review(a):
    argv = ["--repo", a["repo"], "--out", a["out"], "--mode", a.get("mode", "workspace")]
    for key, flag in (("from", "--from"), ("to", "--to"), ("commit", "--commit"), ("previous", "--previous")):
        if key in a:
            argv += [flag, a[key]]
    for glob in a.get("exclude", []):
        argv += ["--exclude", glob]
    if a.get("include_tests"):
        argv.append("--include-tests")
    if a.get("skip_tests"):
        argv.append("--skip-tests")
    if "group_size" in a:
        argv += ["--group-size", str(a["group_size"])]
    code, _, err = run_main(review_plan.main, argv)
    if code != 0:
        raise ToolError(err.strip() or f"review_plan exited {code}")
    plan = load_plan(a["out"])
    files = [{"path": f["path"], "status": f["status"], "pages": f.get("pages", []),
              "changed": f.get("changed", []), "blocks": f.get("blocks", []),
              "apis": [x["symbol"] for x in f.get("apis", [])]}
             for f in plan["files"]]
    return {"plan": str(Path(a["out"]).resolve()), "plan_id": plan["plan_id"], "files": files,
            "excluded": len(plan.get("excluded", [])), "groups": plan.get("groups", [])}


def scan_protocols(a):
    argv = ["--plan", a["plan"], "--research", str(store_path(a))]
    if "window" in a:
        argv += ["--window", str(a["window"])]
    code, out, err = run_main(protocol_scan.main, argv)
    if code != 0:
        raise ToolError(err.strip() or f"protocol_scan exited {code}")
    return json.loads(out)


def resolve_apis(a):
    plan = load_plan(a["plan"])
    calls = {}
    for item in plan.get("files", []):
        for api in item.get("apis", []):
            calls.setdefault(api["symbol"], []).append(f"{item['path']}:{','.join(map(str, api['lines']))}")
    result = api_contracts.resolve(sorted(calls), store_path(a)) if calls else {"resolved": {}, "unresolved": []}
    return {**result, "calls": calls}


def study(command):
    """Run the study script hidden, with no input, and return the finished process."""
    try:
        return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                              stdin=subprocess.DEVNULL, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ToolError(f"study_fetch did not finish: {error}") from None


def fetch_docs(a):
    store = store_path(a)
    skills = os.environ.get("DEVSKILLS")
    script = Path(skills) / STUDY_FETCH if skills else None
    if script is None or not script.is_file():
        raise ToolError("study_fetch.py not found: set DEVSKILLS to the skills folder holding context-management-with-markdown")
    names = a.get("signals", [])
    bad = [n for n in names if not re.fullmatch(r"[^\s,`]+", n)]
    if bad:
        raise ToolError(f"signals must be call names without spaces, commas or backticks: {bad}")
    base = [sys.executable, "-X", "utf8", "-I", "-B", str(script), "--out-dir", str(store),
            "--kind", "documentation", "--field", a["field"]]
    # A page already in the store keeps its folder: study_fetch renames a stored work's folder to any --name it
    # is given, which would move a page other reports cite. name is used only when the title gives no folder name.
    done = study(base + [a["url"]])
    full = done.stdout + done.stderr
    if done.returncode != 0 and "name" in a and "--name" in full:
        done = study(base + ["--name", a["name"], a["url"]])
        full = done.stdout + done.stderr
    output = full[-4000:]
    if done.returncode != 0:
        raise ToolError(f"study_fetch exited {done.returncode}: {output}")
    # The study script names the folder and the file it saved; other runs writing to the shared store
    # at the same time never show up here.
    root = store.resolve()
    saved = re.search(r"^(?:Saved|Updated) (\S+) \([^)]*\) in:\r?\n  (.+?)\r?$", full, re.M)
    # The file name, without the note the study script adds for a copy it checked against the record.
    document = re.search(r"^  the study itself: (.+?)(?: \([^()\n]*, checked against the record[^\n]*\))?\r?$", full, re.M)
    if not saved or not document:
        raise ToolError(f"study_fetch saved no page to read: {output}")
    folder = Path(saved.group(2)).resolve()
    page = folder / document.group(1)
    if not folder.is_relative_to(root) or not page.is_file():
        raise ToolError(f"study_fetch reported a page outside the research store: {page}")
    if names:
        add_signals(folder / f"SUMMARY_{saved.group(1)}.md", names)
    return {"exit": done.returncode, "sources": [page.relative_to(root).as_posix()], "output": output}


def add_signals(summary: Path, names: list[str]) -> None:
    """Add names to a summary's Signals line, keeping the names it already lists."""
    try:
        lines = summary.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise ToolError(f"cannot read the page's summary to add signals: {error}") from None
    at = next((i for i, line in enumerate(lines) if line.startswith("Signals:")), None)
    listed = [] if at is None else [n.strip().strip("`") for n in lines[at][len("Signals:"):].split(",") if n.strip()]
    line = "Signals: " + ", ".join(listed + [n for n in dict.fromkeys(names) if n not in listed])
    if at is None:
        lines += ["", line]
    else:
        lines[at] = line
    summary.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def read_sections(a):
    store = store_path(a)
    try:
        sections = api_contracts.section_list(store, a["source"])
    except (OSError, ValueError) as error:
        raise ToolError(str(error)) from None
    if "section" in a:
        chosen = [s for s in sections if s["id"] == a["section"]]
        if not chosen:
            raise ToolError(f"no section {a['section']!r}; call without section to list them")
    elif "contains" in a:
        chosen = [s for s in sections if api_contracts.names_word(s["title"] + " " + s["text"], a["contains"])]
    else:
        chosen = [{"id": s["id"], "title": s["title"], "chars": len(s["text"])} for s in sections]
    return {"source": a["source"], "sections": chosen}


def check_coverage(a):
    argv = ["--plan", a["plan"], "--report", a["report"], "--repo", a["repo"], "--check-only",
            "--research", str(store_path(a))]
    if "previous" in a:
        argv += ["--previous", a["previous"]]
    if "prior" in a:
        argv += ["--prior", a["prior"]]
    code, out, err = run_main(review_coverage.main, argv)
    try:
        result = json.loads(out)
    except ValueError:
        raise ToolError(err.strip() or f"review_coverage exited {code}") from None
    return {key: result[key] for key in ("ok", "complete", "problems", "expected_summary", "error") if key in result}


def prior(a):
    plan = load_plan(a["plan"])
    if not plan.get("snapshot"):
        raise ToolError("plan in range or commit mode, so the finding lines can be placed against a fixed head")
    repo = Path(plan["repo"])
    out = Path(a["out"])
    if out.resolve().is_relative_to(repo.resolve()):
        raise ToolError("write prior.json outside the reviewed folder")
    base = plan.get("base") or plan.get("parent") or plan.get("merge_base")
    try:
        record = prior_findings.fetch(a["repository"], a["pull_request"])
        prior_findings.provenance(repo, record, base, plan["snapshot"], review_plan.git)
        earlier = [*record["stacked_on"], *a.get("earlier_pull_requests", [])]
        prior_findings.attribute(record, repo, review_plan.git, earlier)
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        raise ToolError(str(error)) from None
    record["plan_id"] = plan["plan_id"]
    out.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return {"prior": str(out.resolve()), "findings": record["findings"]}


def analysis_chain(a):
    try:
        calls = [json.loads(line) for line in Path(a["log"]).read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, ValueError) as error:
        raise ToolError(f"cannot read the log: {error}") from None
    parts = ["<details>", "<summary>Analysis chain</summary>", ""]
    for number, call in enumerate(calls, 1):
        state = "failed" if call.get("isError") else "ran, not ok" if call.get("ok") is False else "ok"
        parts += [f"{number}. `{call['tool']}` ({state}, {call['time']})", "",
                  "   ```json", "   " + json.dumps(call.get("arguments", {}), ensure_ascii=False), "   ```", "",
                  f"   Returned: {call.get('summary', '')}", ""]
    parts.append("</details>")
    return {"markdown": "\n".join(parts), "calls": len(calls)}


def log_refusal(arguments):
    """Why a call's log may not be written, or None. A log never goes inside the reviewed folder,
    which is the call's repo or its plan's repo; the check runs before the tool does anything."""
    if not isinstance(arguments, dict) or "log" not in arguments:
        return None
    path = arguments["log"]
    if not isinstance(path, str) or not path or any(c in path for c in "\0\r\n"):
        return "log must be a file path"
    roots = [arguments.get("repo")]
    if isinstance(arguments.get("plan"), str):
        try:
            roots.append(json.loads(Path(arguments["plan"]).read_text(encoding="utf-8")).get("repo"))
        except (OSError, ValueError, AttributeError):
            pass
    try:
        target = Path(path).resolve()
        for root in roots:
            if isinstance(root, str) and root and (target.is_relative_to(Path(root).resolve())
                                                   or target.parent.resolve().is_relative_to(Path(root).resolve())):
                return f"refusing to write the log inside the reviewed folder: {path}"
    except (OSError, ValueError) as error:  # such as a NUL in repo: refuse the call, never end the server
        return f"cannot check the log against the reviewed folder: {error}"
    return None


def record_call(name, arguments, result):
    """Append one call to the log the arguments name; a log that cannot be written is reported on stderr."""
    path = arguments.get("log")
    if not isinstance(path, str) or not path or any(c in path for c in "\0\r\n"):
        return
    text = result["content"][0]["text"] if result.get("content") else ""
    entry = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "tool": name,
             "arguments": {k: v for k, v in arguments.items() if k != "log"},
             "isError": result.get("isError", False), "summary": text[:600]}
    verdict = result.get("structuredContent", {}).get("ok")
    if isinstance(verdict, bool):  # check_coverage's own answer, apart from whether the call ran
        entry["ok"] = verdict
    try:
        with open(path, "a", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError as error:
        log(f"cannot append to {path}: {error}")


HANDLERS = {"plan_review": plan_review, "scan_protocols": scan_protocols, "resolve_apis": resolve_apis,
            "fetch_docs": fetch_docs, "read_sections": read_sections, "prior_findings": prior,
            "analysis_chain": analysis_chain, "check_coverage": check_coverage}


def check_meta(params):
    meta = params.get("_meta") if isinstance(params, dict) else None
    if not isinstance(meta, dict) or not isinstance(meta.get("io.modelcontextprotocol/protocolVersion"), str):
        raise RpcError(-32602, "Invalid params: _meta must carry io.modelcontextprotocol/protocolVersion")
    version = meta["io.modelcontextprotocol/protocolVersion"]
    if version not in SUPPORTED:
        raise RpcError(-32022, "Unsupported protocol version", {"supported": SUPPORTED, "requested": version})
    if not isinstance(meta.get("io.modelcontextprotocol/clientCapabilities"), dict):
        raise RpcError(-32602, "Invalid params: _meta must carry io.modelcontextprotocol/clientCapabilities")


def handle(method, params):
    if method == "initialize":
        requested = params.get("protocolVersion") if isinstance(params, dict) else None
        raise RpcError(-32022, f"Unsupported protocol version; this server supports {', '.join(SUPPORTED)} "
                               "without an initialize handshake",
                       {"supported": SUPPORTED, "requested": requested if isinstance(requested, str) else ""})
    if method not in ("server/discover", "tools/list", "tools/call"):
        raise RpcError(-32601, f"Method not found: {method}")
    check_meta(params)
    if method == "server/discover":
        return {"resultType": "complete", "supportedVersions": SUPPORTED, "capabilities": {"tools": {}},
                "instructions": INSTRUCTIONS, "_meta": {"io.modelcontextprotocol/serverInfo": SERVER}, **TTL}
    if method == "tools/list":
        if "cursor" in params:
            raise RpcError(-32602, "Invalid params: unknown cursor")
        return {"resultType": "complete", "tools": TOOLS, **TTL}
    name = params.get("name")
    if not isinstance(name, str) or name not in BY_NAME:
        raise RpcError(-32602, f"Invalid params: unknown tool {name!r}")
    arguments = params.get("arguments", {})
    refused = log_refusal(arguments)
    if refused:
        return {"resultType": "complete", "isError": True, "content": [{"type": "text", "text": refused}]}
    result = call_tool(name, arguments)
    if isinstance(arguments, dict):
        record_call(name, arguments, result)
    return result


def call_tool(name, arguments):
    try:
        check_arguments(BY_NAME[name]["inputSchema"], arguments)
        with contextlib.redirect_stdout(sys.stderr):
            result = HANDLERS[name](arguments)
    except ToolError as error:
        return {"resultType": "complete", "isError": True, "content": [{"type": "text", "text": str(error)}]}
    except Exception as error:  # a tool fault must not end the server
        log(f"{name} failed: {error!r}")
        return {"resultType": "complete", "isError": True,
                "content": [{"type": "text", "text": f"{name} failed: {type(error).__name__}: {error}"}]}
    return {"resultType": "complete", "isError": False, "structuredContent": result,
            "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}


def respond(message) -> dict | None:
    """The response to one parsed message, or None for a notification."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        ident = message.get("id") if isinstance(message, dict) else None
        return {"jsonrpc": "2.0", "id": ident if type(ident) in (str, int) else None,
                "error": {"code": -32600, "message": "Invalid Request"}}
    if "id" not in message:
        return None
    ident = message["id"]
    if type(ident) not in (str, int):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request: id must be a string or integer"}}
    params = message.get("params", {})
    if not isinstance(params, dict):
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": -32602, "message": "Invalid params"}}
    try:
        return {"jsonrpc": "2.0", "id": ident, "result": handle(message["method"], params)}
    except RpcError as error:
        body = {"code": error.code, "message": error.message}
        if error.data is not None:
            body["data"] = error.data
        return {"jsonrpc": "2.0", "id": ident, "error": body}


def serve(stdin, stdout) -> None:
    for raw in stdin:
        line = raw.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            try:
                reply = respond(message)
            except Exception as error:  # a fault outside a tool must not end the server either
                log(f"request failed: {error!r}")
                ident = message.get("id") if isinstance(message, dict) else None
                reply = {"jsonrpc": "2.0", "id": ident if type(ident) in (str, int) else None,
                         "error": {"code": -32603, "message": f"Internal error: {type(error).__name__}"}}
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False, separators=(",", ":")) + "\n")
            stdout.flush()


def main() -> int:
    stdin = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace", newline="\n")
    stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", newline="\n", write_through=True)
    serve(stdin, stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
