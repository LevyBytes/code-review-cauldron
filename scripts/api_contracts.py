"""Find the external calls a change makes, split saved documentation into sections, and check that
every external call has a verdict citing a section of saved documentation that names it.

No platform or library behavior is taken on trust. The planner lists each name the changed lines
call that the reviewed repository does not define. Before the review counts as complete, each name
needs a verdict in the report:

- "conforms" or "finding", citing a saved source file in the research store and a section id that
  section_list() gives for it; the section text must contain the name as a whole word;
- "internal", citing the path and line of the definition the inventory missed; that line must
  define the name.

Uses no network and runs only the planner's read-only Git, through its allowlist.
"""
from __future__ import annotations

import html
import html.parser
import keyword
import re
from functools import lru_cache
from pathlib import Path

CALL = re.compile(r"(?<![\w$.])(?:[A-Za-z_$][\w$]*(?:\.|::|->))*([A-Za-z_$][\w$]*)\s*\(")
CMDLET = re.compile(r"(?<![\w-])([A-Z][a-z]+-[A-Z][A-Za-z]+)(?![\w-])")
POWERSHELL = (".ps1", ".psm1", ".psd1")
HASH_COMMENTS = (".py", ".pyw", ".sh", ".bash", ".zsh", ".rb", ".pl", ".r", ".R", ".yml", ".yaml", ".toml",
                 ".cmake", ".mk", ".nu", *POWERSHELL)
STRING = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\\n])*\'')
KEYWORDS = frozenset("""
if elif else for foreach while do switch case when match return yield await async throw throws try catch
finally with using lock fixed checked unchecked sizeof alignof typeof instanceof decltype noexcept
static_assert _Static_assert _Generic defined new delete operator template typename function def fn func
lambda assert and or not in is super this self base param begin process end until unless loop
__attribute__ __declspec __has_include __typeof__ elseif
""".split())
# A language's own keywords, only in its files: Python's raise is a C library call, Rust's let (a, b) = ...
# and match (x, y) are not calls.
LANGUAGE_KEYWORDS = {
    (".py", ".pyw"): frozenset(keyword.kwlist),
    (".rs",): frozenset("""
as break const continue crate else enum extern false fn for if impl in let loop match mod move mut pub ref
return self Self static struct super trait true type unsafe use where while async await dyn
""".split()),
}
DEFINE_WORDS = (r"def|function|func|fn|sub|class|struct|enum|union|interface|trait|type|typedef|macro|module|"
                r"record|object|Function|Filter|proc|let|const|var|val|namespace|impl|protocol|extension")
METHOD_WORDS = r"public|private|protected|internal|static|virtual|override|async|inline|export|abstract|final"
PARAM_PREFIX = r"(?:\*{1,2}|&|\.\.\.|mut\s+)?"
CONTROL_WORDS = (r"return|yield|await|throw|raise|if|elif|else|while|for|switch|case|do|print|assert|del|not|and|or|"
                 r"in|is|goto|new|delete|echo|defer|go|unless|until|when")
SOURCE_SUFFIXES = (".html", ".htm", ".md", ".markdown", ".txt", ".rst", ".ts", ".h", ".json", ".yaml", ".yml")


def code_lines(path: str, lines: list[str]) -> list[str]:
    """Each line's code, without string literals and comments, including block comments and Python
    triple-quoted strings that span lines."""
    hashed = path.endswith(HASH_COMMENTS)
    python = path.endswith((".py", ".pyw"))
    closer, result = None, []
    for text in lines:
        if closer is not None:
            end = text.find(closer)
            if end < 0:
                result.append("")
                continue
            text, closer = text[end + len(closer):], None
        if python:
            text = re.sub(r'""".*?"""|\'\'\'.*?\'\'\'', '""', text)
            opened = re.search(r'"""|\'\'\'', text)
            if opened:
                text, closer = text[:opened.start()], opened.group(0)
        text = STRING.sub('""', text)
        text = re.sub(r"/\*.*?\*/", " ", text)
        if not hashed and "/*" in text:
            text, closer = text.split("/*", 1)[0], "*/"
        text = text.split("//", 1)[0]
        if hashed:
            text = text.split("#", 1)[0]
        result.append(text)
    return result


