"""Corpus validation for Companion Guide Phase 1 acquisitions."""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from companion_guide.hashing import is_highly_repetitive, text_similarity
from companion_guide.models import (
    ExtractionMetadata,
    ManifestError,
    SourceManifest,
    load_manifest,
    utc_now_iso,
)
from companion_guide.paths import CorpusPaths
from companion_guide.quality import looks_like_access_wall
from companion_guide.taxonomy import (
    AUTHORITY_TIER_VALUES,
    CRISIS_OR_ABUSE_USES,
    TOPIC_VALUES,
    IntendedUse,
)

logger = logging.getLogger(__name__)

MIN_CHARS = 200
NEAR_DUP_THRESHOLD = 0.92


@dataclass
class ValidationIssue:
    """One actionable validation finding."""

    severity: str  # error | warning | info
    code: str
    message: str
    source_id: str | None = None


@dataclass
class ValidationReport:
    """Structured corpus validation outcome."""

    generated_at: str
    manifest_path: str
    source_count: int
    enabled_count: int
    issues: list[ValidationIssue] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "warning")


def _load_metadata(paths: CorpusPaths) -> dict[str, ExtractionMetadata]:
    loaded: dict[str, ExtractionMetadata] = {}
    if not paths.metadata.is_dir():
        return loaded
    for path in sorted(paths.metadata.glob("*.json")):
        try:
            loaded[path.stem] = ExtractionMetadata.model_validate_json(
                path.read_text(encoding="utf-8")
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not parse metadata %s: %s", path, exc)
    return loaded


def _load_acquisition_errors(paths: CorpusPaths) -> set[str]:
    report = paths.reports / "acquisition_report.json"
    failed: set[str] = set()
    if not report.is_file():
        return failed
    try:
        payload = json.loads(report.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return failed
    for record in payload.get("records", []):
        if record.get("status") in {"error", "rejected"}:
            failed.add(record.get("source_id", ""))
    return failed


def validate_corpus(
    manifest: SourceManifest,
    paths: CorpusPaths,
    *,
    manifest_path: str = "",
) -> ValidationReport:
    """Run structural and content-quality checks over the corpus."""
    issues: list[ValidationIssue] = []
    enabled = [s for s in manifest.sources if s.enabled]
    metadata = _load_metadata(paths)
    failed_downloads = _load_acquisition_errors(paths)

    # Duplicate IDs / URLs already enforced by SourceManifest, but re-state
    # for the human report if somehow bypassed.
    ids = [s.id for s in manifest.sources]
    if len(ids) != len(set(ids)):
        issues.append(
            ValidationIssue(
                "error",
                "duplicate_source_id",
                f"Duplicate source IDs in manifest: "
                f"{sorted({i for i in ids if ids.count(i) > 1})}",
            )
        )

    urls = [s.primary_url() for s in manifest.sources]
    if len(urls) != len(set(urls)):
        issues.append(
            ValidationIssue(
                "error",
                "duplicate_url",
                f"Duplicate URLs in manifest: "
                f"{sorted({u for u in urls if urls.count(u) > 1})}",
            )
        )

    checksum_index: dict[str, list[str]] = defaultdict(list)
    text_by_id: dict[str, str] = {}

    for source in enabled:
        sid = source.id
        if not source.topics:
            issues.append(
                ValidationIssue(
                    "error",
                    "missing_topics",
                    "Source has no topic tags",
                    sid,
                )
            )
        else:
            unknown = sorted(set(source.topics) - TOPIC_VALUES)
            if unknown:
                issues.append(
                    ValidationIssue(
                        "error",
                        "unknown_topics",
                        f"Unknown topic tags: {unknown}",
                        sid,
                    )
                )

        if source.authority_tier.value not in AUTHORITY_TIER_VALUES:
            issues.append(
                ValidationIssue(
                    "error",
                    "invalid_authority_tier",
                    f"Invalid authority_tier: {source.authority_tier}",
                    sid,
                )
            )

        if source.intended_use in CRISIS_OR_ABUSE_USES:
            issues.append(
                ValidationIssue(
                    "info",
                    "sensitive_intended_use",
                    (
                        f"intended_use={source.intended_use.value} — "
                        "retrieve only with crisis/abuse safety logic"
                    ),
                    sid,
                )
            )

        raw_pdf = paths.raw_path_for(sid, ".pdf")
        raw_html = paths.raw_path_for(sid, ".html")
        has_raw = raw_pdf.is_file() or raw_html.is_file()
        if not has_raw:
            severity = "warning" if sid in failed_downloads else "warning"
            issues.append(
                ValidationIssue(
                    severity,
                    "missing_raw",
                    "Enabled source has no downloaded raw file",
                    sid,
                )
            )
            if sid in failed_downloads:
                issues.append(
                    ValidationIssue(
                        "error",
                        "failed_download",
                        "Acquisition report marks this source as failed/rejected",
                        sid,
                    )
                )
            continue

        meta = metadata.get(sid)
        if meta is None:
            issues.append(
                ValidationIssue(
                    "warning",
                    "missing_metadata",
                    "Raw file exists but extraction metadata is missing",
                    sid,
                )
            )
            continue

        if meta.rejected:
            issues.append(
                ValidationIssue(
                    "error",
                    "extraction_rejected",
                    meta.rejection_reason or "Extraction marked rejected",
                    sid,
                )
            )

        if meta.requires_ocr:
            issues.append(
                ValidationIssue(
                    "warning",
                    "requires_ocr",
                    "PDF appears image-only; OCR needed for manual review",
                    sid,
                )
            )

        if meta.warnings:
            for warning in meta.warnings:
                issues.append(
                    ValidationIssue(
                        "warning",
                        "extraction_warning",
                        warning,
                        sid,
                    )
                )

        if meta.character_count < MIN_CHARS and not meta.requires_ocr:
            issues.append(
                ValidationIssue(
                    "error",
                    "too_short",
                    f"Extracted text too short ({meta.character_count} chars)",
                    sid,
                )
            )

        text_path = paths.text_path_for(sid)
        if text_path.is_file():
            text = text_path.read_text(encoding="utf-8")
            text_by_id[sid] = text
            if looks_like_access_wall(text):
                issues.append(
                    ValidationIssue(
                        "error",
                        "access_wall",
                        "Extracted text looks like login/paywall/access-denied",
                        sid,
                    )
                )
            if is_highly_repetitive(text):
                issues.append(
                    ValidationIssue(
                        "warning",
                        "repetitive_text",
                        "Extracted text is highly repetitive (possible chrome)",
                        sid,
                    )
                )
            # Rough language check: expect Latin letters for English sources.
            if source.language.startswith("en"):
                letters = sum(1 for ch in text if ch.isalpha())
                ascii_letters = sum(1 for ch in text if ("a" <= ch.lower() <= "z"))
                if letters > 100 and ascii_letters / max(letters, 1) < 0.5:
                    issues.append(
                        ValidationIssue(
                            "warning",
                            "language_mismatch",
                            "Source language is English but text looks non-Latin",
                            sid,
                        )
                    )

        if meta.checksum_sha256:
            checksum_index[meta.checksum_sha256].append(sid)

        if meta.content_type and meta.content_type not in {
            "application/pdf",
            "text/html",
            "text/html; charset=utf-8",
        }:
            # Allow charset variants.
            base = meta.content_type.split(";")[0].strip().lower()
            if base not in {"application/pdf", "text/html", "application/xhtml+xml"}:
                issues.append(
                    ValidationIssue(
                        "warning",
                        "unsupported_content_type",
                        f"Unexpected content_type: {meta.content_type}",
                        sid,
                    )
                )

    for checksum, source_ids in checksum_index.items():
        if len(source_ids) > 1:
            issues.append(
                ValidationIssue(
                    "error",
                    "duplicate_file_hash",
                    f"Identical file checksum {checksum[:12]}… for {source_ids}",
                )
            )

    # Near-duplicate text check (pairwise among shorter set).
    ids_with_text = sorted(text_by_id)
    for i, left in enumerate(ids_with_text):
        for right in ids_with_text[i + 1 :]:
            score = text_similarity(text_by_id[left], text_by_id[right])
            if score >= NEAR_DUP_THRESHOLD:
                issues.append(
                    ValidationIssue(
                        "warning",
                        "near_duplicate_text",
                        f"{left} ≈ {right} (similarity={score:.2f})",
                    )
                )

    # Safety flag: general_support must not be crisis/abuse.
    for source in enabled:
        if source.intended_use == IntendedUse.general_support and any(
            t
            in {
                "crisis_recognition",
                "suicide_and_self_harm_safety",
                "domestic_abuse_awareness",
            }
            for t in source.topics
        ):
            issues.append(
                ValidationIssue(
                    "error",
                    "unsafe_classification",
                    "Crisis/abuse topics must not use intended_use=general_support",
                    source.id,
                )
            )

    stats = {
        "manifest_sources": len(manifest.sources),
        "enabled_sources": len(enabled),
        "metadata_files": len(metadata),
        "raw_pdf_files": len(list(paths.raw_pdf.glob("*.pdf")))
        if paths.raw_pdf.is_dir()
        else 0,
        "raw_html_files": len(list(paths.raw_html.glob("*.html")))
        if paths.raw_html.is_dir()
        else 0,
        "extracted_text_files": len(list(paths.extracted_text.glob("*.txt")))
        if paths.extracted_text.is_dir()
        else 0,
        "error_count": sum(1 for i in issues if i.severity == "error"),
        "warning_count": sum(1 for i in issues if i.severity == "warning"),
        "info_count": sum(1 for i in issues if i.severity == "info"),
    }

    return ValidationReport(
        generated_at=utc_now_iso(),
        manifest_path=manifest_path,
        source_count=len(manifest.sources),
        enabled_count=len(enabled),
        issues=issues,
        stats=stats,
    )


def report_to_dict(report: ValidationReport) -> dict[str, Any]:
    """Serialize a validation report to JSON-compatible data."""
    return {
        "generated_at": report.generated_at,
        "manifest_path": report.manifest_path,
        "source_count": report.source_count,
        "enabled_count": report.enabled_count,
        "stats": report.stats,
        "issues": [
            {
                "severity": i.severity,
                "code": i.code,
                "message": i.message,
                "source_id": i.source_id,
            }
            for i in report.issues
        ],
    }


def report_to_markdown(report: ValidationReport) -> str:
    """Render a human-readable Markdown validation report."""
    lines = [
        "# Companion Guide Corpus Validation",
        "",
        f"- Generated: `{report.generated_at}`",
        f"- Manifest: `{report.manifest_path}`",
        f"- Sources: **{report.source_count}** (enabled: **{report.enabled_count}**)",
        f"- Errors: **{report.error_count}**",
        f"- Warnings: **{report.warning_count}**",
        "",
        "## Stats",
        "",
    ]
    for key, value in report.stats.items():
        lines.append(f"- `{key}`: {value}")

    lines.extend(["", "## Issues", ""])
    if not report.issues:
        lines.append("_No issues found._")
    else:
        lines.append("| Severity | Code | Source | Message |")
        lines.append("|---|---|---|---|")
        for issue in report.issues:
            sid = issue.source_id or "—"
            msg = issue.message.replace("|", "\\|")
            lines.append(f"| {issue.severity} | `{issue.code}` | `{sid}` | {msg} |")

    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- Crisis and abuse sources are reference material only.",
            "- Do not treat them as ordinary conversational style examples.",
            "- Phase 1 does not embed or retrieve content.",
            "",
        ]
    )
    return "\n".join(lines)


def write_validation_reports(
    report: ValidationReport, paths: CorpusPaths
) -> tuple[Path, Path]:
    """Write JSON and Markdown validation reports."""
    paths.ensure()
    json_path = paths.reports / "corpus_validation.json"
    md_path = paths.reports / "corpus_validation.md"
    json_path.write_text(
        json.dumps(report_to_dict(report), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(report_to_markdown(report), encoding="utf-8")
    return json_path, md_path


def validate_manifest_file(manifest_path: Path) -> SourceManifest:
    """Load a manifest or raise ManifestError."""
    return load_manifest(manifest_path)


def run_validation(manifest_path: Path, paths: CorpusPaths) -> ValidationReport:
    """Load manifest and validate the on-disk corpus."""
    try:
        manifest = load_manifest(manifest_path)
    except ManifestError:
        raise
    return validate_corpus(manifest, paths, manifest_path=str(manifest_path.as_posix()))
