"""Find ``pltr`` invocations in shell text and resolve them to commands.

Two callers share this: ``pltr hook pre-tool-use``, which reads the Bash
command an agent is about to run, and ``tests/test_docs_examples.py``, which
checks every ``pltr`` example in the docs. :func:`invocations` splits shell
text into simple commands and returns the words after each ``pltr``;
:class:`CommandTree` resolves those words to a command path of the tree that
:func:`pltr.contract.iter_commands` walks.
"""

import re
import shlex
from typing import Dict, Iterator, List, Optional, Sequence, Set, Tuple

import click

from .contract import iter_commands

#: Words that can come before `pltr` in a simple command.
WRAPPERS = {
    "!",
    "{",
    "command",
    "do",
    "elif",
    "else",
    "env",
    "exec",
    "if",
    "nohup",
    "python",
    "python3",
    "run",
    "sudo",
    "then",
    "time",
    "until",
    "uv",
    "uvx",
    "watch",
    "while",
    "xargs",
}

_ENV_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
#: Characters that end a simple command (or start a redirection).
_PUNCTUATION = set("|&;<>()\n")


def lex(code: str) -> Optional[List[str]]:
    """Shell words and operators of ``code``; ``None`` for an unbalanced quote.

    Newlines are operators, like ``;``. A backslash before a newline joins
    the lines, as in a shell.
    """
    lexer = shlex.shlex(
        code.replace("\\\n", " "), posix=True, punctuation_chars="|&;<>()\n"
    )
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        return None


def simple_commands(tokens: Sequence[str]) -> Iterator[List[str]]:
    """Split a token list at pipes, `&&`, `||`, `;`, newlines and
    parentheses, and drop redirections with their targets."""
    current: List[str] = []
    skip_target = False
    for token in tokens:
        if skip_target:
            skip_target = False
            continue
        if token and set(token) <= _PUNCTUATION:
            if "<" in token or ">" in token:
                # `2>&1`: the `2` belongs to the redirection.
                if current and current[-1].isdigit():
                    current.pop()
                skip_target = True
                continue
            if current:
                yield current
            current = []
            continue
        current.append(token)
    if current:
        yield current


def pltr_words(
    words: Sequence[str], *, paths: bool = False
) -> Optional[Tuple[str, ...]]:
    """The words after `pltr` if this simple command runs pltr.

    `pltr` may follow wrappers (`uv run`, `uvx`, `env`, `time`, ...),
    environment assignments, and options with their values
    (`uvx --from pltr-cli pltr`). With ``paths``, a path to pltr
    (`./.venv/bin/pltr`) counts too. The docs checker leaves it off, because
    Compass paths such as `/<space>/pltr demos` end in `/pltr`.
    """
    previous = ""
    for index, word in enumerate(words):
        if word == "pltr" or (paths and word.endswith("/pltr")):
            return tuple(words[index + 1 :])
        if not (
            word in WRAPPERS
            or _ENV_ASSIGNMENT.match(word)
            or word.startswith("-")
            or word.isdigit()
            or (previous.startswith("-") and "=" not in previous)
        ):
            return None
        previous = word
    return None


def invocations(code: str) -> List[Tuple[str, ...]]:
    """The words after `pltr` of every pltr invocation in shell ``code``,
    including those that run pltr by its path."""
    tokens = lex(code)
    if tokens is None:
        return []
    found = (pltr_words(words, paths=True) for words in simple_commands(tokens))
    return [words for words in found if words is not None]


class CommandTree:
    """The CLI's commands and groups, from `iter_commands`."""

    def __init__(self, root: click.Command) -> None:
        self.root = root
        self.commands: Dict[Tuple[str, ...], click.Command] = {
            tuple(entry.path.split()): entry.command for entry in iter_commands(root)
        }
        self.groups: Set[Tuple[str, ...]] = {()}
        for path in self.commands:
            for end in range(1, len(path)):
                self.groups.add(path[:end])

    def resolve(self, words: Sequence[str]) -> Tuple[Tuple[str, ...], List[str]]:
        """The longest command or group path that ``words`` start with, and
        the words after it."""
        path: Tuple[str, ...] = ()
        rest = list(words)
        while rest and not rest[0].startswith("-"):
            child = path + (rest[0],)
            if child not in self.commands and child not in self.groups:
                break
            path = child
            rest.pop(0)
            if path in self.commands and path not in self.groups:
                break
        return path, rest
