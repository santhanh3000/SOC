from __future__ import annotations

from core.config import Settings


def test_settings_defaults(monkeypatch):
    for key in ("ENVIRONMENT", "REPLAY_MODE", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    settings = Settings(_env_file=None)
    assert settings.environment == "dev"
    assert settings.replay_mode is False
    assert settings.anthropic_api_key is None


def test_settings_reads_env_and_redacts_secret(monkeypatch):
    monkeypatch.setenv("REPLAY_MODE", "true")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-123")
    settings = Settings(_env_file=None)
    assert settings.replay_mode is True
    assert settings.anthropic_api_key.get_secret_value() == "sk-test-123"
    # SecretStr keeps the value out of logs / repr (CLAUDE.md §7).
    assert "sk-test-123" not in repr(settings)
