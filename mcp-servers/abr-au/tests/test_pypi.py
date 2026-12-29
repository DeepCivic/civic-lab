"""The PyPI package and the MCP Registry entry agree, and the README works on PyPI's page as well as on GitHub."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
SERVER = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))


def test_server_json_lists_this_version_on_pypi():
    [pypi] = [p for p in SERVER["packages"] if p["registryType"] == "pypi"]
    assert pypi["identifier"] == PROJECT["name"]
    assert pypi["version"] == PROJECT["version"]
    # `uvx <package>` runs the script of the same name.
    assert PROJECT["name"] in PROJECT["scripts"]


def test_the_readme_names_the_registry_entry():
    # The Registry reads the README from PyPI and refuses the entry without this, after the package is already published.
    assert f"mcp-name: {SERVER['name']} " in README


def test_readme_links_work_on_pypi():
    # PyPI shows this README on its own page, where a relative link goes nowhere.
    links = re.findall(r"\]\(([^)\s]+)\)", README)
    assert [x for x in links if not x.startswith(("https://", "http://", "#"))] == []
    own = re.compile(rf"https://github\.com/DeepCivic/civic-lab/(?:blob|tree)/main/mcp-servers/{re.escape(ROOT.name)}/([^#]+)")
    for x in links:
        if m := own.match(x):
            assert (ROOT / m.group(1)).exists(), x
