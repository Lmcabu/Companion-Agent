"""HTTP fetch pipeline for Companion Guide sources.

Respects timeouts, limited retries with exponential backoff, and does not
bypass paywalls, authentication, or access controls.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from companion_guide.hashing import sha256_bytes
from companion_guide.models import FetchRecord, SourceRecord, utc_now_iso
from companion_guide.paths import CorpusPaths, relative_to_repo
from companion_guide.taxonomy import ExpectedFormat, SourceType

logger = logging.getLogger(__name__)

DEFAULT_USER_AGENT = (
    "CompanionAgent-CompanionGuide/0.1 "
    "(+https://github.com/local/companion-agent; research corpus acquisition)"
)
DEFAULT_TIMEOUT_SEC = 30
DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_BASE_SEC = 1.5
SLEEP_BETWEEN_SOURCES_SEC = 1.0
MAX_HTML_BYTES = 5 * 1024 * 1024
MAX_PDF_BYTES = 30 * 1024 * 1024

PDF_MAGIC = b"%PDF-"
HTML_HINTS = (b"<!doctype html", b"<html", b"<head", b"<body")


class FetchError(RuntimeError):
    """Raised when a source cannot be fetched or fails content checks."""


@dataclass
class FetchResult:
    """In-memory result of a successful HTTP download."""

    body: bytes
    final_url: str
    http_status: int
    content_type: str | None
    redirected: bool


def detect_content_kind(content_type: str | None, body: bytes, url: str) -> str:
    """Infer pdf vs html from headers, magic bytes, or URL suffix."""
    ct = (content_type or "").lower()
    head = body[:256].lstrip().lower()

    if "pdf" in ct or body[:5] == PDF_MAGIC:
        return "pdf"
    if any(h in head for h in HTML_HINTS) or "html" in ct or "text/" in ct:
        return "html"
    if url.lower().endswith(".pdf"):
        return "pdf"
    if body[:5] == PDF_MAGIC:
        return "pdf"
    return "unknown"


def is_html_masquerading_as_pdf(body: bytes, expected: ExpectedFormat) -> bool:
    """Detect HTML error/login pages saved with a PDF expectation."""
    if expected != ExpectedFormat.pdf:
        return False
    if body[:5] == PDF_MAGIC:
        return False
    head = body[:512].lstrip().lower()
    return any(h in head for h in HTML_HINTS) or b"<html" in head


def http_get(
    url: str,
    *,
    timeout: float,
    user_agent: str,
    max_retries: int = DEFAULT_MAX_RETRIES,
    opener: Callable[..., object] | None = None,
) -> FetchResult:
    """GET a URL with retries and exponential backoff.

    ``opener`` is injectable for tests; when omitted, urllib is used.
    """
    last_error: Exception | None = None
    open_fn = opener or urlopen

    for attempt in range(max_retries + 1):
        request = Request(
            url,
            headers={
                "User-Agent": user_agent,
                "Accept": (
                    "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8"
                ),
                "Accept-Language": "en-US,en;q=0.9",
            },
            method="GET",
        )
        try:
            with open_fn(request, timeout=timeout) as response:  # type: ignore[operator]
                status = getattr(response, "status", None) or response.getcode()
                final_url = getattr(response, "geturl", lambda: url)()
                headers = getattr(response, "headers", {})
                content_type = None
                if headers is not None:
                    content_type = headers.get("Content-Type") or headers.get(
                        "content-type"
                    )
                body = response.read()
                redirected = str(final_url).rstrip("/") != url.rstrip("/")
                if int(status) >= 400:
                    raise FetchError(f"HTTP {status} for {url}")
                return FetchResult(
                    body=body,
                    final_url=str(final_url),
                    http_status=int(status),
                    content_type=content_type,
                    redirected=redirected,
                )
        except (HTTPError, URLError, TimeoutError, FetchError, OSError) as exc:
            last_error = exc
            if attempt >= max_retries:
                break
            sleep_for = DEFAULT_BACKOFF_BASE_SEC * (2**attempt)
            logger.warning(
                "Fetch attempt %s/%s failed for %s (%s); retrying in %.1fs",
                attempt + 1,
                max_retries + 1,
                url,
                exc,
                sleep_for,
            )
            time.sleep(sleep_for)

    raise FetchError(f"Failed to fetch {url}: {last_error}") from last_error


def fetch_source(
    source: SourceRecord,
    paths: CorpusPaths,
    *,
    force: bool = False,
    dry_run: bool = False,
    timeout: float = DEFAULT_TIMEOUT_SEC,
    user_agent: str = DEFAULT_USER_AGENT,
    opener: Callable[..., object] | None = None,
) -> FetchRecord:
    """Fetch one source and persist the raw bytes when successful."""
    retrieved_at = utc_now_iso()
    requested_url = source.primary_url()
    expected_ext = ".pdf" if source.expected_format == ExpectedFormat.pdf else ".html"
    dest = paths.raw_path_for(source.id, expected_ext)

    if dest.exists() and not force and not dry_run:
        existing = dest.read_bytes()
        checksum = sha256_bytes(existing)
        logger.info(
            "Skipping unchanged existing file for %s (%s)", source.id, dest.name
        )
        return FetchRecord(
            source_id=source.id,
            title=source.title,
            requested_url=requested_url,
            final_url=requested_url,
            status="skipped",
            http_status=None,
            content_type=None,
            byte_size=len(existing),
            checksum_sha256=checksum,
            raw_path=relative_to_repo(dest),
            retrieved_at=retrieved_at,
            redirected=False,
            warnings=["Existing raw file kept; use --force to re-download"],
        )

    if dry_run:
        logger.info("[dry-run] Would fetch %s from %s", source.id, requested_url)
        return FetchRecord(
            source_id=source.id,
            title=source.title,
            requested_url=requested_url,
            final_url=None,
            status="dry_run",
            retrieved_at=retrieved_at,
        )

    try:
        result = http_get(
            requested_url,
            timeout=timeout,
            user_agent=user_agent,
            opener=opener,
        )
    except FetchError as exc:
        logger.error("Fetch failed for %s: %s", source.id, exc)
        return FetchRecord(
            source_id=source.id,
            title=source.title,
            requested_url=requested_url,
            status="error",
            retrieved_at=retrieved_at,
            error=str(exc),
        )

    warnings: list[str] = []
    if result.redirected:
        warnings.append(f"Redirected to {result.final_url}")

    if is_html_masquerading_as_pdf(result.body, source.expected_format):
        rejected = paths.rejected_path_for(source.id, ".html")
        rejected.write_bytes(result.body)
        msg = "Expected PDF but received HTML (likely error/login page)"
        logger.error("%s: %s", source.id, msg)
        return FetchRecord(
            source_id=source.id,
            title=source.title,
            requested_url=requested_url,
            final_url=result.final_url,
            status="rejected",
            http_status=result.http_status,
            content_type=result.content_type,
            byte_size=len(result.body),
            checksum_sha256=sha256_bytes(result.body),
            raw_path=relative_to_repo(rejected),
            retrieved_at=retrieved_at,
            redirected=result.redirected,
            error=msg,
            warnings=warnings,
        )

    kind = detect_content_kind(result.content_type, result.body, result.final_url)
    max_bytes = MAX_PDF_BYTES if kind == "pdf" else MAX_HTML_BYTES
    if len(result.body) > max_bytes:
        msg = f"Response too large ({len(result.body)} bytes > {max_bytes})"
        return FetchRecord(
            source_id=source.id,
            title=source.title,
            requested_url=requested_url,
            final_url=result.final_url,
            status="rejected",
            http_status=result.http_status,
            content_type=result.content_type,
            byte_size=len(result.body),
            retrieved_at=retrieved_at,
            redirected=result.redirected,
            error=msg,
            warnings=warnings,
        )

    if source.source_type == SourceType.pdf and kind not in ("pdf", "unknown"):
        warnings.append(f"Content kind detected as {kind!r} for PDF source")
    if source.source_type == SourceType.webpage and kind == "pdf":
        warnings.append("Webpage source returned PDF bytes")

    # Choose destination from detected kind when safe.
    if kind == "pdf" or source.expected_format == ExpectedFormat.pdf:
        dest = paths.raw_path_for(source.id, ".pdf")
    else:
        dest = paths.raw_path_for(source.id, ".html")

    if source.expected_checksum_sha256:
        actual = sha256_bytes(result.body)
        if actual != source.expected_checksum_sha256.lower():
            msg = (
                f"Checksum mismatch: expected "
                f"{source.expected_checksum_sha256}, got {actual}"
            )
            rejected = paths.rejected_path_for(source.id, dest.suffix)
            rejected.write_bytes(result.body)
            return FetchRecord(
                source_id=source.id,
                title=source.title,
                requested_url=requested_url,
                final_url=result.final_url,
                status="rejected",
                http_status=result.http_status,
                content_type=result.content_type,
                byte_size=len(result.body),
                checksum_sha256=actual,
                raw_path=relative_to_repo(rejected),
                retrieved_at=retrieved_at,
                redirected=result.redirected,
                error=msg,
                warnings=warnings,
            )

    paths.ensure()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(result.body)
    checksum = sha256_bytes(result.body)
    logger.info(
        "Saved %s (%d bytes, %s) -> %s",
        source.id,
        len(result.body),
        result.content_type or kind,
        dest.name,
    )

    return FetchRecord(
        source_id=source.id,
        title=source.title,
        requested_url=requested_url,
        final_url=result.final_url,
        status="success",
        http_status=result.http_status,
        content_type=result.content_type,
        byte_size=len(result.body),
        checksum_sha256=checksum,
        raw_path=relative_to_repo(dest),
        retrieved_at=retrieved_at,
        redirected=result.redirected,
        warnings=warnings,
    )


def run_fetch(
    sources: list[SourceRecord],
    paths: CorpusPaths,
    *,
    force: bool = False,
    dry_run: bool = False,
    timeout: float = DEFAULT_TIMEOUT_SEC,
    user_agent: str = DEFAULT_USER_AGENT,
    sleep_between: float = SLEEP_BETWEEN_SOURCES_SEC,
    opener: Callable[..., object] | None = None,
) -> list[FetchRecord]:
    """Fetch many sources sequentially; continue after individual failures."""
    paths.ensure()
    records: list[FetchRecord] = []
    for index, source in enumerate(sources):
        record = fetch_source(
            source,
            paths,
            force=force,
            dry_run=dry_run,
            timeout=timeout,
            user_agent=user_agent,
            opener=opener,
        )
        records.append(record)
        if (
            sleep_between > 0
            and not dry_run
            and index < len(sources) - 1
            and record.status not in {"skipped", "dry_run"}
        ):
            time.sleep(sleep_between)
    return records


def write_acquisition_report(records: list[FetchRecord], report_path: Path) -> Path:
    """Write a machine-readable JSON acquisition report."""
    import json

    report_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": utc_now_iso(),
        "total": len(records),
        "counts": {
            "success": sum(1 for r in records if r.status == "success"),
            "skipped": sum(1 for r in records if r.status == "skipped"),
            "dry_run": sum(1 for r in records if r.status == "dry_run"),
            "rejected": sum(1 for r in records if r.status == "rejected"),
            "error": sum(1 for r in records if r.status == "error"),
        },
        "records": [r.model_dump(mode="json") for r in records],
    }
    report_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report_path
