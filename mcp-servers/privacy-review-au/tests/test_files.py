"""Files sent by a client instead of read from disk: the same review, nothing kept, and a plain account of what wasn't read."""

import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from privacy_review_au import server
from privacy_review_au.scan.files import MAX_BYTES, from_contents, walk
from privacy_review_au.server import ProjectFile, ToolError

FIX = Path(__file__).parent / "fixtures"


def sent(root: Path) -> list[ProjectFile]:
    """Every file under root, in no helpful order, as a client would send them."""
    found = [p for p in root.rglob("*") if p.is_file()]
    return [ProjectFile(path=p.relative_to(root).as_posix(), content=p.read_text(encoding="utf-8")) for p in reversed(sorted(found))]


def checkout(root: Path) -> Path:
    """Make root a git checkout, which lists its files in the same order as sent files. A plain folder lists each folder's
    own files first, which changes which match is quoted as evidence."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


@pytest.mark.parametrize("repo", ["bad", "clean"])
def test_sending_files_gives_the_same_review_as_reading_them(repo, tmp_path):
    root = checkout(Path(shutil.copytree(FIX / repo, tmp_path / "project")))
    name = {"project_name": "Portal"}
    assert server.review_project(files=sent(root), **name) == server.review_project(path=str(root), **name)
    assert server.threshold_assessment(files=sent(root), **name) == server.threshold_assessment(path=str(root), **name)
    read, given = server.scan_repository(path=str(root)), server.scan_repository(files=sent(root))
    assert given["findings"] == read["findings"] and given["coverage"] == read["coverage"] and given["files_scanned"]
    assert bool(given["findings"]) or repo == "clean"


def test_a_finding_from_sent_files_can_be_interrogated():
    files = sent(FIX / "bad")
    top = server.review_project(files=files)["findings"][0]
    assert server.interrogate(top["id"], files=files) == server.interrogate(top["id"], path=str(FIX / "bad"))


def test_the_filters_match_a_folder_on_disk(tmp_path):
    files = {"src/a.py": "x = 1\n", "node_modules/b.js": "b\n", "docs/plan.md": "# Plan\n", "skip/c.py": "c\n", "photo.png": "not text",
             "big.sql": "-" * (MAX_BYTES + 1), "app.min.js": "m\n", "out.py": "# privacy-review: ignore-file\n", "design.pdf": "%PDF",
             "Dockerfile": "FROM x\n", "people.xlsx": "PK"}
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8", newline="")
    on_disk = walk(checkout(tmp_path), extra_excludes=["skip"])
    given = from_contents(list(files.items()), extra_excludes=["skip"])
    assert [(f.rel, f.text) for f in given.files] == [(f.rel, f.text) for f in on_disk.files] != []
    assert replace(given, files=[]) == replace(on_disk, files=[], gitignore_honoured=False)
    assert given.skipped_large == ["big.sql"] and given.unread_documents == ["design.pdf"]


def test_a_name_without_content_is_an_open_question():
    files = [ProjectFile(path="app.py", content="x = 1\n"), ProjectFile(path="settings.py"), ProjectFile(path="plan.pdf")]
    r = server.review_project(files=files)
    assert r["coverage"]["names_sent_without_content"] == ["settings.py"] and r["coverage"]["unread_documents"] == ["plan.pdf"]
    assert {"content-not-sent", "unread-documents"} <= {g["id"] for g in r["gaps"]}
    assert "content-not-sent" not in {g["id"] for g in server.review_project(files=files[:1])["gaps"]}


def test_no_files_is_not_a_clean_review():
    r = server.review_project(files=[])
    assert not r["coverage"]["code_examined"] and "no-code" in {g["id"] for g in r["gaps"]}


@pytest.mark.parametrize("path", ["/etc/passwd", "../other/a.py", "a/../../b.py", "C:\\x\\a.py", "", "a//b.py"])
def test_paths_outside_the_project_are_refused(path):
    with pytest.raises(ToolError, match="not a path inside the project"):
        server.review_project(files=[ProjectFile(path=path, content="x")])


def test_path_or_files_but_not_both():
    bad = str(FIX / "bad")
    for tool in (server.review_project, server.scan_repository, server.threshold_assessment):
        with pytest.raises(ToolError, match="either path"):
            tool(path=bad, files=sent(FIX / "bad"))
    with pytest.raises(ToolError, match="either path"):
        server.scan_repository()
    with pytest.raises(ToolError, match="twice"):
        server.review_project(files=[ProjectFile(path="a.py", content="1"), ProjectFile(path="./a.py", content="2")])
