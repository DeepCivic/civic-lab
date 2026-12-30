"""What a scan may touch: files inside the allowed directories, wherever a link inside them points, and no programs."""

import os
import subprocess

import pytest

from ism_requirements_au import roots
from ism_requirements_au.scan.files import walk

SECRET = "outside-the-root"


def _link(at, to, directory=False):
    try:
        os.symlink(to, at, target_is_directory=directory)
    except (OSError, NotImplementedError):
        pytest.skip("this account may not create links")


@pytest.fixture
def project(tmp_path, monkeypatch):
    """An allowed directory holding a project and shared files, and a file next to it that is out of bounds."""
    p = tmp_path / "allowed" / "project"
    p.mkdir(parents=True)
    (p / "real.py").write_text("inside = 1\n", encoding="utf-8")
    (tmp_path / "allowed" / "shared.py").write_text("shared = 1\n", encoding="utf-8")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "secret.py").write_text(f"x = '{SECRET}'\n", encoding="utf-8")
    monkeypatch.setenv(roots.ROOTS_ENV, str(tmp_path / "allowed"))
    return p


@pytest.mark.parametrize("use_git", [True, False])
def test_a_link_out_of_the_allowed_directories_is_listed_and_not_read(project, tmp_path, use_git):
    _link(project / "leak.py", tmp_path / "outside" / "secret.py")
    _link(project / "report.pdf", tmp_path / "outside" / "report.pdf")
    if use_git:
        subprocess.run(["git", "init", "-q", str(project)], check=True)
    w = walk(project, use_git=use_git)
    assert w.gitignore_honoured is use_git
    assert [f.rel for f in w.files] == ["real.py"] and not any(SECRET in f.text for f in w.files)
    assert w.outside_roots == ["leak.py", "report.pdf"] and w.unread_documents == []


def test_a_tracked_file_whose_directory_became_a_link_is_not_read(project, tmp_path):
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    (project / "lib").mkdir()
    (project / "lib" / "secret.py").write_text("y = 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(project), "add", "lib"], check=True)
    (project / "lib" / "secret.py").unlink()
    (project / "lib").rmdir()
    _link(project / "lib", tmp_path / "outside", directory=True)
    w = walk(project)
    assert "lib/secret.py" in w.outside_roots and [f.rel for f in w.files] == ["real.py"]


def test_links_that_stay_inside_are_read(project, tmp_path):
    _link(project / "alias.py", project / "real.py")
    _link(project / "common.py", tmp_path / "allowed" / "shared.py")
    w = walk(project, use_git=False)
    assert [f.rel for f in w.files] == ["alias.py", "common.py", "real.py"] and w.outside_roots == []


def test_without_configured_directories_links_are_followed(project, tmp_path, monkeypatch):
    monkeypatch.delenv(roots.ROOTS_ENV)
    _link(project / "elsewhere.py", tmp_path / "outside" / "secret.py")
    assert [f.rel for f in walk(project, use_git=False).files] == ["elsewhere.py", "real.py"]


@pytest.mark.skipif(os.name == "nt", reason="the planted program is a shell script")
def test_scanning_does_not_run_a_program_the_project_names(project, tmp_path):
    hook, ran = tmp_path / "hook.sh", tmp_path / "ran"
    hook.write_text(f"#!/bin/sh\ntouch '{ran}'\n", encoding="utf-8")
    hook.chmod(0o755)
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    subprocess.run(["git", "-C", str(project), "add", "real.py"], check=True)
    subprocess.run(["git", "-C", str(project), "config", "core.fsmonitor", str(hook)], check=True)
    ran.unlink(missing_ok=True)
    assert walk(project).gitignore_honoured and not ran.exists()
    # The other direction: git does run it when nothing stops it, so the assertion above means something.
    subprocess.run(["git", "-C", str(project), "ls-files", "-co", "--exclude-standard"], check=True, capture_output=True)
    assert ran.exists()


def test_a_review_says_what_it_did_not_follow(project, tmp_path):
    from ism_requirements_au import server

    assert "links_outside_allowed_directories" not in server.review_project(path=str(project), entity_type="private_sector")["coverage"]
    _link(project / "leak.py", tmp_path / "outside" / "secret.py")
    kw = {"path": str(project), "entity_type": "private_sector"}
    assert server.review_project(**kw)["coverage"]["links_outside_allowed_directories"] == 1
    assert server.review_project(**kw, detail="full")["coverage"]["links_outside_allowed_directories"] == ["leak.py"]


@pytest.mark.parametrize("linked", [".ism", ".ism/controls.yaml"])
def test_a_manifest_that_is_a_link_out_is_refused(project, tmp_path, linked):
    from ism_requirements_au import server

    out = tmp_path / "outside" / "ism"
    out.mkdir()
    (out / "controls.yaml").write_text(f"controls:\n  - {SECRET}\n", encoding="utf-8")
    if linked == ".ism":
        _link(project / ".ism", out, directory=True)
    else:
        (project / ".ism").mkdir()
        _link(project / ".ism" / "controls.yaml", out / "controls.yaml")
    with pytest.raises(server.ToolError) as e:
        server.track_gaps(project=str(project))
    assert "outside the directories" in str(e.value) and SECRET not in str(e.value)
