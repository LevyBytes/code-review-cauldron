"""Combine group submissions without dropping evidence or imposing a finding limit."""
import re
from collections import defaultdict

from review_evidence import present

ORDER = ("critical", "high", "medium", "low")


def ticket_key(text, project):
    match = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)/(?:issues|pull)/(\d+)/?(?:[?#].*)?", text)
    if match:
        return match[1].lower() + "#" + match[2]
    if project and re.fullmatch(r"#\d+", text):
        return project.lower() + text
    if re.fullmatch(r"[^/\s#]+/[^/\s#]+#\d+", text):
        return text.lower()
    return text


def combine(plan, report, add):
    expected = dict(enumerate(plan["groups"], 1))
    groups = report.get("groups")
    if groups is None:
        if len(expected) > 1:
            add("missing_groups", "submit groups and an interaction review")
        groups = [{"group": 1, "state": "reviewed", "files": report.get("files", []),
                   "findings": report.get("findings", []), "tickets": report.get("tickets", [])}] if expected else []
        if not expected and (report.get("files") or report.get("findings")):
            add("unexpected_files", "empty plan")
    elif any(report.get(field) for field in ("files", "findings", "tickets")[:3 if expected or groups else 2]):
        add("mixed_submissions", "place all files, findings and tickets in groups")
    seen, files, findings, tickets = set(), [], defaultdict(list), defaultdict(list)

    def take_tickets(items, index):
        for item in items:
            key = ticket_key(item["ticket"], report.get("project", ""))
            if not present(item.get("evidence")) or not present(item.get("conclusion")):
                add("missing_ticket_evidence", key)
            tickets[key].append(dict(item, group=index))

    if not expected and groups == []:
        take_tickets(report.get("tickets", []), None)
    for group in groups:
        index = group["group"]
        if type(index) is not int or index not in expected or index in seen:
            add("bad_group", str(index))
            continue
        seen.add(index)
        if group["state"] != "reviewed":
            add("incomplete_group", f"{index}: {group['state']}")
        if set(expected[index]) != {f["path"] for f in group["files"]}:
            add("group_files", str(index))
        files.extend(group["files"])
        reviewed = {f["path"] for f in group["files"] if f.get("state") == "reviewed"}
        for item in group.get("findings", []):
            if item.get("path") not in reviewed:
                add("finding_outside_group", f"group {index}: {item.get('path')}")
            key = item.get("id")
            if not present(key) or item.get("severity") not in ORDER or not present(item.get("evidence")):
                add("invalid_group_finding", str(index))
                continue
            findings[key].append(dict(item, group=index))
        take_tickets(group.get("tickets", []), index)
    for index in sorted(set(expected) - seen):
        add("missing_group", str(index))
    if len(expected) > 1 and not present(report.get("interactions")):
        add("missing_interaction_review", "trace behavior across groups")
    conflicts, merged = {}, []
    for kind, collection in (("finding", findings), ("ticket", tickets)):
        for key, entries in collection.items():
            field = "content" if kind == "finding" else "conclusion"
            variants = {(e.get(field), e.get("behavior"), e.get("severity"), e.get("path"), e.get("category"),
                         e.get("start_line"), e.get("end_line"), e.get("improved_code")) for e in entries}
            if len(variants) > 1:
                name = kind + ":" + key
                reason = report.get("reconciliations", {}).get(name)
                conflicts[name] = reason
                if not present(reason):
                    add("unresolved_conflict", name)
            if kind == "finding":
                strongest = min(entries, key=lambda e: ORDER.index(e["severity"]))
                merged.append(dict(strongest, observations=entries))
    severity = min((item["severity"] for item in merged), key=ORDER.index, default=None)
    return dict(report, files=files, findings=merged, tickets=dict(tickets), conflicts=conflicts,
                highest_severity=severity)
