# pltr uses only the Platform API, and hands off what it can't do

pltr's commands call Foundry's public, documented Platform API through Palantir's Python SDK. When a Foundry workflow needs something that API can't do, above all creating object, link and action types, the coding agent hands that step off: to Palantir MCP if it's connected, or otherwise to a person, from a spec the agent writes. pltr doesn't call undocumented endpoints or copy the calls the Foundry UI makes. They change without notice, and an agent can't tell a broken undocumented call from its own mistake. pltr's aim is for Palantir to close the gaps in the Platform API, not to route around them.

## Considered options

- **Copying the UI's calls**, as some third-party CLIs appear to do: rejected for the reasons above. Watching the UI's calls once, to describe a missing endpoint in an upstream request, is fine.
- **Palantir's `foundry` CLI (SuperRepo) for ontology work**: set aside while it is beta and needs Marketplace, which is enterprise-only. Palantir MCP does the same job and is generally available.
- **Wrapping or configuring Palantir MCP inside pltr**: still declined (#134). The skill only tells the agent when to use Palantir MCP.

## Consequences

Two older commands call undocumented endpoints directly, and are labeled as exceptions in their code: `dataset schema apply` (schema inference and foundry-metadata) and `language-models enroll`. They stay until they can be replaced, and no new exceptions are added. `schema apply` can't move to the Platform API yet: `Dataset.put_schema` can't say that a CSV file has a header row, so Foundry reads the header as data (tested on 2026-12-02, #239).
