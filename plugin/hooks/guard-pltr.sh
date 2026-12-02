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

# --yes, -y, and the deprecated --confirm and --force aliases of --yes.
printf '%s' "$input" |
  grep -Eq -- '(^|[^[:alnum:]_-])(--yes|--confirm|--force|-y)([^[:alnum:]_-]|$)' ||
  exit 0

command -v pltr >/dev/null 2>&1 || exit 0

printf '%s' "$input" | pltr hook pre-tool-use
exit 0
