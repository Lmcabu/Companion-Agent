#!/usr/bin/env python3
"""Fetch public sources from source_manifest and write raw files + extracted text."""

from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import fitz  # PyMuPDF
import requests
from bs4 import BeautifulSoup, Comment
from tqdm import tqdm

from source_manifest import SOURCES, SourceEntry

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
RAW_TEXT_DIR = DATA_DIR / "raw_text"
METADATA_PATH = DATA_DIR / "fetch_metadata.jsonl"
ERRORS_PATH = DATA_DIR / "fetch_errors.jsonl"

USER_AGENT = (
    "CompanionAgent-RAG-Ingestion/0.1 "
    "(learning exercise; contact: local-dev)"
)
REQUEST_TIMEOUT_SEC = 45
SLEEP_BETWEEN_REQUESTS_SEC = 1.5
MAX_HTML_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_PDF_BYTES = 25 * 1024 * 1024  # 25 MB

_STRIP_TAGS = frozenset(
    {
        "script",
        "style",
        "noscript",
        "nav",
        "footer",
        "header",
        "form",
        "iframe",
        "svg",
        "aside",
        "menu",
        "button",
        "input",
        "select",
        "textarea",
        "label",
        "meta",
        "link",
    }
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def ensure_dirs() -> None:
    """Create output directories if missing."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    RAW_TEXT_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_whitespace(text: str) -> str:
    """Collapse runs of whitespace and trim lines."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def detect_content_kind(content_type: str | None, body: bytes, url: str) -> str:
    """Infer pdf vs html from headers, magic bytes, or URL."""
    ct = (content_type or "").lower()
    if "pdf" in ct or body[:5] == b"%PDF-":
        return "pdf"
    if "html" in ct or "text/" in ct or body.lstrip()[:1] in (b"<", b"{"):
        return "html"
    if url.lower().endswith(".pdf"):
        return "pdf"
    return "unknown"


def fetch_url(url: str) -> tuple[bytes, str | None, int]:
    """GET a URL with a polite User-Agent. Returns (body, content_type, status_code)."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
    response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT_SEC)
    response.raise_for_status()
    return response.content, response.headers.get("Content-Type"), response.status_code


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract plain text from PDF bytes using PyMuPDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        parts: list[str] = []
        for page in doc:
            parts.append(page.get_text("text"))
        return normalize_whitespace("\n\n".join(parts))
    finally:
        doc.close()


def clean_web_text(soup: BeautifulSoup) -> str:
    """Remove boilerplate tags and return normalized visible text."""
    for tag_name in _STRIP_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()

    # Prefer main/article content when present.
    root = (
        soup.find("main")
        or soup.find("article")
        or soup.find("div", role="main")
        or soup.body
        or soup
    )

    lines: list[str] = []
    for element in root.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li"]):
        chunk = element.get_text(" ", strip=True)
        if not chunk:
            continue
        if element.name.startswith("h"):
            lines.append(f"\n{chunk}\n")
        else:
            lines.append(chunk)

    if not lines:
        lines = [root.get_text("\n", strip=True)]

    return normalize_whitespace("\n".join(lines))


def extract_html_text(html_bytes: bytes) -> str:
    """Parse HTML and extract cleaned readable text."""
    encoding = "utf-8"
    try:
        html = html_bytes.decode(encoding)
    except UnicodeDecodeError:
        html = html_bytes.decode("latin-1", errors="replace")

    soup = BeautifulSoup(html, "html.parser")
    return clean_web_text(soup)


def raw_extension(source_type: str, detected_type: str) -> str:
    if source_type == "pdf" or detected_type == "pdf":
        return ".pdf"
    return ".html"


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def fetch_one(source: SourceEntry) -> dict[str, Any]:
    """Fetch, save raw file, extract text, and return a metadata record."""
    source_id = source["id"]
    url = source["url"]
    expected_type = source["source_type"]

    body, content_type, status_code = fetch_url(url)
    byte_length = len(body)
    detected_type = detect_content_kind(content_type, body, url)

    max_bytes = MAX_PDF_BYTES if detected_type == "pdf" else MAX_HTML_BYTES
    if byte_length > max_bytes:
        raise ValueError(
            f"Response too large ({byte_length} bytes > {max_bytes} byte limit)"
        )

    ext = raw_extension(expected_type, detected_type)
    raw_path = RAW_DIR / f"{source_id}{ext}"
    raw_path.write_bytes(body)

    if detected_type == "pdf" or ext == ".pdf":
        text = extract_pdf_text(body)
    elif detected_type in ("html", "unknown"):
        text = extract_html_text(body)
    else:
        raise ValueError(f"Unsupported detected content type: {detected_type}")

    text_path = RAW_TEXT_DIR / f"{source_id}.txt"
    text_path.write_text(text, encoding="utf-8")

    fetched_at = datetime.now(timezone.utc).isoformat()

    return {
        "id": source_id,
        "title": source["title"],
        "url": url,
        "source_type": expected_type,
        "detected_type": detected_type,
        "domain": source["domain"],
        "language": source["language"],
        "jurisdiction": source["jurisdiction"],
        "tags": source["tags"],
        "retrieve_when": source["retrieve_when"],
        "use_for": source["use_for"],
        "policy_hint": source["policy_hint"],
        "content_type": content_type,
        "http_status": status_code,
        "byte_length": byte_length,
        "text_length": len(text),
        "content_hash": sha256_bytes(body),
        "text_hash": sha256_text(text),
        "raw_path": str(raw_path.relative_to(BASE_DIR)),
        "text_path": str(text_path.relative_to(BASE_DIR)),
        "fetched_at": fetched_at,
        "host": urlparse(url).netloc,
    }


def main() -> None:
    ensure_dirs()

    # Fresh run: overwrite ledger files.
    METADATA_PATH.write_text("", encoding="utf-8")
    ERRORS_PATH.write_text("", encoding="utf-8")

    success_count = 0
    error_count = 0

    for source in tqdm(SOURCES, desc="Fetching sources", unit="source"):
        source_id = source["id"]
        try:
            record = fetch_one(source)
            append_jsonl(METADATA_PATH, record)
            success_count += 1
        except Exception as exc:  # noqa: BLE001 — collect and continue
            error_record = {
                "id": source_id,
                "title": source["title"],
                "url": source["url"],
                "source_type": source["source_type"],
                "domain": source["domain"],
                "tags": source["tags"],
                "error_type": type(exc).__name__,
                "error_message": str(exc),
                "failed_at": datetime.now(timezone.utc).isoformat(),
                "host": urlparse(source["url"]).netloc,
            }
            append_jsonl(ERRORS_PATH, error_record)
            error_count += 1

        time.sleep(SLEEP_BETWEEN_REQUESTS_SEC)

    print()
    print(f"Done. Success: {success_count} | Errors: {error_count}")
    print(f"Metadata: {METADATA_PATH}")
    print(f"Errors:   {ERRORS_PATH}")
    print(f"Raw files: {RAW_DIR}")
    print(f"Text files: {RAW_TEXT_DIR}")


if __name__ == "__main__":
    main()
