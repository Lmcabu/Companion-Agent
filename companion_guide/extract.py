"""PDF and HTML extraction for Companion Guide sources."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from companion_guide.hashing import sha256_bytes, word_count
from companion_guide.models import ExtractionMetadata, SourceRecord, utc_now_iso
from companion_guide.paths import CorpusPaths, relative_to_repo
from companion_guide.quality import looks_like_access_wall

logger = logging.getLogger(__name__)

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
        "figure",  # often promo imagery; captions handled separately if needed
    }
)

_COOKIE_HINTS = (
    "cookie",
    "consent",
    "gdpr",
    "privacy banner",
    "accept all",
)


@dataclass
class ExtractionResult:
    """Result of extracting one raw document."""

    source_id: str
    markdown: str
    text: str
    metadata: ExtractionMetadata
    warnings: list[str] = field(default_factory=list)
    rejected: bool = False


def normalize_whitespace(text: str) -> str:
    """Collapse runs of whitespace while preserving paragraph breaks."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def markdown_to_plain(markdown: str) -> str:
    """Strip light Markdown markers for a plain-text twin."""
    text = re.sub(r"^#{1,6}\s*", "", markdown, flags=re.MULTILINE)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*`_]", "", text)
    return normalize_whitespace(text)


def extract_pdf(path: Path) -> tuple[str, str, dict]:
    """Extract page-marked Markdown and plain text from a PDF.

    Returns (markdown, plain_text, info) where info includes page_count,
    warnings, requires_ocr, and extraction_method.
    """
    warnings: list[str] = []
    requires_ocr = False

    try:
        reader = PdfReader(str(path), strict=False)
    except PdfReadError as exc:
        raise ValueError(f"Malformed PDF: {exc}") from exc
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Unable to open PDF: {exc}") from exc

    if getattr(reader, "is_encrypted", False):
        try:
            unlocked = reader.decrypt("")
            if not unlocked:
                raise ValueError("Encrypted PDF requires a password")
            warnings.append("PDF was encrypted with an empty password")
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Encrypted PDF cannot be opened: {exc}") from exc

    page_blocks: list[str] = []
    empty_pages = 0
    for index, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text() or ""
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"Page {index} extraction error: {exc}")
            raw = ""
        cleaned = normalize_whitespace(raw)
        if not cleaned:
            empty_pages += 1
            page_blocks.append(f"## Page {index}\n\n*(empty page)*\n")
        else:
            page_blocks.append(f"## Page {index}\n\n{cleaned}\n")

    page_count = len(reader.pages)
    if page_count == 0:
        raise ValueError("PDF has zero pages")

    markdown = normalize_whitespace("\n\n".join(page_blocks))
    plain = markdown_to_plain(
        "\n\n".join(block for block in page_blocks if "*(empty page)*" not in block)
    )

    if empty_pages == page_count or len(plain) < 40:
        requires_ocr = True
        warnings.append(
            "PDF appears image-only or empty; OCR required (not run automatically)"
        )
    elif empty_pages:
        warnings.append(f"{empty_pages}/{page_count} pages had no extractable text")

    return (
        markdown,
        plain,
        {
            "page_count": page_count,
            "warnings": warnings,
            "requires_ocr": requires_ocr,
            "extraction_method": "pypdf",
        },
    )


def _remove_chrome(soup: BeautifulSoup) -> None:
    for tag_name in _STRIP_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    # Copy the list because decompose mutates the tree during iteration.
    for tag in list(soup.find_all(True)):
        if not isinstance(tag, Tag) or tag.attrs is None:
            continue
        attrs = " ".join(
            str(v) for v in (tag.get("id"), tag.get("class"), tag.get("role")) if v
        ).lower()
        if any(h in attrs for h in _COOKIE_HINTS):
            tag.decompose()


def _find_main(soup: BeautifulSoup) -> Tag | BeautifulSoup:
    return (
        soup.find("main")
        or soup.find("article")
        or soup.find(attrs={"role": "main"})
        or soup.body
        or soup
    )


def _element_to_markdown(element: Tag) -> str | None:
    name = element.name.lower()
    if name in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        level = int(name[1])
        text = element.get_text(" ", strip=True)
        return f"{'#' * level} {text}" if text else None
    if name == "p":
        text = element.get_text(" ", strip=True)
        return text or None
    if name == "li":
        text = element.get_text(" ", strip=True)
        return f"- {text}" if text else None
    if name in {"ul", "ol"}:
        items: list[str] = []
        for li in element.find_all("li", recursive=False):
            line = _element_to_markdown(li)
            if line:
                items.append(line)
        return "\n".join(items) if items else None
    if name == "a":
        text = element.get_text(" ", strip=True)
        href = element.get("href")
        if text and href and not str(href).startswith("#"):
            return f"[{text}]({href})"
        return text or None
    return None


def html_to_markdown(html: str, *, page_title: str | None = None) -> str:
    """Convert an HTML document into cleaned Markdown."""
    soup = BeautifulSoup(html, "html.parser")
    _remove_chrome(soup)

    title = page_title
    if not title and soup.title and soup.title.string:
        title = soup.title.string.strip()

    root = _find_main(soup)
    lines: list[str] = []
    if title:
        lines.append(f"# {title}")
        lines.append("")

    # Prefer structured block extraction.
    for element in root.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "ul", "ol"]):
        # Skip nested list items handled via ul/ol.
        if element.name in {"ul", "ol"} and element.find_parent(["ul", "ol"]):
            continue
        if element.name == "p" and element.find_parent(["li", "h1", "h2", "h3"]):
            continue
        rendered = _element_to_markdown(element)
        if rendered:
            lines.append(rendered)
            lines.append("")

    if len(lines) <= 2:
        # Fallback: visible text walk.
        chunks: list[str] = []
        for node in root.descendants:
            if isinstance(node, NavigableString) and not isinstance(node, Comment):
                text = str(node).strip()
                if text:
                    chunks.append(text)
        lines.extend(chunks)

    return normalize_whitespace("\n".join(lines))


def extract_html(path: Path) -> tuple[str, str, dict]:
    """Extract Markdown and plain text from a saved HTML file."""
    raw = path.read_bytes()
    try:
        html = raw.decode("utf-8")
    except UnicodeDecodeError:
        html = raw.decode("latin-1", errors="replace")

    markdown = html_to_markdown(html)
    plain = markdown_to_plain(markdown)
    warnings: list[str] = []
    if looks_like_access_wall(plain):
        warnings.append("Extracted text resembles a login/paywall/access-denied page")
    if len(plain) < 120:
        warnings.append("Extracted HTML text is very short")

    return (
        markdown,
        plain,
        {
            "page_count": None,
            "warnings": warnings,
            "requires_ocr": False,
            "extraction_method": "beautifulsoup",
        },
    )


def find_raw_file(source: SourceRecord, paths: CorpusPaths) -> Path | None:
    """Locate a downloaded raw file for a source id."""
    pdf = paths.raw_path_for(source.id, ".pdf")
    html = paths.raw_path_for(source.id, ".html")
    if pdf.is_file():
        return pdf
    if html.is_file():
        return html
    return None


def extract_source(
    source: SourceRecord,
    paths: CorpusPaths,
    *,
    force: bool = False,
) -> ExtractionResult:
    """Extract one source into markdown, text, and sidecar metadata."""
    paths.ensure()
    meta_path = paths.metadata_path_for(source.id)
    md_path = paths.markdown_path_for(source.id)
    txt_path = paths.text_path_for(source.id)

    if not force and meta_path.is_file() and txt_path.is_file() and md_path.is_file():
        existing = ExtractionMetadata.model_validate_json(
            meta_path.read_text(encoding="utf-8")
        )
        logger.info("Skipping extraction for %s (metadata exists)", source.id)
        return ExtractionResult(
            source_id=source.id,
            markdown=md_path.read_text(encoding="utf-8"),
            text=txt_path.read_text(encoding="utf-8"),
            metadata=existing,
            warnings=["Existing extraction kept; use --force to re-extract"],
        )

    raw_path = find_raw_file(source, paths)
    if raw_path is None:
        raise FileNotFoundError(
            f"No raw file for {source.id}. Run fetch_sources.py first."
        )

    checksum = sha256_bytes(raw_path.read_bytes())
    suffix = raw_path.suffix.lower()
    content_type = "application/pdf" if suffix == ".pdf" else "text/html"

    try:
        if suffix == ".pdf":
            # Guard: HTML saved as .pdf
            head = raw_path.read_bytes()[:200].lstrip().lower()
            if b"<html" in head or head.startswith(b"<!doctype"):
                raise ValueError("File has .pdf extension but contains HTML")
            markdown, plain, info = extract_pdf(raw_path)
        else:
            markdown, plain, info = extract_html(raw_path)
    except ValueError as exc:
        rejected_path = paths.rejected_path_for(source.id, suffix or ".bin")
        rejected_path.write_bytes(raw_path.read_bytes())
        meta = ExtractionMetadata(
            source_id=source.id,
            title=source.title,
            canonical_url=source.primary_url(),
            publisher=source.publisher,
            authors=list(source.authors),
            topics=list(source.topics),
            intended_use=source.intended_use.value,
            authority_tier=source.authority_tier.value,
            language=source.language,
            retrieved_at=utc_now_iso(),
            checksum_sha256=checksum,
            content_type=content_type,
            page_count=None,
            character_count=0,
            word_count=0,
            extraction_method="failed",
            raw_path=relative_to_repo(raw_path),
            markdown_path=None,
            text_path=relative_to_repo(rejected_path),
            warnings=[str(exc)],
            requires_ocr=False,
            rejected=True,
            rejection_reason=str(exc),
        )
        meta_path.write_text(
            json.dumps(meta.model_dump(mode="json"), indent=2) + "\n",
            encoding="utf-8",
        )
        return ExtractionResult(
            source_id=source.id,
            markdown="",
            text="",
            metadata=meta,
            warnings=[str(exc)],
            rejected=True,
        )

    warnings = list(info["warnings"])
    if looks_like_access_wall(plain):
        warnings.append("Likely access-denied or empty shell content")

    meta = ExtractionMetadata(
        source_id=source.id,
        title=source.title,
        canonical_url=source.primary_url(),
        publisher=source.publisher,
        authors=list(source.authors),
        topics=list(source.topics),
        intended_use=source.intended_use.value,
        authority_tier=source.authority_tier.value,
        language=source.language,
        retrieved_at=utc_now_iso(),
        checksum_sha256=checksum,
        content_type=content_type,
        page_count=info["page_count"],
        character_count=len(plain),
        word_count=word_count(plain),
        extraction_method=info["extraction_method"],
        raw_path=relative_to_repo(raw_path),
        markdown_path=relative_to_repo(md_path),
        text_path=relative_to_repo(txt_path),
        warnings=warnings,
        requires_ocr=bool(info["requires_ocr"]),
        rejected=False,
    )

    md_path.write_text(markdown + "\n", encoding="utf-8")
    txt_path.write_text(plain + "\n", encoding="utf-8")
    meta_path.write_text(
        json.dumps(meta.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "Extracted %s (%d words, method=%s)",
        source.id,
        meta.word_count,
        meta.extraction_method,
    )
    return ExtractionResult(
        source_id=source.id,
        markdown=markdown,
        text=plain,
        metadata=meta,
        warnings=warnings,
    )


def run_extract(
    sources: list[SourceRecord],
    paths: CorpusPaths,
    *,
    force: bool = False,
) -> list[ExtractionResult]:
    """Extract many sources; continue after individual failures."""
    results: list[ExtractionResult] = []
    for source in sources:
        try:
            results.append(extract_source(source, paths, force=force))
        except FileNotFoundError as exc:
            logger.error("%s", exc)
            results.append(
                ExtractionResult(
                    source_id=source.id,
                    markdown="",
                    text="",
                    metadata=ExtractionMetadata(
                        source_id=source.id,
                        title=source.title,
                        canonical_url=source.primary_url(),
                        publisher=source.publisher,
                        authors=list(source.authors),
                        topics=list(source.topics),
                        intended_use=source.intended_use.value,
                        authority_tier=source.authority_tier.value,
                        language=source.language,
                        retrieved_at=utc_now_iso(),
                        checksum_sha256="",
                        content_type=None,
                        page_count=None,
                        character_count=0,
                        word_count=0,
                        extraction_method="missing_raw",
                        raw_path="",
                        text_path="",
                        warnings=[str(exc)],
                        rejected=True,
                        rejection_reason=str(exc),
                    ),
                    warnings=[str(exc)],
                    rejected=True,
                )
            )
        except Exception as exc:  # noqa: BLE001 — continue pipeline
            logger.exception("Extraction failed for %s", source.id)
            results.append(
                ExtractionResult(
                    source_id=source.id,
                    markdown="",
                    text="",
                    metadata=ExtractionMetadata(
                        source_id=source.id,
                        title=source.title,
                        canonical_url=source.primary_url(),
                        publisher=source.publisher,
                        authors=list(source.authors),
                        topics=list(source.topics),
                        intended_use=source.intended_use.value,
                        authority_tier=source.authority_tier.value,
                        language=source.language,
                        retrieved_at=utc_now_iso(),
                        checksum_sha256="",
                        content_type=None,
                        page_count=None,
                        character_count=0,
                        word_count=0,
                        extraction_method="error",
                        raw_path="",
                        text_path="",
                        warnings=[f"{type(exc).__name__}: {exc}"],
                        rejected=True,
                        rejection_reason=str(exc),
                    ),
                    warnings=[str(exc)],
                    rejected=True,
                )
            )
    return results
