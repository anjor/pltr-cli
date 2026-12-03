"""Contract-test cases for src/pltr/commands/init.py (see __init__.py)."""

from tests.test_auth.fakes import USER_JSON


def _in_a_temp_repo(monkeypatch, tmp_path) -> None:
    """pltr init writes CLAUDE.md in the current directory: not this repo's."""
    monkeypatch.chdir(tmp_path)


SUCCESS = {
    "init": [{"json": USER_JSON}],
}

SETUP = {
    "init": _in_a_temp_repo,
}
