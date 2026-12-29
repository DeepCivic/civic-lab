"""The package's own files agree with each other and with the code."""

import asyncio
import json
import re
from pathlib import Path

import procurement_grants_au
from procurement_grants_au import server as S

ROOT = Path(__file__).resolve().parents[1]


def test_version_agrees():
    m = re.search(r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    assert m and m.group(1) == procurement_grants_au.__version__
    sj = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    assert sj["version"] == procurement_grants_au.__version__
    [image] = [p["identifier"] for p in sj["packages"] if p["registryType"] == "oci"]
    assert image.endswith(f":{procurement_grants_au.__version__}")
    assert len(sj["description"]) <= 100


def test_the_readme_documents_every_tool_and_the_changelog_has_this_version():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for t in asyncio.run(S.mcp.list_tools()):
        assert f"`{t.name}`" in readme, t.name
    assert f"## {procurement_grants_au.__version__}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_public_files_name_no_pipeline_tool_or_local_path():
    rx = re.compile(r"\b(womblex|kanon|isaacus|ilgs)\b|/run/media/|/home/[a-z]", re.I)
    for f in ["README.md", "PROVENANCE.md", "NOTICE", "CHANGELOG.md", "Dockerfile", "server.json", *map(str, (ROOT / "src").rglob("*.py"))]:
        text = (ROOT / f).read_text(encoding="utf-8")
        assert not rx.search(text), f


def test_server_json_fits_the_mcp_registry_limits():
    # The Registry rejects a description over 100 characters at publish time, after the image is already pushed.
    import json
    from pathlib import Path

    d = json.loads((Path(__file__).resolve().parents[1] / "server.json").read_text(encoding="utf-8"))
    assert len(d["description"]) <= 100, len(d["description"])
