import os

from app.config import Settings
from app.services.tracing import agent_run_config, configure_langsmith


def test_configure_langsmith_noop_when_disabled():
    settings = Settings()
    settings.langsmith_tracing = False
    settings.langsmith_api_key = "should-not-matter"
    assert configure_langsmith(settings) is False


def test_configure_langsmith_sets_env(monkeypatch):
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
    monkeypatch.delenv("LANGCHAIN_TRACING_V2", raising=False)
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.delenv("LANGCHAIN_API_KEY", raising=False)
    monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)
    monkeypatch.delenv("LANGCHAIN_PROJECT", raising=False)

    settings = Settings()
    settings.langsmith_tracing = True
    settings.langsmith_api_key = "lsv2_pt_test"
    settings.langsmith_project = "bellis-test"
    settings.langsmith_endpoint = ""
    assert configure_langsmith(settings) is True
    assert os.environ["LANGSMITH_TRACING"] == "true"
    assert os.environ["LANGSMITH_API_KEY"] == "lsv2_pt_test"
    assert os.environ["LANGCHAIN_PROJECT"] == "bellis-test"

    # Leave process clean for other tests (autouse fixture also resets).
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.delenv("LANGCHAIN_API_KEY", raising=False)


def test_configure_langsmith_requires_api_key():
    settings = Settings()
    settings.langsmith_tracing = True
    settings.langsmith_api_key = ""
    assert configure_langsmith(settings) is False


def test_agent_run_config_tags_and_metadata():
    config = agent_run_config(
        user_id="user-1",
        mode="anxious_mode",
        safety_mode="normal",
        model="gpt-4o-mini",
        run_name="chat",
        preferred_language="zh",
    )
    assert config["run_name"] == "chat"
    assert "anxious_mode" in config["tags"]
    assert "safety:normal" in config["tags"]
    assert "user:user-1" in config["tags"]
    assert config["metadata"]["user_id"] == "user-1"
    assert config["metadata"]["preferred_language"] == "zh"
