#!/bin/sh
# Claude Code PreToolUse hook for Bash: ask the user before a destructive
# pltr command runs with --yes. The installed pltr decides what counts as
# destructive (`pltr hook pre-tool-use`); this script only skips the call
# when it can't matter. It always exits 0, so it never blocks a command.

input=$(cat)

case "$input" in
*pltr*) ;;
*) exit 0 ;;
esac

# --yes, -y (also among other short flags, as in -yf json), and the
# deprecated --confirm and --force aliases of --yes. The input is JSON, so a
# newline or tab before the flag is written \n or \t.
yes='(^|[^[:alnum:]_-]|\\[nrt])(--yes|--confirm|--force|-[[:alnum:]]*y[[:alnum:]]*)([^[:alnum:]_-]|$)'
# An alias can pass --yes too, so while one does, any pltr command can matter.
aliases=${XDG_CONFIG_HOME:-$HOME/.config}/pltr/aliases.json

printf '%s' "$input" | grep -Eq -- "$yes" ||
  grep -Eqs -- "$yes" "$aliases" ||
  exit 0

command -v pltr >/dev/null 2>&1 || exit 0

printf '%s' "$input" | pltr hook pre-tool-use
exit 0
