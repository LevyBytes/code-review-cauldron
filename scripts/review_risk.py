"""Collect metadata before ordinary exclusions. Inspect content only on admitted paths."""
import re
from pathlib import PurePosixPath

SENSITIVE = {
    "ownership": ("codeowners", ".pr_agent.toml", "jenkinsfile", ".gitlab-ci.yml", "azure-pipelines.yml",
                  ".travis.yml", "bitbucket-pipelines.yml", "docker-compose.yml", "compose.yaml"),
    "dependency": ("package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "npm-shrinkwrap.json",
                   "pyproject.toml", "poetry.lock", "pipfile", "pipfile.lock", "uv.lock", "cargo.toml", "cargo.lock",
                   "go.mod", "go.sum", "pom.xml", "build.gradle", "build.gradle.kts", "gemfile", "gemfile.lock",
                   "composer.json", "composer.lock", "packages.lock.json"),
    "instructions": ("agents.md", "claude.md", "skill.md", "instructions.md", "copilot-instructions.md"),
}
QUESTIONS = {
    "ownership": "Who can now change, deploy or approve this path?",
    "dependency": "Do manifests and lockfiles agree, including transitive or lockfile-only changes?",
    "instructions": "Which agents and workflows inherit the new instructions?",
    "infrastructure": "Which builds, containers, environments or migrations change?",
    "deleted": "Which callers relied on the old file? Check the previous revision.",
    "renamed": "Have consumers moved to the new path?",
    "sql": "Can this operation remove data or privileges? Check migration order and recovery.",
    "auth": "Which access decisions or credentials change? Record no values.",
    "cache": "Could invalidation, expiry or key changes allow stale reads?",
    "signature": "Check callers against the removed or rewritten signature.",
    "default": "What happens when the setting is absent?",
    "unavailable": "What evidence is missing from the content scan?",
    "custom": "What behavior is affected by this project pattern?",
}
SQL = re.compile(r"\b(?:drop\s+(?:database|schema|table|view|index|column)|truncate|revoke|"
                 r"alter\s+table\b.*?\b(?:drop|rename))\b", re.I)
AUTH = re.compile(r"auth(?:orization|entication)?|password|credential|secret|token|api[_-]?key|"
                  r"\b(?:iam|jwt|permissions?|roles?|acl)\b", re.I)
CACHE = re.compile(r"cache|redis|memcached|\bttl\b", re.I)
FUNCTION = re.compile(r"^\s*(?:(?:pub(?:\([^)]*\))?|export|default|async|unsafe|static|public|private|"
                      r"protected)\s+)*(?:(?:def|func|function|fn)\s+|(?:const|let|var)\s+\w+.*=>)")
METHOD = re.compile(r"^\s*(?!(?:if|for|while|switch|catch)\b)[\w$]+\s*\([^)]*\).*?\{")
CONFIG = {".toml", ".yaml", ".yml", ".json", ".ini", ".cfg", ".properties", ".conf"}


def patterns(values):
    """Owner supplied literal substrings only. No regular expressions or template evaluation."""
    valid, skipped = [], []
    for index, value in enumerate(values):
        if index >= 16 or not 1 <= len(value) <= 100 or not value.isprintable() or not value.strip():
            skipped.append(index)
        else:
            valid.append((index, value))
    return valid, skipped


def signal(row, kind, side="path", line=None, pattern=None):
    row["signals"].append({"id": f'{row["index"]}.{len(row["signals"])+1}', "kind": kind,
                           "side": side, "line": line, "pattern": pattern, "question": QUESTIONS[kind]})


def inventory(records):
    rows = []
    for index, record in enumerate(records, 1):
        row = dict(record, index=index, signals=[])
        rows.append(row)
        if record["status"] in ("deleted", "renamed"):
            signal(row, record["status"])
        for field in ("path", "old_path"):
            if field not in record:
                continue
            path = PurePosixPath(record[field].lower())
            name = path.name
            for kind, names in SENSITIVE.items():
                if name in names or (kind == "dependency" and
                                     (name.endswith(".lock") or name.startswith("requirements") and name.endswith(".txt"))):
                    signal(row, kind, field)
            if (path.suffix in {".tf", ".tfvars", ".hcl", ".dockerfile", ".bicep"} or
                    name in {"compose.yml", "docker-compose.yaml"} or
                    name.startswith(("dockerfile", "docker-compose.", "jenkinsfile.")) or
                    set(path.parts) & {"migrations", "migration", "alembic", ".circleci"} or
                    re.search(r"(^|/)(\.github/(workflows|actions)|db/migrate)/", str(path))):
                signal(row, "infrastructure", field)
            if name not in SENSITIVE["instructions"] and (
                    set(path.parts) & {"prompts", "prompt", ".agents", ".claude"} or "prompt" in name):
                signal(row, "instructions", field)
    return rows


def scan(row, changes, custom):
    for side, number, text in changes:
        path = row.get("old_path", row["path"]) if side == "old" else row["path"]
        ext = PurePosixPath(path).suffix.lower()
        if side == "new" and SQL.search(text):
            signal(row, "sql", side, number)
        if AUTH.search(text):
            signal(row, "auth", side, number)
        if CACHE.search(text):
            signal(row, "cache", side, number)
        if side == "old":
            js = ext in {".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs"}
            if ((js or ext in {".py", ".rs", ".go"}) and FUNCTION.match(text)) or (js and METHOD.match(text)):
                signal(row, "signature", side, number)
            if ext in CONFIG and re.match(r"""^\s*["']?[\w.-]+["']?\s*[:=]""", text):
                signal(row, "default", side, number)
        for index, literal in custom:
            if literal in text:
                signal(row, "custom", side, number, index)
