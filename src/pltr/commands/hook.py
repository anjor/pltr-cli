"""`pltr hook`: hooks that coding agents run before a tool call.

The pltr Claude Code plugin runs ``pltr hook pre-tool-use`` before each Bash
command that mentions pltr and a flag that skips confirmation (or any that
mentions pltr, while an alias passes such a flag). The installed
pltr's own command metadata (the manifest's ``destructive`` flag) decides
what is destructive, so the plugin ships no list of its own.
"""

import json
import sys
from typing import List, Optional

import click
import typer

from ..contract import get_command_meta, pltr_command
from ..invocations import CommandTree, invocations
from ..utils.alias_resolver import resolve_command_aliases

app = typer.Typer(
    help="Hooks for coding agents (the pltr Claude Code plugin runs them).",
    no_args_is_help=True,
)

#: Options that skip a destructive command's confirmation: ``--yes``, and the
#: hidden, deprecated ``--confirm``/``--force`` aliases of it.
_YES = "yes"
_YES_ALIASES = ("confirm", "force")


def _skips_confirmation(command: click.Command, args: List[str]) -> bool:
    """Whether ``args`` pass ``--yes`` (or a deprecated alias) to ``command``."""
    names = {_YES} | {
        param.name
        for param in command.params
        if param.name in _YES_ALIASES and getattr(param, "hidden", False)
    }
    ctx = click.Context(command, resilient_parsing=True)
    values, _, _ = command.make_parser(ctx).parse_args(args)
    return any(values.get(name) for name in names)


def destructive_with_yes(command_line: str, tree: CommandTree) -> List[str]:
    """The paths of the destructive pltr commands in ``command_line`` that
    skip their confirmation."""
    found = []
    for words in invocations(command_line):
        path, rest = tree.resolve(resolve_command_aliases(list(words)))
        command = tree.commands.get(path)
        if command is None:
            continue
        meta = get_command_meta(command)
        if meta is not None and meta.destructive and _skips_confirmation(command, rest):
            found.append(" ".join(("pltr",) + path))
    return found


def decision(hook_input: str, tree: CommandTree) -> Optional[dict]:
    """The PreToolUse output for a hook's JSON input; ``None`` to say nothing."""
    try:
        command_line = json.loads(hook_input)["tool_input"]["command"]
    except (ValueError, TypeError, KeyError):
        return None
    if not isinstance(command_line, str):
        return None
    paths = destructive_with_yes(command_line, tree)
    if not paths:
        return None
    reason = " ".join(
        f"{path} is destructive and --yes skips its confirmation." for path in paths
    )
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": reason,
        }
    }


@app.command("pre-tool-use")
@pltr_command()
def pre_tool_use() -> None:
    """Ask before a destructive pltr command runs with --yes (Claude Code).

    Reads a Claude Code PreToolUse hook's JSON from stdin and looks at its
    Bash command (tool_input.command). When the command runs a destructive
    pltr command with --yes, it prints a decision that makes Claude Code ask
    the user first. Otherwise it prints nothing. It always exits 0, even on
    input it can't read, so it never blocks a tool call by mistake.
    """
    try:
        root = click.get_current_context().find_root().command
        result = decision(sys.stdin.read(), CommandTree(root))
    except Exception:
        result = None
    if result is not None:
        typer.echo(json.dumps(result, separators=(",", ":")))
