"""The package's own files agree with each other and with the release workflow, which checks only some of this
itself and only after a tag is pushed."""

import asyncio
import json
import re
from pathlib import Path

from writing_au import server as S

ROOT = Path(__file__).resolve().parents[1]


def _version() -> str:
    m = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    assert m
    return m.group(1)


def test_server_json_agrees_with_the_package_and_fits_the_registry():
    sj = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert sj["version"] == _version()
    assert [p["identifier"] for p in sj["packages"] if p["registryType"] == "oci"] == [f"ghcr.io/deepcivic/writing-au:{_version()}"]
    # The Registry rejects a description over 100 characters at publish time, after the image is already pushed.
    assert len(sj["description"]) <= 100, len(sj["description"])


def test_the_image_label_names_the_registry_entry():
    # The Registry pulls the image and refuses it unless this label equals server.json's name.
    sj = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert f'io.modelcontextprotocol.server.name="{sj["name"]}"' in (ROOT / "Dockerfile").read_text(encoding="utf-8")


def test_the_dockerfile_builds_for_every_platform_the_release_builds():
    # The release builds linux/amd64 and linux/arm64 from this file. A pinned FROM --platform gives an "amd64" image
    # whose contents are arm64.
    assert not re.search(r"^FROM\s+--platform", (ROOT / "Dockerfile").read_text(encoding="utf-8"), re.M)


def test_the_readme_documents_every_tool_and_the_changelog_has_this_version():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for t in asyncio.run(S.mcp.list_tools()):
        assert f"`{t.name}`" in readme, t.name
    assert f"## {_version()} " in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
