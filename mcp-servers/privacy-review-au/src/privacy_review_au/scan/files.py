"""Walk a repository or deployment directory and yield scannable text files.

Noise control lives here, before any detector runs:
- inside a git work tree, only files git would track are read (``.gitignore`` is honoured);
- build output, dependency and cache directories are skipped even when committed;
- minified or generated bundles are skipped (they repeat source that is scanned elsewhere);
- when the allowed directories are set, a link that leads outside them is listed and not read;
- a file containing the marker ``privacy-review: ignore-file`` is skipped, and a finding on a
  line containing ``privacy-review: ignore`` is suppressed (see detectors).
"""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path, PurePath, PurePosixPath

from ..roots import allowed_roots, is_within

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env", "__pycache__", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", "dist", "build", ".next", ".nuxt", ".svelte-kit", "target", "vendor", ".terraform", ".tox",
    "coverage", ".idea", ".vscode", "bower_components", ".gradle", "Pods", ".cache",
    # build and deploy output
    ".vercel", ".output", "out", ".netlify", ".turbo", ".parcel-cache", ".serverless", ".aws-sam", ".expo",
    ".angular", ".docusaurus", "storybook-static", "site-packages", "_build", ".wrangler", ".firebase", "cdk.out",
}
TEXT_EXT = {
    ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html", ".htm", ".php", ".rb",
    ".go", ".java", ".kt", ".kts", ".swift", ".m", ".cs", ".rs", ".scala", ".sql", ".prisma", ".graphql", ".gql",
    ".tf", ".tfvars", ".hcl", ".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".conf", ".properties",
    ".xml", ".plist", ".gradle", ".md", ".mdx", ".txt", ".rst", ".adoc", ".csv", ".ipynb", ".sh", ".bash", ".ps1", ".liquid",
    ".hbs", ".handlebars", ".ejs", ".njk", ".jinja", ".j2", ".twig", ".erb", ".mustache", ".dockerfile", ".env", ".mjml",
}
NAMED = {"dockerfile", "makefile", "procfile", ".env", "gemfile", "podfile", "jenkinsfile"}
# Documents the scanner cannot read as text. They are listed (not parsed) so a review can say they were not examined;
# the agent can read them and submit what they say as observations.
UNREAD_DOC_EXT = {".pdf", ".docx", ".doc", ".odt", ".rtf", ".pptx", ".ppt", ".odp", ".xlsx", ".xls", ".vsdx", ".pages", ".key"}
DUMP_EXT = {".sql", ".csv", ".parquet", ".dump", ".bak", ".sqlite", ".db", ".jsonl", ".xlsx"}
GENERATED_SUFFIXES = (".min.js", ".min.css", ".bundle.js", ".chunk.js", ".map", "-lock.json", ".lock")
MAX_BYTES = 1_000_000
IGNORE_FILE = "privacy-review: ignore-file"


@dataclass
class SourceFile:
    path: PurePath  # only its name is used once the text is read
    rel: str
    text: str

    @property
    def lower_rel(self) -> str:
        return self.rel.lower()

    @property
    def is_test(self) -> bool:
        r = "/" + self.lower_rel
        return any(t in r for t in ("/test", "/tests/", "/spec/", "/__tests__/", "/fixtures/", "/mocks/", "_test.",
                                     ".test.", ".spec.", "/testdata/", "/e2e/", "/cypress/"))

    @property
    def is_fixture(self) -> bool:
        r = "/" + self.lower_rel
        return any(t in r for t in ("/fixtures/", "/fixture/", "/seed", "/seeds/", "/testdata/", "/sample", "/mock",
                                     "/demo", "/factories/", "faker"))

    @property
    def is_prose(self) -> bool:
        return self.path.suffix.lower() in {".md", ".mdx", ".txt", ".rst", ".adoc"}

    @property
    def is_doc(self) -> bool:
        return self.path.suffix.lower() in {".md", ".mdx", ".txt", ".rst", ".adoc", ".html", ".htm"}


@dataclass
class WalkResult:
    files: list[SourceFile]
    skipped_large: list[str]
    binary_dumps: list[str]
    total_seen: int
    truncated: bool
    gitignore_honoured: bool = False
    skipped_generated: list[str] = field(default_factory=list)
    ignored_by_marker: list[str] = field(default_factory=list)
    unread_documents: list[str] = field(default_factory=list)
    outside_roots: list[str] = field(default_factory=list)  # links to somewhere the server may not read
    without_content: list[str] = field(default_factory=list)  # sent by name only, so not read


