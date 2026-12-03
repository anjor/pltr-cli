# The pltr plugin for Claude Code

This repository is a Claude Code plugin marketplace with one plugin, `pltr`.
The plugin carries the pltr agent skill (`plugin/skills/pltr/`), which teaches
an agent to work with Palantir Foundry through pltr: how to authenticate
without a terminal, how to find the right command among more than 600, how to
read pltr's JSON output and exit codes, which rules to follow before changing
anything, and which steps to hand off because the Platform API can't do them.
The plugin also has a hook that asks you before a destructive pltr command
runs with `--yes` (see [The hook](#the-hook-asking-before---yes)). Other
agents that read `SKILL.md` skills can use the skill too.

## Install

1. **pltr.** An isolated install keeps the Foundry SDK at the version pltr
   was tested with:

   ```bash
   uv tool install pltr-cli    # or: pipx install pltr-cli
   ```

2. **The plugin**, from this repository's marketplace:

   ```bash
   claude plugin marketplace add anjor/pltr-cli
   claude plugin install pltr@pltr-cli
   ```

   The plugin's version is the pltr release it was written for. Keep the two
   in step: `uv tool upgrade pltr-cli`, then
   `claude plugin marketplace update pltr-cli` and
   `claude plugin update pltr@pltr-cli`.

   For another agent, point it at `plugin/skills/pltr/SKILL.md`, or copy
   the `plugin/skills/pltr/` folder to wherever it reads skills from.

3. **Authentication.** Either a profile (`pltr configure configure`), or,
   for headless agents and CI, environment variables:

   ```bash
   export FOUNDRY_HOST="foundry.company.com"
   export FOUNDRY_TOKEN="your-api-token"
   pltr verify --format json
   ```

   See the README's "Authentication" section for the precedence rules and
   OAuth2 client credentials.

4. **The project.** In each repository where the agent works with Foundry,
   run `pltr init`. It checks the credentials and writes a short pltr
   section into `CLAUDE.md` (or `AGENTS.md`): the host, the profile name,
   and the ontology and key resources you name. Run it again to change them.

   ```bash
   pltr init --ontology my-ontology --path "/My Space/My Project/orders"
   ```

## How the agent uses it

The skill is built around the **command manifest**, a machine-readable
description of every pltr command:

```bash
pltr commands search list dataset branches      # find commands, best match first
pltr commands show dataset branches list --format json   # one command's entry
pltr commands list --format json                # the whole manifest
```

A typical session:

1. **Search** for the task: `pltr commands search download dataset file`.
2. **Show** the best match: arguments, options, whether it's beta,
   destructive or paged, and the SDK method it calls.
3. **Run** it with `--format json`, read the single JSON document on stdout,
   and use the exit code and the JSON error on stderr when it fails.
4. For a destructive command (a delete, revoke, cancel, replace, ...), pass
   `--yes` only when you asked for that change: without a terminal pltr
   refuses to run it otherwise (exit code 2).

Example prompts:

- "Which datasets are in the Flights project? Show their schemas."
- "Count the rows of ri.foundry.main.dataset.… by origin with SQL."
- "Start a build of this dataset on master and tell me when it finishes."
- "Who has access to this project? Give Jane viewer access."
- "Search the Aircraft objects that are ACTIVE and have more than 100 seats."

## What's in it

```
.claude-plugin/marketplace.json   # the marketplace: one plugin, ./plugin
plugin/
├── .claude-plugin/plugin.json    # its version is pltr's version
└── skills/pltr/
    ├── SKILL.md            # hand-written guide, always loaded
    ├── README.md
    ├── workflows/          # hand-written, longer workflows
    └── reference/          # generated from the manifest
        ├── index.md
        ├── curated/<group>.md
        └── api/<namespace>.md (large namespaces: api/<namespace>/<resource>.md)
```

- **`SKILL.md`** is short and hand-written: authentication (including the
  headless environment variables and their precedence), the JSON, stdout and
  stderr contract and the exit codes, the safety rules for destructive
  commands and `--yes`, beta labels, RIDs, discovering commands with
  `pltr commands`, when to use curated commands or `pltr api`, the steps to
  hand off to Palantir MCP or a person, and a few common workflows.
- **`workflows/`** has longer hand-written workflows: exploring data,
  builds and schedules, and permissions.
- **`reference/`** is generated: one file per curated command group and per
  `pltr api` namespace, each entry with the command's usage, description,
  arguments, options, labels (beta, destructive, paged) and SDK method. The
  agent loads a file only when it needs to browse a whole area; `index.md`
  says which file covers what.

## The hook: asking before `--yes`

`--yes` lets an agent skip a destructive command's confirmation. The plugin's
`PreToolUse` hook makes Claude Code ask you first instead. Before each Bash
command, `plugin/hooks/guard-pltr.sh` checks whether the command mentions
`pltr` and `--yes` (or `-y`, also as in `-yf json`, or the deprecated
`--confirm` and `--force`), or whether one of your aliases passes `--yes`.
If so, it passes the hook's input to `pltr hook pre-tool-use`, which finds
each pltr command in the line (also after `&&`, `;`, `|`, `uv run`,
`uvx --from pltr-cli`, or by its path, and through your aliases) and looks it
up in the installed pltr's
command tree. When one is destructive in the manifest and skips its
confirmation, Claude Code shows you the command and asks.

The plugin has no list of destructive commands: the installed pltr's
manifest decides (`pltr commands show <command>` shows `destructive`). The
hook never blocks a command by mistake. It exits 0 on input it can't read,
and when `pltr` isn't on `PATH` it does nothing. To check it by hand:

```bash
echo '{"tool_input": {"command": "pltr space delete ri.compass.main.folder.x --yes"}}' | pltr hook pre-tool-use
```

## Keeping the skill current (maintainers)

The reference is generated from the manifest, which is read from the CLI
itself, so it can't drift from the commands:

```bash
uv run python scripts/generate_skill_reference.py           # regenerate
uv run python scripts/generate_skill_reference.py --check   # verify only
```

Run the script after any change to commands: a converted or new command, a
changed option or help text, or a regenerated `pltr api` tree after an SDK
bump. It's the only step. The output is deterministic (the same on every
OS, terminal and Python version), and `tests/test_manifest/` fails in CI
when:

- the committed `reference/` differs from what the script generates, or
- `SKILL.md`, the skill's `README.md`, a workflow, this page or the
  README's "Using pltr from agents" section mentions a `pltr` command or
  option that doesn't exist.

Edit `SKILL.md` and the workflows by hand; never edit `reference/`.

`scripts/release.py` sets the plugin's version to the release's, and a test
fails when `plugin/.claude-plugin/plugin.json` and pltr disagree. Check the
plugin with `claude plugin validate ./plugin --strict`.

## Troubleshooting

- **The skill doesn't activate.** Check that the plugin is installed and
  enabled (`claude plugin list`), and mention Foundry, pltr or a RID in your
  request.
- **A command the skill names doesn't exist.** Your pltr is older than the
  plugin: upgrade it (`uv tool upgrade pltr-cli`).
- **A command fails with exit code 3.** pltr found no usable credentials;
  run `pltr verify` to see which source it tried.

## Related documentation

- [Quick Start Guide](./quick-start.md)
- [Authentication Guide](./authentication.md)
- [Command Reference](./commands.md)
- [The `pltr api` commands](../api-commands.md)
