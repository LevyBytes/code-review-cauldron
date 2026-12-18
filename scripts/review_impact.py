"""Advisory local graph. Edges run from consumer to provider."""
import json
from collections import defaultdict
from pathlib import Path

from review_evidence import digest, safe, LIMIT

MAX_ENTRIES = 100_000


def impact(graph, groups, paths, protected, read, hashed_paths=()):
    if not graph:
        return {"state": "unavailable"}
    try:
        with Path(graph).open("rb") as handle:
            data = handle.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError
        raw = json.loads(data)
        edges = raw["dependencies"]
        sensitive = raw.get("sensitive", [])
        if (not isinstance(edges, dict) or not isinstance(sensitive, list)
                or not all(isinstance(values, list) for values in edges.values())):
            raise ValueError
        edges = {caller: set(targets) for caller, targets in edges.items()}
        reverse = defaultdict(set)
        for caller, targets in edges.items():
            for target in targets:
                reverse[target].add(caller)
        sensitive = set(sensitive)
        nodes = set(edges) | set(reverse) | sensitive
        if not nodes or len(nodes) > 10000 or any(not safe(n) or protected(n) for n in nodes):
            raise ValueError
        rows, relevant = {}, set()
        remaining = MAX_ENTRIES
        visits = MAX_ENTRIES
        for path in paths:
            if path not in nodes:
                rows[path] = {"reach": "unknown"}
                continue
            remaining -= len(reverse[path])
            if remaining < 0:
                return {"state": "unusable"}
            seen, pending = {path}, [path]
            while pending:
                node = pending.pop()
                for neighbor in reverse[node]:
                    visits -= 1
                    if visits < 0:
                        return {"state": "unusable"}
                    if neighbor not in seen:
                        remaining -= 1
                        if remaining < 0:
                            return {"state": "unusable"}
                        seen.add(neighbor)
                        pending.append(neighbor)
            consumers = seen - {path}
            dependencies, pending = {path}, [path]
            while pending:
                node = pending.pop()
                for neighbor in edges.get(node, []):
                    visits -= 1
                    if visits < 0:
                        return {"state": "unusable"}
                    if neighbor not in dependencies:
                        remaining -= 1
                        if remaining < 0:
                            return {"state": "unusable"}
                        dependencies.add(neighbor)
                        pending.append(neighbor)
            dependencies.remove(path)
            relevant.update(consumers | dependencies)
            rows[path] = {"callers": sorted(reverse[path]), "consumers": sorted(consumers),
                          "dependencies": sorted(dependencies), "sensitive": path in sensitive,
                          "reach": "shared" if len(consumers) > 1 else "local" if not consumers else "single"}
        routes = []
        for group in groups:
            context = set()
            for path in group:
                for key in ("consumers", "dependencies"):
                    context.update(rows[path].get(key, []))
            context.difference_update(group)
            remaining -= len(context)
            if remaining < 0:
                return {"state": "unusable"}
            routes.append(sorted(context))
        hashes = {}
        for path in sorted(relevant - set(hashed_paths)):
            try:
                content = read(path)
                if len(content) > LIMIT:
                    raise ValueError
                hashes[path] = digest(content)
            except (OSError, ValueError, RuntimeError):
                hashes[path] = None
        complete = set(paths) <= nodes and None not in hashes.values()
        return {"state": "available" if complete else "partial", "graph": digest(raw),
                "paths": rows, "group_context": routes, "dependency_hashes": hashes}
    except (ValueError, OSError, KeyError, TypeError, RecursionError):
        return {"state": "unusable"}
