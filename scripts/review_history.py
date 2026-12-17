"""Local, explicit reviewer identities. Line numbers never determine identity."""
from review_evidence import digest, present


def fingerprint(plan, settings, rules):
    data = {key: plan[key] for key in ("mode", "repo", "files", "excluded", "risk_inventory", "impact", "groups")}
    data.update(settings=settings, rules=rules)
    return digest(data)


def reuse(plan, previous):
    if not previous:
        return "no_history"
    if previous.get("repo") != plan["repo"]:
        raise ValueError("history belongs to another repository")
    if previous.get("fingerprint") != plan["fingerprint"]:
        return "inputs_changed"
    if (not previous.get("complete") or plan["impact"]["state"] != "available"
            or plan["excluded"] or plan["skipped_patterns"] or any(
                s["kind"] == "unavailable" for row in plan["risk_inventory"] for s in row["signals"])):
        return "incomplete"
    if any(item["state"] not in ("resolved", "dismissed") for item in previous["items"].values()):
        return "unresolved"
    return "equivalent" if previous["revisions"] != revisions(plan) else "unchanged"


def revisions(plan):
    return {key: plan.get(key) for key in ("base", "merge_base", "parent", "snapshot")}


def reconcile(plan, report, previous, complete, add):
    prior = previous.get("items", {})
    if previous and previous.get("repo") != plan["repo"]:
        raise ValueError("history belongs to another repository")
    current = {}
    for finding in report.get("findings", []):
        key = finding.get("id")
        if not present(key) or key in current:
            add("duplicate_or_missing_id", str(key))
            continue
        current[key] = finding
    decisions = report.get("decisions", {})
    links = {}
    for comment in report.get("coderabbit", []):
        key = comment["id"]
        if key not in current and key not in prior:
            add("unlinked_comment", key)
        if not all(present(comment.get(field)) for field in ("source", "evidence")):
            add("missing_comment_source", key)
        links.setdefault(key, []).append(comment)
    for key in decisions:
        if key not in prior or key in current:
            add("invalid_decision", key)
    items = {}
    for key in sorted(set(prior) | set(current)):
        old = prior.get(key, {})
        decision = decisions.get(key, {})
        events = old.get("events", [])
        event = {"revisions": revisions(plan), "fingerprint": plan["fingerprint"], "comments": links.get(key, [])}
        if key in current:
            state = "new" if not old else "open"
            if old.get("last_confirmed") in ("resolved", "dismissed"):
                state = "reopened"
            event["finding"] = current[key]
        elif decision:
            state = decision["state"]
            if state not in ("resolved", "dismissed") or not present(decision.get("evidence")):
                add("unsupported_decision", key)
                state = "unverified"
            if state == "resolved" and not complete:
                add("incomplete_resolution", key)
                state = "unverified"
            event["decision"] = decision
        elif old["state"] in ("resolved", "dismissed"):
            state = old["state"]
        else:
            state = "unverified"
        event["state"] = state
        items[key] = {"state": state, "events": events + [event],
                      "last_confirmed": old.get("last_confirmed") if state == "unverified" else state}
    return {"repo": plan["repo"], "fingerprint": plan["fingerprint"], "revisions": revisions(plan),
            "complete": complete, "items": items}
