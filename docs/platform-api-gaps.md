# What a coding agent can't do through the Platform API

pltr uses only Foundry's public Platform API ([ADR 0001](adr/0001-platform-api-only-with-handoffs.md)). Most of a Foundry workflow can be built through it, from landing data and running builds to generating an OSDK package and deploying a site. The steps below can't. A coding agent has to hand each one off, to Palantir MCP or to a person.

Each row was checked against the [Python SDK](https://github.com/palantir/foundry-platform-python)'s `develop` branch (commit `9c0d1d5`, release 1.114.0), on the date in its row. When Palantir adds an endpoint, the row moves to the end of this page.

## The gaps

| A coding agent needs to | What the Platform API has | Handoff today | Checked | Evidence |
|---|---|---|---|---|
| Create or change object, link and action types | Reads only: `ObjectType` lists and gets types and their link types, and `ActionType` lists, gets and searches. The v3 Marketplace API (preview) installs a product that already exists, but nothing creates one. | Palantir MCP, or a person in Ontology Manager | 2026-12-02 | pltr's create commands got 404 from every endpoint they tried, and were removed (#216). Upstream request: [palantir/foundry-platform-python#318](https://github.com/palantir/foundry-platform-python/issues/318), open since 2026-01-19. |
| Branch ontology changes, or propose them for review | Nothing. Palantir's docs say ["Platform API requests are not branch-aware"](https://palantir.com/docs/foundry/agents/branching/). | Palantir MCP | 2026-12-02 | Palantir's docs |
| Publish a function | `functions` runs queries and reads value types and versions. | Palantir MCP, or a person | 2026-12-02 | SDK `develop` |
| Create a Developer Console application, with its OAuth client and website hosting | `ThirdPartyApplication.get`, and `Website` to deploy to or undeploy from an application that already exists. `pltr site deploy` works once there is one. | A person in Developer Console | 2026-12-02 | The OSDK spike on 2026-11-08; SDK `develop` |
| Create a code repository | Nothing | A person | 2026-12-02 | The OSDK spike on 2026-11-08; SDK `develop` |
| Create a network egress policy for Data Connection | A connection can refer to policies that already exist (`networkEgressPolicyRids`), but nothing creates one. | A person in Control Panel | 2026-12-02 | The Data Connection trial on 2026-11-11 (#235's `PLAN.md`); SDK `develop` |
| Find out why a Data Connection file import failed | In the trial, the failed import gave no reason through the API. | A person, from the import's page | 2026-11-11 | The Data Connection trial on 2026-11-11 |
| Infer a dataset's schema | `Dataset.put_schema` writes a schema, but nothing infers one. | `pltr dataset schema apply` calls undocumented endpoints, an exception that ADR 0001 records. | 2026-12-02 | ADR 0001 |
| Set a schema on CSV files that have a header row | `DatasetSchema` is only a list of fields, so it can't say that a file has a header. After `put_schema` with `dataframeReader: CSV`, Foundry reads the header row as data: an all-STRING schema shows it as the first row, and typed columns fail to read. | `pltr dataset schema apply`, as above | 2026-12-02 | Tested on the demo stack (#239, #242) |
| Enroll a language model for API use | `language_models` calls Anthropic and OpenAI models, and nothing enrolls one. | `pltr language-models enroll` calls an undocumented endpoint, an exception that ADR 0001 records. | 2026-12-02 | SDK `develop` |
| Read lineage | Nothing | None | 2026-12-02 | [Forum request](https://community.palantir.com/t/expose-resource-lineage-as-a-public-api/6496) |

## For coding agents

When a task needs a step in the table:

1. If Palantir MCP is connected, use it for that step.
2. If it isn't, write an exact spec for a person and wait for them. For an object type, give its properties, their types, the primary key and the backing dataset. For an action, give its parameters and what it edits.
3. Check the result with pltr, for example `pltr context ontology <ontology> --types <ObjectType>` or `pltr assert objects <ontology> <ObjectType> --min-count 1`.

## Checking a row again

Re-check a row against the SDK's `develop` branch before quoting it anywhere. For example, list the public methods of the object type client:

```bash
gh api "repos/palantir/foundry-platform-python/contents/foundry_sdk/v2/ontologies/object_type.py?ref=develop" \
  -q .content | base64 -d | grep -E '^    def [a-z]'
```

Update the row's date and evidence when you do.

## Closed gaps

None yet.
