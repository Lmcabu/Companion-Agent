"""Shared fixtures for Companion Guide corpus tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from pypdf import PdfWriter

from companion_guide.paths import CorpusPaths

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def tmp_corpus(tmp_path: Path) -> CorpusPaths:
    """Isolated corpus directory layout for each test."""
    paths = CorpusPaths(tmp_path / "companion_guide")
    paths.ensure()
    return paths


@pytest.fixture
def sample_manifest_dict() -> dict:
    return {
        "version": 1,
        "description": "test manifest",
        "sources": [
            {
                "id": "who_stress_qa",
                "title": "WHO Stress Q&A",
                "source_type": "webpage",
                "url": "https://www.who.int/news-room/questions-and-answers/item/stress",
                "publisher": "WHO",
                "authors": [],
                "language": "en",
                "topics": ["stress_and_anxiety_support", "co_regulation"],
                "audience": ["general_public"],
                "authority_tier": "primary",
                "license_status": "public_web",
                "expected_format": "html",
                "intended_use": "psychoeducation",
                "enabled": True,
                "notes": "test",
            },
            {
                "id": "nimh_stress_pdf",
                "title": "NIMH Stress PDF",
                "source_type": "pdf",
                "url": "https://www.nimh.nih.gov/example.pdf",
                "publisher": "NIMH",
                "authors": [],
                "language": "en",
                "topics": ["stress_and_anxiety_support", "grounding"],
                "audience": ["general_public"],
                "authority_tier": "primary",
                "license_status": "public_domain",
                "expected_format": "pdf",
                "intended_use": "psychoeducation",
                "enabled": True,
                "notes": "test pdf",
            },
            {
                "id": "disabled_source",
                "title": "Disabled",
                "source_type": "webpage",
                "url": "https://example.org/disabled",
                "publisher": "Example",
                "authors": [],
                "language": "en",
                "topics": ["healthy_boundaries"],
                "audience": ["general_public"],
                "authority_tier": "review_required",
                "license_status": "unknown",
                "expected_format": "html",
                "intended_use": "boundary_guidance",
                "enabled": False,
                "notes": "Manual review required before ingestion.",
            },
        ],
    }


@pytest.fixture
def sample_manifest_path(tmp_corpus: CorpusPaths, sample_manifest_dict: dict) -> Path:
    path = tmp_corpus.manifests / "source_manifest.yaml"
    path.write_text(
        yaml.safe_dump(sample_manifest_dict, sort_keys=False), encoding="utf-8"
    )
    return path


@pytest.fixture
def tiny_pdf_bytes() -> bytes:
    """Minimal one-page PDF with extractable text."""
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    # pypdf blank pages have no text; write a handcrafted simple PDF instead.
    return _minimal_text_pdf("Hello companion guide.\nThis is page one.")


@pytest.fixture
def empty_pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    from io import BytesIO

    buf = BytesIO()
    writer.write(buf)
    return buf.getvalue()


@pytest.fixture
def sample_html() -> str:
    return """<!DOCTYPE html>
<html>
<head><title>Secure Attachment Overview</title></head>
<body>
<header>Site Nav</header>
<nav>Home | About</nav>
<main>
  <h1>Secure Attachment Overview</h1>
  <p>A securely attached partner is emotionally available and respectful.</p>
  <ul>
    <li>Validate feelings</li>
    <li>Respect boundaries</li>
  </ul>
  <a href="https://example.org/more">Learn more</a>
</main>
<footer>Copyright</footer>
<script>alert('x')</script>
</body>
</html>
"""


def _minimal_text_pdf(text: str) -> bytes:
    """Create a tiny PDF containing ``text`` using raw PDF operators."""
    # Escape parentheses for PDF string literals.
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    objects = []
    objects.append(b"1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n")
    objects.append(b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n")
    objects.append(
        b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] "
        b"/Contents 4 0 R /Resources<< /Font<< /F1 5 0 R >> >> >>endobj\n"
    )
    stream = f"BT /F1 12 Tf 40 100 Td ({safe}) Tj ET".encode(
        "latin-1", errors="replace"
    )
    objects.append(
        f"4 0 obj<< /Length {len(stream)} >>stream\n".encode()
        + stream
        + b"\nendstream\nendobj\n"
    )
    objects.append(
        b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n"
    )

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(offsets)}\n".encode())
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode())
    out.extend(
        f"trailer<< /Size {len(offsets)} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n".encode()
    )
    return bytes(out)