def _looks_generated(name: str, text: str) -> bool:
    if name.endswith(GENERATED_SUFFIXES):
        return True
    if len(text) < 5000:
        return False
    lines = text.count("\n") + 1
    return len(text) / lines > 400  # minified: very long average line


def _git_listing(root: Path) -> list[str] | None:
    """Files git would track under root (tracked plus untracked-not-ignored), or None if not a git tree."""
    try:
        # core.fsmonitor names a program that git runs. The scanned directory's own .git/config can set it, so without
        # this a scan would run whatever that directory chose.
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"],
                           capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return sorted(p for p in r.stdout.decode("utf-8", "replace").split("\0") if p)


def _os_listing(root: Path) -> list[str]:
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.endswith(".egg-info"))
        for name in sorted(filenames):
            out.append((Path(dirpath) / name).relative_to(root).as_posix())
    return out


def _passed_over(rel: str, excludes: list[str]) -> bool:
    return (any(p in SKIP_DIRS or p.endswith(".egg-info") for p in rel.split("/")[:-1])
            or any(rel == e or rel.startswith(e + "/") for e in excludes))


def _take(res: WalkResult, p: PurePath, rel: str, size: Callable[[], int], read: Callable[[], str | None]) -> None:
    """Decide what one file counts as. A folder on disk and contents sent by a client both come through here, so the same
    files give the same review either way."""
    name = p.name.lower()
    ext = p.suffix.lower()
    if ext in UNREAD_DOC_EXT and ext not in DUMP_EXT:
        res.unread_documents.append(rel)
        return
    if ext in DUMP_EXT - TEXT_EXT:
        res.binary_dumps.append(rel)
        return
    if ext not in TEXT_EXT and name not in NAMED and not name.startswith(".env"):
        return
    try:
        if size() > MAX_BYTES:
            res.skipped_large.append(rel)
            if ext in DUMP_EXT:
                res.binary_dumps.append(rel)
            return
        text = read()
    except OSError:
        return
    if text is None:
        res.without_content.append(rel)
        return
    if _looks_generated(name, text):
        res.skipped_generated.append(rel)
        return
    if IGNORE_FILE in text:
        res.ignored_by_marker.append(rel)
        return
    res.files.append(SourceFile(p, rel, text))


def _relative(path: str) -> str:
    rel = path.strip().replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    if not rel or re.match(r"/|[A-Za-z]:", rel) or any(p in ("", ".", "..") for p in rel.split("/")):
        raise ValueError(f"{path!r} is not a path inside the project. Use the path relative to the project folder, such as src/app.py")
    return rel


def from_contents(sent: list[tuple[str, str | None]], max_files: int = 20000, extra_excludes: list[str] | None = None) -> WalkResult:
    """The same result as walk, from file contents held in memory. Nothing is written to disk or kept."""
    contents: dict[str, str | None] = {}
    for path, text in sent:
        rel = _relative(path)
        if rel in contents:
            raise ValueError(f"{rel!r} was sent twice")
        contents[rel] = text
    excludes = [e.strip("/") for e in (extra_excludes or [])]
    res = WalkResult([], [], [], 0, False)
    for rel in sorted(contents):
        if _passed_over(rel, excludes):
            continue
        res.total_seen += 1
        text = contents[rel]
        _take(res, PurePosixPath(rel), rel, lambda t=text: len((t or "").encode("utf-8", "replace")), lambda t=text: t)
        if len(res.files) >= max_files:
            res.truncated = True
            break
    return res


def walk(root: Path, max_files: int = 20000, extra_excludes: list[str] | None = None, use_git: bool = True) -> WalkResult:
    root = root.resolve()
    # A link that stays in the scanned directory is always fine, so a command-line run on a directory outside the
    # configured roots still works.
    roots = allowed_roots()
    readable = [root, *roots]
    excludes = [e.strip("/") for e in (extra_excludes or [])]
    listing = _git_listing(root) if use_git else None
    res = WalkResult([], [], [], 0, False, gitignore_honoured=listing is not None)
    for rel in listing if listing is not None else _os_listing(root):
        if _passed_over(rel, excludes):
            continue
        p = root / rel
        res.total_seen += 1
        if roots and not is_within(p.resolve(), readable):
            res.outside_roots.append(rel)
            continue
        _take(res, p, rel, lambda p=p: p.stat().st_size, lambda p=p: p.read_text(encoding="utf-8", errors="replace"))
        if len(res.files) >= max_files:
            res.truncated = True
            break
    return res
