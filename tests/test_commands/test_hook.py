"""`pltr hook pre-tool-use` and the plugin's wrapper script (#199)."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import pytest
from typer.testing import CliRunner

from pltr.cli import app
from pltr.config.aliases import AliasManager

runner = CliRunner()

WRAPPER = Path(__file__).resolve().parents[2] / "plugin" / "hooks" / "guard-pltr.sh"
NO_POSIX_SHELL = sys.platform == "win32" or shutil.which("sh") is None


def hook_input(command: str) -> str:
    """A PreToolUse input as Claude Code sends it for a Bash call."""
    return json.dumps(
        {
            "session_id": "abc123",
            "transcript_path": "/tmp/transcript.jsonl",
            "cwd": "/tmp/project",
            "permission_mode": "default",
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": command, "description": "Run a command"},
        }
    )


def ask(reason: str) -> dict:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }


SPACE_DELETE = ask("pltr space delete is destructive and --yes skips its confirmation.")


def run_hook(stdin: str) -> Optional[dict]:
    result = runner.invoke(app, ["hook", "pre-tool-use"], input=stdin)
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout) if result.stdout.strip() else None


@pytest.mark.parametrize(
    "command, expected",
    [
        ("pltr space delete ri.compass.main.folder.1 --yes", SPACE_DELETE),
        ("pltr space delete ri.compass.main.folder.1 -y --format json", SPACE_DELETE),
        ("uv run pltr space delete ri.compass.main.folder.1 --yes", SPACE_DELETE),
        ("uvx pltr space delete ri.compass.main.folder.1 --yes", SPACE_DELETE),
        ("PLTR_FORMAT=json pltr space delete ri.x --yes 2>&1", SPACE_DELETE),
        # The deprecated alias of --yes skips the confirmation too.
        ("pltr space delete ri.compass.main.folder.1 --confirm", SPACE_DELETE),
        # Chained: the destructive command is not the first one.
        (
            "pltr space list --format json && pltr space delete ri.x --yes | jq .",
            SPACE_DELETE,
        ),
        ("cd app\npltr space delete ri.x \\\n  --yes", SPACE_DELETE),
        (
            "pltr space delete ri.a --yes; pltr ontology action-apply o a --yes",
            ask(
                "pltr space delete is destructive and --yes skips its confirmation. "
                "pltr ontology action-apply is destructive and --yes skips its "
                "confirmation."
            ),
        ),
        # Without --yes, pltr asks (or refuses without a terminal) by itself.
        ("pltr space delete ri.compass.main.folder.1", None),
        ("pltr space delete ri.compass.main.folder.1 --format json", None),
        # Not destructive.
        ("pltr space list --yes", None),
        ("pltr orchestration builds create --dataset ri.x --force", None),
        # --yes belongs to another program in the chain.
        ("pltr space list && apt-get install -y jq", None),
        # Not a pltr command, or not a command at all.
        ("rm -rf build --yes", None),
        ("echo 'pltr space delete ri.x --yes'", None),
        ("pltr nope delete --yes", None),
        ("pltr space delete 'unbalanced --yes", None),
    ],
)
def test_pre_tool_use(command: str, expected: Optional[dict]) -> None:
    assert run_hook(hook_input(command)) == expected


@pytest.mark.parametrize(
    "stdin",
    [
        "",
        "not json",
        "[]",
        json.dumps({"tool_input": None}),
        json.dumps({"tool_input": {}}),
        json.dumps({"tool_input": {"command": ["pltr", "space", "delete"]}}),
        json.dumps({"tool_name": "Write", "tool_input": {"file_path": "x"}}),
    ],
)
def test_pre_tool_use_ignores_input_it_cant_read(stdin: str) -> None:
    assert run_hook(stdin) is None


def test_pre_tool_use_expands_aliases() -> None:
    AliasManager().add_alias("rmspace", "space delete")
    assert run_hook(hook_input("pltr rmspace ri.x --yes")) == SPACE_DELETE


def test_pre_tool_use_is_local_and_visible() -> None:
    result = runner.invoke(
        app, ["commands", "show", "hook", "pre-tool-use", "-f", "json"]
    )
    entry = json.loads(result.stdout)
    assert entry["local"] is True
    assert entry["hidden"] is False
    assert entry["destructive"] is False


# ------------------------------------------------------------ the wrapper


def run_wrapper(stdin: str, path: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(WRAPPER)],
        input=stdin,
        capture_output=True,
        text=True,
        env={**os.environ, "PATH": path},
    )


@pytest.fixture
def pltr_bin_dir(tmp_path: Path) -> str:
    """A PATH entry with a `pltr` that runs this checkout's CLI."""
    script = tmp_path / "pltr"
    script.write_text(f'#!/bin/sh\nexec "{sys.executable}" -m pltr "$@"\n')
    script.chmod(0o755)
    return f"{tmp_path}:/usr/bin:/bin"


@pytest.mark.skipif(NO_POSIX_SHELL, reason="runs a POSIX shell script")
def test_wrapper_asks_for_a_destructive_command_with_yes(pltr_bin_dir: str) -> None:
    result = run_wrapper(hook_input("pltr space delete ri.x --yes"), pltr_bin_dir)
    assert result.returncode == 0
    assert json.loads(result.stdout) == SPACE_DELETE


@pytest.mark.skipif(NO_POSIX_SHELL, reason="runs a POSIX shell script")
@pytest.mark.parametrize(
    "command",
    ["pltr space delete ri.x", "ls --yes", "pltr space list"],
)
def test_wrapper_skips_pltr_when_it_cant_matter(command: str, tmp_path: Path) -> None:
    # A `pltr` that fails loudly: the wrapper must not call it.
    script = tmp_path / "pltr"
    script.write_text("#!/bin/sh\necho called; exit 3\n")
    script.chmod(0o755)
    result = run_wrapper(hook_input(command), f"{tmp_path}:/usr/bin:/bin")
    assert (result.returncode, result.stdout) == (0, "")


@pytest.mark.skipif(NO_POSIX_SHELL, reason="runs a POSIX shell script")
def test_wrapper_without_pltr_on_path(tmp_path: Path) -> None:
    result = run_wrapper(hook_input("pltr space delete ri.x --yes"), "/usr/bin:/bin")
    assert (result.returncode, result.stdout) == (0, "")