def calls(path: str, lines: list[str], spans) -> dict[str, list[int]]:
    """Names called on the given lines (all lines when spans is None), each with its line numbers."""
    found: dict[str, list[int]] = {}
    code_of = code_lines(path, lines)
    skip = KEYWORDS.union(*(words for suffixes, words in LANGUAGE_KEYWORDS.items() if path.endswith(suffixes)))
    numbers = range(1, len(lines) + 1) if spans is None else [n for a, b in spans for n in range(a, b + 1)]
    for number in numbers:
        if not 1 <= number <= len(lines):
            continue
        code = code_of[number - 1]
        if code.lstrip().startswith(("#include", "#import", "import ", "from ", "using ")):
            continue
        names = [m.group(1) for m in CALL.finditer(code)]
        if path.endswith(POWERSHELL):
            names += CMDLET.findall(code)
        for name in names:
            if name in skip or len(name) < 2:
                continue
            spots = found.setdefault(name, [])
            if number not in spots:
                spots.append(number)
    return found


@lru_cache(maxsize=4096)
def definition(name: str) -> re.Pattern[str]:
    n = re.escape(name)
    forms = [
        rf"\b(?:{DEFINE_WORDS})\s+(?:[\w:.]*[.:])?{n}\b",
        rf"\bfunc\s*\([^)]*\)\s*{n}\s*[\[(]",
        rf"#\s*define\s+{n}\b",
        rf"^(?!(?:{CONTROL_WORDS})\b)[A-Za-z_][^;=(]*[\s*&:]{n}\s*\([^;]*$",
        # A function parameter: def run(callback), function f(a, cb), (cb) => ..., fn f(cb: F).
        # Only the parameter's own name binds it: it opens the list or follows a comma, and is followed by
        # a separator, a default, an annotation or a type, never a name used in a default or annotation.
        rf"\b(?:def|function|func|fn|sub)\b[^(]*\((?:[^()]*,)?\s*{PARAM_PREFIX}{n}\s*(?=[,)=:]|\s+[\w\[*.&])",
        rf"\((?:[^()]*,)?\s*{PARAM_PREFIX}{n}\s*(?=[,)=:])[^()]*\)\s*=>",
        rf"\blambda\b(?:[^:]*,)?\s*{PARAM_PREFIX}{n}\s*(?=[,:=])",
        # A name bound by an import from this repository: a relative Python import or a ./ or ../ module.
        rf"^\s*from\s+\.[\w.]*\s+import\s+.*(?<![\w$.]){n}(?![\w$])",
        rf"^\s*import\s+.*(?<![\w$.]){n}(?![\w$]).*\bfrom\s+[\"']\.\.?/",
        rf"^\s*(?:const|let|var)\s*\{{[^}}]*(?<![\w$.]){n}(?![\w$])[^}}]*\}}\s*=\s*require\(\s*[\"']\.\.?/",
        rf"^\s+(?:(?:{METHOD_WORDS})\s+)+[^;=(]*\b{n}\s*\(",
        rf"^\s*(?:async\s+)?{n}\s*\([^)]*\)\s*\{{",
        rf"\btypedef\b.*\b{n}\s*;",
        rf"\btypedef\b.*\(\s*\*\s*{n}\s*\)",
        rf"^\s*(?:export\s+)?{n}\s*[:=]\s*(?:async\b|function\b|\(|lambda\b)",
        rf"^{n}\s*=",
    ]
    return re.compile("|".join(f"(?:{f})" for f in forms))


def defines(line: str, name: str) -> bool:
    return bool(definition(name).search(line))


