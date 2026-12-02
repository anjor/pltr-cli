# pltr

pltr is a command-line interface to Palantir Foundry's public Platform API. Coding agents use it to build Foundry workflows from outside Foundry.

## Language

**Coding agent**:
An AI agent, such as Claude Code or Codex, that writes and runs code in a terminal. pltr's main user, with a person supervising it.
_Avoid_: AI, assistant, bot

**Foundry workflow**:
The whole operational chain on Foundry: data landed in datasets, a pipeline that transforms it, ontology objects backed by the result, actions that edit those objects, and an app that people use.
_Avoid_: pipeline (only one link in the chain), workflow (on its own)

**Platform API**:
Foundry's public, documented REST API, which Palantir's Python SDK wraps. It can't create object, link or action types.
_Avoid_: Foundry API, public API

**Palantir MCP**:
Palantir's own MCP server for Foundry. A Foundry admin has to turn it on for the stack.
_Avoid_: Foundry MCP, the MCP

**Handoff**:
A step in a Foundry workflow that the Platform API can't do, which the coding agent passes to Palantir MCP or to a person.
_Avoid_: manual step, UI step
