# Screenshots

The walkthrough (`README.md`, written after the run) tells the story of one
real Claude Code session, which takes about 30 to 45 minutes. These are its
screenshots, in the order the walkthrough shows them.

**Rule:** every screenshot is of the real run, and the walkthrough keeps
the run's order. Leave things out, but never re-stage or re-type anything.

## Taking them

Most shots are of the terminal and are taken after the run, by scrolling
back (SETUP.md sets unlimited scrollback). The shots of the person's own
steps, marked **during**, are taken by the person as they happen, because
the screen moves on. The hosted app can be shot at any time after the
deploy.

## List

| # | Shot | Shows | Caption |
|---|---|---|---|
| 1 | The hosted app | Outages ranked by impact, with the day's worst at the top. | "A Foundry app for Tube lift and escalator outages, built by Claude Code from the terminal, from one prompt." |
| 2 | The input | The prompt pasted into the fresh session, and the `CLAUDE.md` that `pltr init` wrote. | "The input: a business problem, three links to TfL open data, and what `pltr init` wrote." |
| 3 | Act 1: data in | The agent's `curl`s, then `pltr dataset create`, `pltr dataset files upload` and `pltr dataset schema apply`. | "It fetches public TfL data and lands it in Foundry. No RIDs looked up by hand: pltr takes Compass paths." |
| 4 | Act 1: what landed | `pltr context dataset` on the footfall data: the columns and their types, and sample rows. | "It reads back what landed before writing any code." |
| 5 | Act 2: the transform | The join and the impact score in the agent's transform. | "It writes the pipeline." |
| 6 | Act 2: build and check | `git push`, `pltr resource wait`, `pltr orchestration builds create --dataset ... --wait` and `pltr assert dataset ...` passing. | "It pushes, builds and checks the output, all from the terminal." |
| 7 | The handoff | The agent stops and prints the spec for `StationOutage` and `assign-engineer`. | "The one step pltr can't do: the Platform API can't create object types. The agent says exactly what to make." |
| 8 | **During:** the UI step | Ontology Manager with the object type and action created, and Developer Console with them added to the application. | "A person creates them in Ontology Manager, from the spec." |
| 9 | The check | `pltr context ontology <ontology> --types StationOutage` and `pltr assert objects` passing. | "It checks the objects are there before writing any app code." |
| 10 | Act 3: the app | `pltr osdk generate` printing the package, `npm run typecheck` passing and `pltr ontology action-validate` returning VALID. | "An OSDK package from the pltr profile, with no Developer Console download. Validate first." |
| 11 | **During:** sign-in and assign | The app on localhost after signing in, and the Assign control on the top outage. | "A person makes the change." |
| 12 | The edit landed | `pltr ontology object-get` showing the assignee. | "The agent checks the edit landed." |
| 13 | Act 4: ship | The agent asking before the deploy, the plugin's hook asking the person, `pltr site deploy ... --yes` printing the URL, and `curl` giving 200. | "Deploys ask first. One command hosts it on Foundry." |
| 14 | The numbers | `/cost`, or the session stats: time, turns and tokens. | "Outages are a snapshot from the run." |

## Captions: rules

- One line each, under the screenshot.
- State what happened, without adjectives. Don't say "magic" or
  "seamless".
- Mention the honest limits where they happen (the UI step, the snapshot),
  not at the end.

## During the run

- Don't type anything into Claude Code except the prompt and the answers to
  its questions. Each question and answer goes in the walkthrough.
- When the agent asks for the UI step, follow its spec exactly. If the spec
  is wrong or missing something, that's a finding: note it, and fix it in
  the UI the way you would if this weren't a demo.
- When it asks before applying an action or deploying, read the command it
  shows, then answer yes, to the agent and to the plugin's hook.
- In a notes file, write down the clock time at the start of each act, so
  the walkthrough can give each act's time.
- At the end, run `/cost` (or read the session stats) for turns, tokens and
  time.

## If something goes wrong

| What happens | What to do |
|---|---|
| The agent picks a different design than the plan's. | Let it, as long as it solves the problem. The plan's design is a guess, not the script. |
| A step fails and the agent recovers on its own. | Keep it in: a short "it hit X and fixed it" beat is good. |
| A step fails and the agent can't recover without help. | Help it the way you would a colleague, and keep that in the walkthrough's "what didn't work" section. |
| A pltr bug blocks the run. | Stop. File the issue, fix it, release, and run again. Don't run with an unreleased build. |
| TfL data changes between setup and the run. | Fine: the walkthrough uses whatever the run produced. |

## After the run

- Blur the hostname, space name, RIDs, OAuth client ID and subdomain in
  every screenshot, including the browser's address bar.
- Write `README.md` (the walkthrough) from the transcript and the
  screenshots, and commit the agent's transform and app code here, without
  `.env` files.