def defined(repo: Path, snapshot, names, texts: dict[str, list[str]], git, tracked: bool,
            excludes=(), blocked=lambda path: False) -> set[str]:
    """The names some line in the repository defines: the planned files' own text, then the rest of
    the snapshot (HEAD for a workspace review) through a read-only git grep of committed blobs, so
    no working file is opened outside the planner's checked reader. Git never reads a path
    matching an excludes glob, such as a secret path, and rows from a blocked path are dropped."""
    result = {name for name in names for lines in texts.values() for line in lines if defines(line, name)}
    rest = sorted(set(names) - result)
    if not tracked:
        return result
    if not snapshot:
        try:
            snapshot = git(repo, "rev-parse", "--verify", "--quiet", "HEAD^{commit}").decode().strip()
        except Exception:  # noqa: BLE001 - a repository without commits has nothing else to search
            return result
    for start in range(0, len(rest), 150):
        chunk = rest[start:start + 150]
        args = ["grep", "-z", "-n", "-I", "-w", "-F", "--no-color", "--no-column"]
        for name in chunk:
            args += ["-e", name]
        args.append(snapshot)
        args += ["--", *(f":(exclude,glob,icase){glob}" for glob in excludes)]
        output = git(repo, *args).decode("utf-8", "replace")
        for row in output.split("\n"):
            parts = row.split("\0")
            if len(parts) < 3:
                continue
            path, text = parts[0].split(":", 1)[1] if snapshot else parts[0], parts[2]
            if blocked(path):
                continue
            for name in chunk:
                if name not in result and name in text and defines(text, name):
                    result.add(name)
    return result


def inventory(items: list[dict], texts: dict[str, list[str]], tree: bool, repo: Path, snapshot, git,
              tracked: bool, excludes=(), blocked=lambda path: False) -> None:
    """Give each planned item an "apis" list: the external names its changed lines call."""
    per_item = {}
    for item in items:
        lines = texts.get(item["path"])
        if lines is None:
            continue
        per_item[item["path"]] = calls(item["path"], lines, None if tree else item.get("changed", []))
    names = {name for found in per_item.values() for name in found}
    internal = defined(repo, snapshot, names, texts, git, tracked, excludes, blocked) if names else set()
    for item in items:
        found = per_item.get(item["path"], {})
        item["apis"] = [{"symbol": name, "lines": found[name]} for name in sorted(found) if name not in internal]


class _Sections(html.parser.HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "aside", "noscript", "svg", "button", "form", "template"}
    BLOCK = {"p", "div", "li", "tr", "br", "pre", "table", "dd", "dt", "section", "blockquote"}

    def __init__(self, main_only: bool):
        super().__init__(convert_charrefs=True)
        self.main_only, self.in_main, self.skip = main_only, 0, 0
        self.sections = [{"id": "intro", "title": "", "parts": []}]
        self.heading = None

    def handle_starttag(self, tag, attrs):
        if tag == "main":
            self.in_main += 1
        if tag in self.SKIP:
            self.skip += 1
        if self.skip or (self.main_only and not self.in_main):
            return
        # A definition term with an id, such as Sphinx's <dt id="any"> for one function, opens a section
        # like a heading, so a citation names that function's entry and not the whole page.
        if re.fullmatch(r"h[1-6]", tag) or (tag == "dt" and dict(attrs).get("id")):
            self.heading = {"id": dict(attrs).get("id") or "", "title": "", "parts": [], "tag": tag}
            self.sections.append(self.heading)
        elif tag in self.BLOCK:
            self.sections[-1]["parts"].append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag == "main" and self.in_main:
            self.in_main -= 1
        if self.heading is not None and tag == self.heading["tag"]:
            self.heading = None

    def handle_data(self, data):
        if self.skip or (self.main_only and not self.in_main):
            return
        if self.heading is not None:
            self.heading["title"] += data
        else:
            self.sections[-1]["parts"].append(data)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "section"


