# Setup checklist

Do this before the run. It covers everything in the Foundry UI except the
object type and action, which are created during the run. On the demo stack
the Developer Console application and its subdomain take minutes.

## Foundry

- [ ] **Folder** `/<space>/pltr demos/station-outages`, where `<space>` is
      the first part of the "pltr demos" project's path in
      `pltr project list`. Create it with
      `pltr folder create station-outages --parent-folder "/<space>/pltr demos"`
      or in the UI. The code repository goes in it.
- [ ] **No old trial data next to it.** Move `station-outages-spike` out of
      the project, or to the trash with `pltr resource delete <rid> --yes`.
      It holds act 1's dry-run datasets, and the agent could find and reuse
      them.
- [ ] **Code repository** in that folder: the Python transforms template,
      named `station-outages-transforms`. Leave the template's example
      transform as it is.
- [ ] **Developer Console application** named `Station Outages`:
  - [ ] An OAuth client for a single-page app (public client, no secret).
  - [ ] Redirect URIs `http://localhost:8080/auth/callback` and
        `https://<subdomain>/auth/callback`.
  - [ ] Website hosting turned on, with a subdomain requested. Wait for
        approval, which takes minutes on the demo stack.
  - [ ] The subdomain's domain added to Control Panel's network ingress
        allowlist. Without it, the hosted app answers 403.
  - [ ] Note the application RID, the client ID and the subdomain for
        [PROMPT.md](PROMPT.md).
- [ ] **Leave the ontology alone.** The object type and action are created
      during the run, from the agent's spec.

## The machine

- [ ] Install pltr and the Claude Code plugin, as the README's install
      block does, with pltr pinned and the plugin in a separate Claude Code
      configuration. The separate configuration makes the run start cold:
      your usual one loads your global `CLAUDE.md`, rules, plugins and
      memory, and any older pltr skill you have installed.

  ```sh
  uv tool install pltr-cli==0.21.0
  export CLAUDE_CONFIG_DIR=~/.claude-pltr-demo
  claude plugin marketplace add anjor/pltr-cli
  claude plugin install pltr@pltr-cli
  ```
- [ ] `pltr --version` prints 0.21.0, and `claude plugin list` (with
      `CLAUDE_CONFIG_DIR` set) shows `pltr@pltr-cli` at version 0.21.0. The
      marketplace follows the repository's `main`, so after a later release
      the plugin is newer: then install that release of `pltr-cli` too, so
      the two match.
- [ ] `pltr verify` passes with the default profile.
- [ ] Run `claude` with `CLAUDE_CONFIG_DIR` set, and sign in with `/login`.
      Start the run the same way.
- [ ] Node.js 18 or later and npm (`node --version`).
- [ ] An empty demo directory, such as `~/demos/station-outages`, holding
      only the clone of the code repository at `./transforms`. Check that
      `git push` works from the clone.
- [ ] In the demo directory, run `pltr init`. It checks the credentials and
      writes a `CLAUDE.md` with the host, the profile, the ontology and the
      folder, which the plugin's skill tells the agent to use:

  ```sh
  pltr init --ontology <ontology> --path "/<space>/pltr demos/station-outages"
  ```

  `<ontology>` is the API name, from `pltr ontology list`, of the ontology
  you'll create the object type in. `pltr init` doesn't check it, so copy
  it exactly.
- [ ] No other `CLAUDE.md` or `AGENTS.md` in the demo directory's parents.
      The separate configuration takes care of memory and plugins.
- [ ] The three data URLs in [PROMPT.md](PROMPT.md) answer:
      `uv run docs/demos/tfl-station-outages/check_data.py` in the pltr-cli
      checkout prints 200 for each, then the counts that
      [PLAN.md](PLAN.md) quotes.

## For the screenshots

- [ ] Terminal font at 16 pt or larger, and a shell prompt that doesn't show
      the hostname or username.
- [ ] Unlimited terminal scrollback, so the terminal shots can be taken
      after the run (see [SCREENSHOTS.md](SCREENSHOTS.md)).
- [ ] A browser profile signed in to Foundry, with no other tabs and the
      bookmarks bar hidden.
- [ ] Do Not Disturb on.
