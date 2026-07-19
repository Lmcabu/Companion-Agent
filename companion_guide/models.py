"""Pydantic models for the Companion Guide source manifest and extraction metadata."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

from companion_guide.taxonomy import (
    AUTHORITY_TIER_VALUES,
    INTENDED_USE_VALUES,
    TOPIC_VALUES,
    Audience,
    AuthorityTier,
    ExpectedFormat,
    IntendedUse,
    LicenseStatus,
    SourceType,
)


class ManifestError(ValueError):
    """Raised when a source manifest fails structural or uniqueness checks."""


class SourceRecord(BaseModel):
    """One curated document or webpage entry in the acquisition manifest."""

    id: str = Field(..., min_length=1, pattern=r"^[a-z][a-z0-9_]*$")
    title: str = Field(..., min_length=1)
    source_type: SourceType
    url: HttpUrl
    publisher: str = Field(..., min_length=1)
    authors: list[str] = Field(default_factory=list)
    publication_date: date | None = None
    accessed_date: date | None = None
    language: str = Field(default="en", min_length=2)
    topics: list[str] = Field(..., min_length=1)
    audience: list[str] = Field(default_factory=lambda: [Audience.general_public.value])
    authority_tier: AuthorityTier
    license_status: LicenseStatus = LicenseStatus.public_web
    expected_format: ExpectedFormat
    intended_use: IntendedUse = IntendedUse.psychoeducation
    enabled: bool = True
    notes: str = ""
    expected_checksum_sha256: str | None = None
    canonical_url: HttpUrl | None = None

    @field_validator("topics")
    @classmethod
    def topics_must_be_known(cls, value: list[str]) -> list[str]:
        unknown = sorted(set(value) - TOPIC_VALUES)
        if unknown:
            raise ValueError(f"Unknown topic tag(s): {unknown}")
        if len(value) != len(set(value)):
            raise ValueError("Duplicate topic tags are not allowed")
        return value

    @field_validator("audience")
    @classmethod
    def audience_must_be_known(cls, value: list[str]) -> list[str]:
        allowed = {a.value for a in Audience}
        unknown = sorted(set(value) - allowed)
        if unknown:
            raise ValueError(f"Unknown audience value(s): {unknown}")
        return value

    @model_validator(mode="after")
    def format_matches_source_type(self) -> SourceRecord:
        if (
            self.source_type == SourceType.pdf
            and self.expected_format != ExpectedFormat.pdf
        ):
            raise ValueError(f"{self.id}: source_type=pdf requires expected_format=pdf")
        if (
            self.source_type == SourceType.webpage
            and self.expected_format != ExpectedFormat.html
        ):
            raise ValueError(
                f"{self.id}: source_type=webpage requires expected_format=html"
            )
        return self

    def primary_url(self) -> str:
        """Return the preferred URL string for fetching."""
        if self.canonical_url is not None:
            return str(self.canonical_url)
        return str(self.url)


class SourceManifest(BaseModel):
    """Validated collection of source records."""

    version: int = 1
    description: str = ""
    sources: list[SourceRecord]

    @model_validator(mode="after")
    def unique_ids_and_urls(self) -> SourceManifest:
        ids = [s.id for s in self.sources]
        if len(ids) != len(set(ids)):
            dupes = sorted({i for i in ids if ids.count(i) > 1})
            raise ManifestError(f"Duplicate source id(s): {dupes}")

        urls = [s.primary_url() for s in self.sources]
        if len(urls) != len(set(urls)):
            dupes = sorted({u for u in urls if urls.count(u) > 1})
            raise ManifestError(f"Duplicate source URL(s): {dupes}")
        return self

    def filter(
        self,
        *,
        source_id: str | None = None,
        topic: str | None = None,
        enabled_only: bool = True,
        max_sources: int | None = None,
    ) -> list[SourceRecord]:
        """Return sources matching CLI filters."""
        selected = list(self.sources)
        if enabled_only:
            selected = [s for s in selected if s.enabled]
        if source_id:
            selected = [s for s in selected if s.id == source_id]
            if not selected:
                raise ManifestError(f"No source found with id={source_id!r}")
        if topic:
            if topic not in TOPIC_VALUES:
                raise ManifestError(
                    f"Unknown topic {topic!r}. Known topics: {sorted(TOPIC_VALUES)}"
                )
            selected = [s for s in selected if topic in s.topics]
        if max_sources is not None:
            if max_sources < 0:
                raise ManifestError("--max-sources must be >= 0")
            selected = selected[:max_sources]
        return selected


class ExtractionMetadata(BaseModel):
    """Sidecar metadata written beside each extracted document."""

    source_id: str
    title: str
    canonical_url: str
    publisher: str
    authors: list[str] = Field(default_factory=list)
    topics: list[str]
    intended_use: str
    authority_tier: str
    language: str
    retrieved_at: str
    checksum_sha256: str
    content_type: str | None = None
    page_count: int | None = None
    character_count: int
    word_count: int
    extraction_method: str
    raw_path: str
    markdown_path: str | None = None
    text_path: str
    warnings: list[str] = Field(default_factory=list)
    requires_ocr: bool = False
    rejected: bool = False
    rejection_reason: str | None = None

    @field_validator("intended_use")
    @classmethod
    def intended_use_known(cls, value: str) -> str:
        if value not in INTENDED_USE_VALUES:
            raise ValueError(f"Unknown intended_use: {value}")
        return value

    @field_validator("authority_tier")
    @classmethod
    def authority_tier_known(cls, value: str) -> str:
        if value not in AUTHORITY_TIER_VALUES:
            raise ValueError(f"Unknown authority_tier: {value}")
        return value


class FetchRecord(BaseModel):
    """Machine-readable record for one fetch attempt."""

    source_id: str
    title: str
    requested_url: str
    final_url: str | None = None
    status: str  # success | skipped | dry_run | rejected | error
    http_status: int | None = None
    content_type: str | None = None
    byte_size: int | None = None
    checksum_sha256: str | None = None
    raw_path: str | None = None
    retrieved_at: str
    redirected: bool = False
    error: str | None = None
    warnings: list[str] = Field(default_factory=list)


def load_manifest(path: Path | str) -> SourceManifest:
    """Load and validate a YAML source manifest."""
    manifest_path = Path(path)
    if not manifest_path.is_file():
        raise ManifestError(f"Manifest not found: {manifest_path}")

    raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ManifestError("Manifest root must be a mapping")
    if "sources" not in raw:
        raise ManifestError("Manifest must contain a top-level 'sources' list")

    try:
        return SourceManifest.model_validate(raw)
    except Exception as exc:  # noqa: BLE001 — wrap for actionable CLI errors
        raise ManifestError(f"Invalid manifest {manifest_path}: {exc}") from exc


def dump_json(model: BaseModel) -> dict[str, Any]:
    """Serialize a pydantic model to a JSON-compatible dict."""
    return model.model_dump(mode="json")


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp."""
    return datetime.now().astimezone().isoformat()
