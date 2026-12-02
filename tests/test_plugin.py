"""The Claude Code plugin in plugin/ and the marketplace that lists it."""

import json
from pathlib import Path

from pltr import __version__

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load(path: str) -> dict:
    return json.loads((REPO_ROOT / path).read_text(encoding="utf-8"))


def test_plugin_version_is_pltrs_version() -> None:
    plugin = _load("plugin/.claude-plugin/plugin.json")
    assert plugin["version"] == __version__, (
        "plugin/.claude-plugin/plugin.json and pltr have different versions; "
        "scripts/release.py sets both"
    )


def test_marketplace_lists_the_plugin() -> None:
    marketplace = _load(".claude-plugin/marketplace.json")
    [entry] = marketplace["plugins"]
    assert entry["name"] == _load("plugin/.claude-plugin/plugin.json")["name"]
    assert (REPO_ROOT / entry["source"] / "skills" / "pltr" / "SKILL.md").is_file()
