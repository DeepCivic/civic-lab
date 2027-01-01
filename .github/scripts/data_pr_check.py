"""The data pull request check (data-pr.yml). Standard library only; reads the checked-out merge commit.

Every pull request:
  - each mcp-servers/*/src/*/data/manifest.json names a file beside it whose sha256 is the one it records. A
    generated snapshot changed by hand, or a manifest out of step with its file, fails.

A data pull request: one opened by a bot account other than Dependabot (the data-bot app), or on a `data/` branch:
  - it changes only mcp-servers/<server>/src/<package>/data/<name>.json files, and deletes or renames none. A
    data-bot that can push branches can still only propose data;
  - the one exception: the NOTICE of a server whose data it changes, where every changed line is an attribution
    the data carries (the Federal Register of Legislation's "Sourced from ... at <date>", a register count, the
    ISM and OSCAL release a file ships). A
    refresh changes those facts, so the attribution changes with it; any other line of a NOTICE is a person's;
  - no changed file, and not its title or body, carries a local machine path or the shape of a credential. These
    are never legitimately in a snapshot.

Usage: data_pr_check.py   (environment: PR_AUTHOR, PR_AUTHOR_TYPE, PR_HEAD_REF, PR_TITLE, PR_BODY; HEAD the merge
commit, HEAD^1 the base)
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

DATA_FILE = re.compile(r"^mcp-servers/[a-z0-9-]+/src/[a-z0-9_]+/data/[a-z0-9_-]+\.json$")
NOTICE_FILE = re.compile(r"^(mcp-servers/[a-z0-9-]+)/NOTICE$")
ATTRIBUTION = re.compile(r"Sourced from the Federal Register of Legislation at \d{1,2} [A-Z][a-z]+ \d{4}"
                         r"|OAIC register metadata for \d+ privacy determinations"
                         r"|Information Security Manual \([A-Z][a-z]+ \d{4}\), as the OSCAL catalog and baseline profiles$"
                         r"|^\s*v\d{4}\.\d{2}\.\d+ published by the Australian Signals Directorate \(")
LOCAL_PATH = re.compile(r"/run/media/|/home/[a-z]|/Users/[A-Za-z]|[A-Z]:\\\\Users")
CREDENTIAL = re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{20,}|"
                        r"gsk_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b|-----BEGIN [A-Z ]*PRIVATE KEY-----")


def changed(root: Path) -> list[tuple[str, str]]:
    """(status, path) for each file the pull request changes: the merge commit against the base it merges into."""
    out = subprocess.run(["git", "-C", str(root), "diff", "--name-status", "--no-renames", "HEAD^1", "HEAD"],
                         capture_output=True, text=True, check=True).stdout
    return [(line.split("\t", 1)[0], line.split("\t", 1)[1]) for line in out.splitlines() if line]


def manifests(root: Path) -> list[str]:
    problems = []
    for m in sorted(root.glob("mcp-servers/*/src/*/data/manifest.json")):
        rel = m.relative_to(root)
        try:
            man = json.loads(m.read_text(encoding="utf-8"))
            f = m.parent / man["file"]
            if f.parent != m.parent or not f.is_file():
                problems.append(f"{rel}: names {man['file']!r}, which is not a file beside it")
            elif hashlib.sha256(f.read_bytes()).hexdigest() != man["sha256"]:
                problems.append(f"{rel}: {man['file']} does not match its recorded sha256")
        except (ValueError, KeyError, TypeError) as e:
            problems.append(f"{rel}: unreadable ({e})")
    return problems


def notice_lines_changed(root: Path, path: str) -> list[str]:
    """The lines a pull request removes from or adds to `path`, without their +/- marks."""
    out = subprocess.run(["git", "-C", str(root), "diff", "-U0", "--no-color", "HEAD^1", "HEAD", "--", path],
                         capture_output=True, text=True, check=True).stdout
    # The two file headers come before the first hunk. Skipping "+++" and "---" anywhere would hide a line that itself
    # starts with "++" or "--".
    _, _, hunks = out.partition("\n@@")
    return [l[1:] for l in hunks.splitlines() if l[:1] in ("+", "-")]


def is_data_pr(env: dict) -> bool:
    bot = env.get("PR_AUTHOR_TYPE") == "Bot" and env.get("PR_AUTHOR") != "dependabot[bot]"
    return bot or env.get("PR_HEAD_REF", "").startswith("data/")


def data_pr(root: Path, files: list[tuple[str, str]], env: dict) -> list[str]:
    problems = []
    if not files:
        problems.append("a data pull request that changes nothing")
    servers = {p.split("/src/", 1)[0] for _, p in files if DATA_FILE.match(p)}
    for status, path in files:
        if (n := NOTICE_FILE.match(path)) and status == "M":
            if n.group(1) not in servers:
                problems.append(f"{path}: a data pull request may change a NOTICE only beside its server's data")
            elif bad := [l for l in notice_lines_changed(root, path) if l.strip() and not ATTRIBUTION.search(l)]:
                problems.append(f"{path}: a data pull request may change only its attribution lines; "
                                f"{len(bad)} other line(s) changed")
        elif status != "M" and status != "A":
            problems.append(f"{path}: a data pull request may add or replace data files, not {status!r} them")
        elif not DATA_FILE.match(path):
            problems.append(f"{path}: a data pull request may change only mcp-servers/<server>/src/<package>/data/<name>.json")
    texts = {"title": env.get("PR_TITLE", ""), "body": env.get("PR_BODY", "")}
    texts |= {path: (root / path).read_text(encoding="utf-8", errors="replace")
              for status, path in files if status in ("M", "A") and (root / path).is_file()}
    for where, text in texts.items():
        for name, rx in (("a local path", LOCAL_PATH), ("a credential", CREDENTIAL)):
            # The count and the line, never the match: this log is public, and the match may be a live key.
            lines = sorted({text.count("\n", 0, m.start()) + 1 for m in rx.finditer(text)})
            if lines:
                problems.append(f"{where}: carries {name} (line {', '.join(map(str, lines[:5]))})")
    return problems


def main() -> int:
    root, env = Path.cwd(), dict(os.environ)
    problems = manifests(root)
    if is_data_pr(env):
        files = changed(root)
        print(f"data pull request ({env.get('PR_AUTHOR')}, {env.get('PR_HEAD_REF')}): {len(files)} file(s) changed")
        problems += data_pr(root, files, env)
    else:
        print("not a data pull request: only the manifests are checked")
    for p in problems:
        print(f"::error title=data-pr::{p}")
    print("data-pr: fail" if problems else "data-pr: pass")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
