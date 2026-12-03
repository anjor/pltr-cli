"""`pltr init`: check auth, then write the pltr section of CLAUDE.md (#199)."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from pltr.cli import app
from tests.test_auth.fakes import (
    GET_CURRENT_USER_PATH,
    USER_JSON,
    FakeFoundryHttp,
    FakeKeyring,
)
from tests.test_commands.test_verify import add_profile, token_profile

runner = CliRunner()

HOST = "stack.example.com"


@pytest.fixture(autouse=True)
def isolated_config(tmp_path: Path, monkeypatch) -> None:
    for name in ("PLTR_PROFILE", "PLTR_FORMAT", "FOUNDRY_HOST", "FOUNDRY_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg-config"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))


@pytest.fixture
def repo(tmp_path: Path, monkeypatch) -> Path:
    path = tmp_path / "repo"
    path.mkdir()
    monkeypatch.chdir(path)
    return path


@pytest.fixture
def fake_http(monkeypatch) -> FakeFoundryHttp:
    fake = FakeFoundryHttp().install(monkeypatch)
    fake.route("GET", GET_CURRENT_USER_PATH, body=USER_JSON)
    return fake


@pytest.fixture
def env_auth(monkeypatch, fake_http) -> None:
    monkeypatch.setenv("FOUNDRY_HOST", HOST)
    monkeypatch.setenv("FOUNDRY_TOKEN", "secret-token-value")


@pytest.fixture
def fake_keyring_profile(monkeypatch, fake_http) -> None:
    keyring = FakeKeyring().install(monkeypatch)
    add_profile(keyring, "work", token_profile("profile-token"))


def init(*args: str):
    return runner.invoke(app, ["init", *args, "--format", "json"])


def sections(text: str) -> int:
    assert text.count("<!-- pltr:begin -->") == text.count("<!-- pltr:end -->")
    return text.count("<!-- pltr:begin -->")


def test_writes_a_new_claude_md(repo: Path, env_auth) -> None:
    result = init("--ontology", "my-ontology", "--path", "/Space/P/a", "--path", "/S/b")
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["section"] == "created"
    text = (repo / "CLAUDE.md").read_text()
    assert f"- Host: `{HOST}`" in text
    assert "the `FOUNDRY_HOST` and `FOUNDRY_TOKEN` environment variables" in text
    assert "- Ontology: `my-ontology`" in text
    assert "  - `/Space/P/a`\n  - `/S/b`\n" in text
    assert "plugin/skills/pltr/SKILL.md" in text
    assert "secret-token-value" not in text
    assert not (repo / "AGENTS.md").exists()


def test_running_twice_keeps_one_section(repo: Path, env_auth) -> None:
    (repo / "CLAUDE.md").write_text("# My app\n\nRun npm test.\n")
    assert json.loads(init("--ontology", "old").stdout)["section"] == "added"
    result = init("--ontology", "new")
    assert json.loads(result.stdout)["section"] == "replaced"
    text = (repo / "CLAUDE.md").read_text()
    assert sections(text) == 1
    assert text.startswith("# My app\n\nRun npm test.\n\n<!-- pltr:begin -->")
    assert "`new`" in text and "`old`" not in text


def test_keeps_text_after_the_section(repo: Path, env_auth) -> None:
    init()
    path = repo / "CLAUDE.md"
    path.write_text(path.read_text() + "\n## Later notes\n")
    init("--ontology", "x")
    text = path.read_text()
    assert sections(text) == 1 and text.endswith(
        "<!-- pltr:end -->\n\n## Later notes\n"
    )


def test_uses_agents_md_when_only_it_exists(repo: Path, env_auth) -> None:
    (repo / "AGENTS.md").write_text("# Agents\n")
    assert init().exit_code == 0
    assert sections((repo / "AGENTS.md").read_text()) == 1
    assert not (repo / "CLAUDE.md").exists()


def test_prefers_the_file_that_has_the_section(repo: Path, env_auth) -> None:
    (repo / "AGENTS.md").write_text("# Agents\n")
    init()
    (repo / "CLAUDE.md").write_text("# Claude\n")
    init()
    assert sections((repo / "AGENTS.md").read_text()) == 1
    assert sections((repo / "CLAUDE.md").read_text()) == 0


def test_records_the_profile_name_not_the_token(
    repo: Path, monkeypatch, fake_keyring_profile
) -> None:
    result = init("--profile", "work")
    assert result.exit_code == 0, result.output
    text = (repo / "CLAUDE.md").read_text()
    assert "- Profile: `work`. Pass `--profile work`" in text
    assert "profile-token" not in text


def test_unmatched_markers_are_a_usage_error(repo: Path, env_auth) -> None:
    (repo / "CLAUDE.md").write_text("<!-- pltr:begin -->\nhalf a section\n")
    result = init()
    assert result.exit_code == 2
    assert "unmatched" in result.stderr
    assert (repo / "CLAUDE.md").read_text() == "<!-- pltr:begin -->\nhalf a section\n"


def test_bad_profile_says_whats_missing_and_writes_nothing(repo: Path) -> None:
    result = init("--profile", "nope")
    assert result.exit_code == 3
    error = json.loads(result.stderr.strip().splitlines()[-1])
    assert error["type"] == "auth_error"
    assert "Profile 'nope' not found" in error["message"]
    assert not (repo / "CLAUDE.md").exists()


def test_no_credentials_says_whats_missing(repo: Path) -> None:
    result = init()
    assert result.exit_code == 3
    assert "FOUNDRY_HOST" in result.stderr
    assert not (repo / "CLAUDE.md").exists()
