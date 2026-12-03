## Development tips

The basis of the SDK is https://github.com/palantir/foundry-platform-python. Their main
branch is develop and not main.
This project is a CLI that wraps around the SDK to give a CLI interface.
Before you push, run `uv run python scripts/lint.py` (CI's lint-and-format job, step for step) plus `uv run pytest`, `uv run ruff check .` and `uv run mypy src/pltr` (the `test` job).

## Python guidance

- ALWAYS Use uv for dependency management.
- ALWAYS Use uv to run python scripts.

## General Guidance

1. Be honest about what the SDK supports
2. Remove non-working commands rather than showing confusing errors
3. Focus on excellence in the features that do work
4. Provide clear guidance about the RID-based nature of the API

## Agent skills

### Issue tracker

Issues live in GitHub Issues for anjor/pltr-cli, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