def _finish(raw: list[dict]) -> list[dict]:
    result, seen = [], {}
    for section in raw:
        title = " ".join(section["title"].split())
        text = re.sub(r"[ \t\r\f\v]+", " ", "".join(section["parts"]))
        text = re.sub(r"\n\s*\n+", "\n", text).strip()
        if not title and not text:
            continue
        ident = section["id"] or _slug(title)
        seen[ident] = seen.get(ident, 0) + 1
        if seen[ident] > 1:
            ident = f"{ident}-{seen[ident]}"
        result.append({"id": ident, "title": title, "text": text})
    return result


def sections_from_text(data: str, suffix: str) -> list[dict]:
    """A source's sections: HTML by its headings (inside <main> when there is one), Markdown and
    reStructuredText by their heading lines, anything else as one section named "all"."""
    if suffix in (".html", ".htm"):
        parser = _Sections(main_only=bool(re.search(r"<main[\s>]", data, re.I)))
        parser.feed(data)
        parser.close()
        return _finish(parser.sections)
    raw = [{"id": "intro" if suffix in (".md", ".markdown") else "all", "title": "", "parts": []}]
    fence = False
    for line in data.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        heading = None if fence or suffix not in (".md", ".markdown") else re.match(r"#{1,6}\s+(.*?)\s*#*\s*$", line)
        if heading:
            raw.append({"id": "", "title": heading.group(1), "parts": []})
        else:
            raw[-1]["parts"].append(line + "\n")
    return _finish(raw)


def resolve_source(store: Path, source: str) -> Path:
    """A saved source file inside the store, refusing paths that leave it."""
    root = store.resolve()
    path = (root / source).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"no saved source {source!r} in the research store")
    if path.suffix.lower() == ".pdf":
        raise ValueError("a PDF is not split into sections; save an HTML or text copy of the page")
    return path


_cache: dict[tuple, list[dict]] = {}


def section_list(store: Path, source: str) -> list[dict]:
    path = resolve_source(store, source)
    stat = path.stat()
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    if key not in _cache:
        _cache[key] = sections_from_text(path.read_text(encoding="utf-8", errors="replace"), path.suffix.lower())
    return _cache[key]


def names_word(text: str, name: str) -> bool:
    return re.search(rf"(?<![\w$-]){re.escape(name)}(?![\w$-])", text) is not None


def titles_code(title: str, name: str) -> bool:
    """Whether a page title names the call as code, not as an ordinary word: the name is code-shaped (an
    underscore, a digit or a capital after its first letter, as in CreateFileW), or the title follows it
    with "(" or joins it to a qualifier with ".", "::" or "->". "Import any Linux distribution" does not
    document any(); a page whose title says only a plain word needs a summary Signals line naming it."""
    if not names_word(title, name):
        return False
    if re.search(r"[_\d]|.[A-Z]", name):
        return True
    n = re.escape(name)
    return re.search(rf"(?<![\w$-]){n}\s*\(|(?:\.|::|->){n}(?![\w$-])", title) is not None


def saved_sources(store: Path):
    """Every saved source file in the store that section_list() can read."""
    for path in sorted(store.rglob("*")):
        if path.is_file() and not path.name.startswith("SUMMARY_") and path.suffix.lower() in SOURCE_SUFFIXES \
                and not path.name.endswith(".documentation.json"):
            yield path


TITLE = re.compile(r"<title[^>]*>(.*?)</title>|<h1[^>]*>(.*?)</h1>", re.I | re.S)


def page_title(path: Path, data: str | None = None) -> str:
    """A saved source's own title: the HTML title or first h1, or a Markdown file's first heading."""
    if data is None:
        data = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in (".html", ".htm"):
        match = TITLE.search(data)
        return html.unescape(re.sub(r"<[^>]+>", " ", match.group(1) or match.group(2))) if match else ""
    match = re.search(r"^#{1,6}\s+(.*)$", data, re.M)
    return match.group(1) if match else ""


def signals(folder: Path) -> list[str]:
    """The names a folder's SUMMARY files list on their Signals line."""
    names = []
    for summary in sorted(folder.glob("SUMMARY_*.md")):
        for line in summary.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("Signals:"):
                names += [n.strip().strip("`") for n in line[len("Signals:"):].split(",") if n.strip()]
    return names


