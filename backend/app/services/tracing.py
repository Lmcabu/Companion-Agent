"""LangSmith tracing setup for the LangGraph agent."""

from __future__ import annotations

import logging
import os
from typing import Any

from app.config import Settings

log = logging.getLogger(__name__)


def configure_langsmith(settings: Settings) -> bool:
    """Apply LangSmith env vars so LangChain/LangGraph auto-trace.

    Returns True when tracing is enabled. Safe to call when disabled.
    """
    if not settings.langsmith_tracing:
        return False
    if not settings.langsmith_api_key:
        log.warning("LANGSMITH_TRACING is on but LANGSMITH_API_KEY is empty — tracing disabled")
        return False

    # Modern LangSmith vars
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
    if settings.langsmith_endpoint:
        os.environ["LANGSMITH_ENDPOINT"] = settings.langsmith_endpoint

    # Legacy aliases still read by some langchain versions
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project
    if settings.langsmith_endpoint:
        os.environ["LANGCHAIN_ENDPOINT"] = settings.langsmith_endpoint

    log.info(
        "LangSmith tracing enabled project=%s endpoint=%s",
        settings.langsmith_project,
        settings.langsmith_endpoint or "default",
    )
    return True


def agent_run_config(
    *,
    user_id: str,
    mode: str,
    safety_mode: str | None,
    model: str,
    run_name: str = "companion_agent",
    preferred_language: str | None = None,
) -> dict[str, Any]:
    """Run config passed to LangGraph invoke / astream_events."""
    tags = ["bellis", "companion_agent", mode, f"user:{user_id}"]
    if safety_mode:
        tags.append(f"safety:{safety_mode}")
    metadata: dict[str, Any] = {
        "user_id": user_id,
        "mode": mode,
        "model": model,
    }
    if safety_mode:
        metadata["safety_mode"] = safety_mode
    if preferred_language:
        metadata["preferred_language"] = preferred_language
    return {
        "run_name": run_name,
        "tags": tags,
        "metadata": metadata,
    }
