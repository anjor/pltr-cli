"""`pltr init`: set up a project repository for coding agents.

Checks the credentials the way ``pltr verify`` does, then writes a short pltr
section into the repository's ``CLAUDE.md`` or ``AGENTS.md``: the host, the
profile name (never a token), the ontology and key resource paths, and where
the agent skill is. The section sits between ``<!-- pltr:begin -->`` and
``<!-- pltr:end -->``, and running ``pltr init`` again replaces it.
"""

from pathlib import Path
from typing import List, Optional

import click
import typer
from typing_extensions import Annotated

from ..auth.manager import SOURCE_PROFILE, AuthSource
from ..contract import FormatOption, ProfileOption, emit, pltr_command, success
from .verify import check_credentials

BEGIN = "<!-- pltr:begin -->"
END = "<!-- pltr:end -->"

#: Agent instruction files, in the order pltr init prefers them.
AGENT_FILES = ("CLAUDE.md", "AGENTS.md")

SKILL_LINE = (
    "- How to use pltr: the `pltr` skill of the pltr Claude Code plugin "
    "(`claude plugin install pltr@pltr-cli`); other agents read "
    "https://github.com/anjor/pltr-cli/blob/main/plugin/skills/pltr/SKILL.md."
)


def section(
    source: AuthSource,
    host: str,
    ontology: Optional[str],
    paths: List[str],
) -> str:
    """The pltr section, markers included."""
    if source.kind == SOURCE_PROFILE:
        credentials = (
            f"- Profile: `{source.profile}`. Pass `--profile {source.profile}` "
            f"or set `PLTR_PROFILE={source.profile}`."
        )
    else:
        names = " and ".join(f"`{name}`" for name in source.variables)
        credentials = f"- Credentials: the {names} environment variables."
    lines = [
        BEGIN,
        "## Palantir Foundry (pltr)",
        "",
        "This project uses Palantir Foundry through the pltr CLI. Never print "
        "or commit tokens or client secrets.",
        "",
        f"- Host: `{host}`",
        credentials,
    ]
    if ontology:
        lines.append(f"- Ontology: `{ontology}`")
    if paths:
        lines.append("- Key resources:")
        lines.extend(f"  - `{path}`" for path in paths)
    lines += [SKILL_LINE, END]
    return "\n".join(lines) + "\n"


def target_file(directory: Path) -> Path:
    """The file to write: the one that already has a pltr section, else
    CLAUDE.md, else AGENTS.md, else a new CLAUDE.md."""
    existing = [
        directory / name for name in AGENT_FILES if (directory / name).is_file()
    ]
    for path in existing:
        if BEGIN in path.read_text(encoding="utf-8"):
            return path
    return existing[0] if existing else directory / AGENT_FILES[0]


def with_section(text: str, new: str, name: str) -> str:
    """``text`` with its pltr section replaced by ``new``, or ``new`` added."""
    begins, ends = text.count(BEGIN), text.count(END)
    if begins == 0 and ends == 0:
        if not text:
            return new
        return text.rstrip("\n") + "\n\n" + new
    start, end = text.find(BEGIN), text.find(END)
    if begins != 1 or ends != 1 or end < start:
        raise click.UsageError(
            f"{name} has unmatched {BEGIN} and {END} markers. Fix them by hand "
            "(keep one pair, or none), then run pltr init again."
        )
    after = text[end + len(END) :]
    return text[:start] + new + after.removeprefix("\n")


@pltr_command(
    sdk="admin.User.get_current",
    no_emit_code="it also writes CLAUDE.md or AGENTS.md",
)
def init(
    ontology: Annotated[
        Optional[str],
        typer.Option(help="The ontology the project uses (API name or RID)."),
    ] = None,
    path: Annotated[
        Optional[List[str]],
        typer.Option(
            "--path",
            help="A key resource (Compass path or RID). Repeat for more.",
            show_default=False,
        ),
    ] = None,
    profile: ProfileOption = None,
    format: FormatOption = "table",
):
    """
    Set up this repository for coding agents: check auth, write CLAUDE.md.

    Checks the credentials the way pltr verify does, and says what's missing.
    Then writes a pltr section into CLAUDE.md, or into AGENTS.md if only that
    exists, or into a new CLAUDE.md. The section has the host, the profile
    name (never a token), the ontology and key resources you name, and where
    the agent skill is. Running pltr init again replaces the section.
    """
    context, _ = check_credentials(profile)
    host = context.source.host or context.base_url
    target = target_file(Path.cwd())
    before = target.read_text(encoding="utf-8") if target.exists() else None
    new = section(context.source, host, ontology, list(path or []))
    after = with_section(before or "", new, target.name)
    target.write_text(after, encoding="utf-8")
    action = "created" if before is None else "replaced" if BEGIN in before else "added"
    emit(
        {
            "file": str(target),
            "section": action,
            "host": host,
            "authSource": context.source.to_dict(),
        },
        format=format,
        columns={
            "File": "file",
            "Section": "section",
            "Host": "host",
            "Credentials": lambda _: context.source.describe(),
        },
        title="pltr init",
    )
    success(f"{action.capitalize()} the pltr section in {target.name}")