def about(store: Path, source: str, name: str) -> bool:
    """Whether a saved source documents the name: it is under documentation/, and its title names it as
    code or a SUMMARY Signals line in its folder names it."""
    try:
        path = resolve_source(store, source)
    except (OSError, ValueError):
        return False
    if not path.is_relative_to((store / "documentation").resolve()):
        return False
    return titles_code(page_title(path), name) or name in signals(path.parent)


def resolve(names: list[str], store: Path) -> dict:
    """For each name, the sections of saved documentation pages about it (a title naming it as code, or
    a summary Signals line) that name it, and the names no saved page documents yet."""
    root = store.resolve()
    found: dict[str, list[dict]] = {name: [] for name in names}
    docs = root / "documentation"
    if docs.is_dir():
        for path in saved_sources(docs):
            try:
                data = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            title, listed = page_title(path, data), None
            for name in names:
                if name not in data or len(found[name]) >= 5:
                    continue
                if listed is None:
                    listed = signals(path.parent)
                if not (titles_code(title, name) or name in listed):
                    continue
                rel = path.relative_to(root).as_posix()
                for section in section_list(root, rel):
                    if len(found[name]) < 5 and names_word(section["title"] + " " + section["text"], name):
                        found[name].append({"source": rel, "section": section["id"], "title": section["title"]})
    return {"resolved": {n: v for n, v in found.items() if v},
            "unresolved": sorted(n for n, v in found.items() if not v)}


def check(plan: dict, report: dict, store, read_line, add) -> None:
    """Add a problem for each planned external call a reviewed file leaves without a valid verdict.
    read_line(path, number) gives that line of the reviewed snapshot, or None."""
    apis = {(item["path"], item["status"]): item.get("apis", []) for item in plan.get("files", [])}
    if not any(apis.values()):
        return
    import review_plan
    warned = False
    for entry in report.get("files", []):
        status = entry.get("status")
        key = (entry.get("path"), review_plan.STATUS.get(status, status))
        if entry.get("state") != "reviewed" or not apis.get(key):
            continue
        notes = entry.get("apis") if isinstance(entry.get("apis"), dict) else {}
        for api in apis[key]:
            name, label = api["symbol"], f"{key[0]}: {api['symbol']}"
            verdict = notes.get(name)
            if not isinstance(verdict, dict) or not str(verdict.get("note", "")).strip():
                add("unchecked_api", f"{label} has no verdict with a note")
                continue
            kind = verdict.get("verdict")
            if kind == "internal":
                where = str(verdict.get("defined_at", ""))
                path, _, number = where.rpartition(":")
                line = read_line(path, int(number)) if number.isdigit() else None
                if line is None or not defines(line, name):
                    add("bad_api_definition", f"{label}: defined_at {where!r} is not a line that defines it")
                continue
            if kind not in ("conforms", "finding"):
                add("bad_api_verdict", f"{label}: verdict must be conforms, finding or internal, not {kind!r}")
                continue
            if store is None:
                if not warned:
                    add("no_research_store", "set RESEARCH or pass the research store to check cited sections")
                    warned = True
                continue
            try:
                sections = {s["id"]: s for s in section_list(store, str(verdict.get("source", "")))}
            except (OSError, ValueError) as error:
                add("bad_api_source", f"{label}: {error}")
                continue
            if not about(store, str(verdict.get("source")), name):
                add("source_not_about_api", f"{label}: {verdict.get('source')} is not a documentation page whose "
                    "title or summary Signals line names it")
                continue
            section = sections.get(verdict.get("section"))
            if section is None:
                add("bad_api_source", f"{label}: section {verdict.get('section')!r} is not in {verdict.get('source')}")
            elif not names_word(section["text"] + " " + section["title"], name):
                add("api_not_in_section", f"{label}: section {section['id']} of {verdict.get('source')} does not name it")
