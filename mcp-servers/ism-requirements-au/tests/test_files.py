"""Files sent by a client instead of read from disk: the same review, nothing kept, and a plain account of what wasn't read."""

import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from ism_requirements_au import review, server
from ism_requirements_au.scan.files import MAX_BYTES, from_contents, walk
from ism_requirements_au.server import ProjectFile, ToolError

WHO = {"entity_type": "non_corporate_commonwealth", "phase": "assess"}


def sent(root: Path) -> list[ProjectFile]:
    """Every file under root, in no helpful order, as a client would send them."""
    found = [p for p in root.rglob("*") if p.is_file()]
    return [ProjectFile(path=p.relative_to(root).as_posix(), content=p.read_text(encoding="utf-8")) for p in reversed(sorted(found))]


def checkout(root: Path) -> Path:
    """Make root a git checkout, which lists its files in the same order as sent files. A plain folder lists each folder's
    own files first, which changes which match is quoted as evidence."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return root


@pytest.mark.parametrize("repo", ["bad_repo", "clean_repo"])
def test_sending_files_gives_the_same_review_as_reading_them(repo, request, tmp_path):
    source = request.getfixturevalue(repo)
    root = checkout(Path(shutil.copytree(source, tmp_path / "project")))
    read = server.review_project(path=str(root), detail="full", **WHO)
    given = server.review_project(files=sent(source), detail="full", **WHO)
    read["coverage"].pop("gitignore_honoured"), given["coverage"].pop("gitignore_honoured")
    assert given == read and given["coverage"]["files_scanned"]
    assert server.authorisation_readiness(files=sent(source), **WHO) == server.authorisation_readiness(path=str(root), **WHO)


def test_the_filters_match_a_folder_on_disk(tmp_path):
    files = {"src/a.py": "x = 1\n", "node_modules/b.js": "b\n", "docs/plan.md": "# Plan\n", "skip/c.py": "c\n", "photo.png": "not text",
             "big.sql": "-" * (MAX_BYTES + 1), "app.min.js": "m\n", "out.py": "# ism-review: ignore-file\n", "design.pdf": "%PDF", "Dockerfile": "FROM x\n"}
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8", newline="")
    on_disk = walk(checkout(tmp_path), extra_excludes=["skip"])
    assert from_contents(list(files.items()), extra_excludes=["skip"]) == replace(on_disk, gitignore_honoured=False)
    assert [f.rel for f in on_disk.files] == ["Dockerfile", "docs/plan.md", "src/a.py"]


def test_sent_findings_are_not_kept(bad_repo):
    before = dict(review._RUNS)
    r = server.review_project(files=sent(bad_repo), **WHO)
    assert review._RUNS == before
    review._RUNS.clear()
    top = r["findings"]["blocker"][0]
    with pytest.raises(ToolError, match="not kept"):
        server.interrogate(top["id"])
    assert server.interrogate(top["rule"]), "the rule still explains the finding"
    assert "not kept" in r["next"]
    with pytest.raises(ToolError, match="path only"):
        server.review_project(files=sent(bad_repo), since=r["run_id"], **WHO)


def test_a_name_without_content_is_reported_as_not_read():
    files = [ProjectFile(path="app.py", content="x = 1\n"), ProjectFile(path="settings.py"), ProjectFile(path="plan.pdf")]
    full = server.review_project(files=files, detail="full", **WHO)["coverage"]
    assert full["files_scanned"] == 1 and full["names_sent_without_content"] == ["settings.py"] and full["unread_documents"] == ["plan.pdf"]
    assert server.review_project(files=files, **WHO)["coverage"]["names_sent_without_content"] == 1
    assert "names_sent_without_content" not in server.review_project(files=files[:1], **WHO)["coverage"]


def test_a_plan_sent_by_name_only_is_found_but_unread():
    def plan(name, content=None):
        r = server.review_project(files=[ProjectFile(path="app.py", content="x = 1\n"), ProjectFile(path=name, content=content)], detail="full", **WHO)
        status = next(p["status"] for p in r["readiness"]["preconditions"] if p["id"] == "PRE-SSP")
        return status, [f["message"] for f in r["findings"] if f["rule"] == "PRE-SSP"]

    status, (message,) = plan("docs/system-security-plan.md")
    assert status == "found_unread" and "only its name was sent" in message
    status, (message,) = plan("docs/system-security-plan.pdf")
    assert status == "found_unread" and "a format this server does not read" in message
    assert plan("docs/system-security-plan.md", "# System security plan\n") == ("found", [])

def test_no_files_is_not_a_clean_review():
    r = server.review_project(files=[], **WHO)
    assert r["readiness"]["ready_to_proceed_to_authorisation"] is False and r["readiness"]["not_assessed"]


@pytest.mark.parametrize("path", ["/etc/passwd", "../other/a.py", "a/../../b.py", "C:\\x\\a.py", "", "a//b.py"])
def test_paths_outside_the_project_are_refused(path):
    with pytest.raises(ToolError, match="not a path inside the project"):
        server.review_project(files=[ProjectFile(path=path, content="x")], **WHO)


def test_windows_and_dotted_paths_are_understood():
    w = from_contents([(".\\src\\a.py", "x"), ("./b.py", "y")])
    assert [f.rel for f in w.files] == ["b.py", "src/a.py"]


def test_path_or_files_but_not_both_or_neither(bad_repo):
    for kw in ({}, {"path": str(bad_repo), "files": sent(bad_repo)}):
        with pytest.raises(ToolError, match="either path"):
            server.review_project(**kw, **WHO)
    with pytest.raises(ToolError, match="twice"):
        server.review_project(files=[ProjectFile(path="a.py", content="1"), ProjectFile(path="./a.py", content="2")], **WHO)
