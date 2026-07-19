"""Tests for the Companion Guide fetch pipeline (mocked network)."""

from __future__ import annotations

import io
from pathlib import Path

from companion_guide.fetch import (
    detect_content_kind,
    fetch_source,
    is_html_masquerading_as_pdf,
    run_fetch,
    write_acquisition_report,
)
from companion_guide.models import load_manifest
from companion_guide.paths import CorpusPaths
from companion_guide.taxonomy import ExpectedFormat


class FakeResponse:
    def __init__(
        self,
        body: bytes,
        *,
        status: int = 200,
        url: str = "https://example.org/final",
        content_type: str = "text/html",
    ) -> None:
        self._body = body
        self.status = status
        self._url = url
        self.headers = {"Content-Type": content_type}

    def read(self) -> bytes:
        return self._body

    def getcode(self) -> int:
        return self.status

    def geturl(self) -> str:
        return self._url

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def test_detect_content_kind_pdf_magic() -> None:
    assert detect_content_kind(None, b"%PDF-1.4...", "https://x") == "pdf"
    assert (
        detect_content_kind("text/html", b"<!DOCTYPE html><html>", "https://x")
        == "html"
    )


def test_html_masquerading_as_pdf() -> None:
    html = b"<!DOCTYPE html><html><body>Error</body></html>"
    assert is_html_masquerading_as_pdf(html, ExpectedFormat.pdf) is True
    assert is_html_masquerading_as_pdf(b"%PDF-1.4", ExpectedFormat.pdf) is False


def test_fetch_success_and_redirect(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths, sample_html: str
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "who_stress_qa")

    def opener(request, timeout=30):  # noqa: ANN001
        return FakeResponse(
            sample_html.encode(),
            url="https://www.who.int/news-room/questions-and-answers/item/stress",
            content_type="text/html; charset=utf-8",
        )

    record = fetch_source(source, tmp_corpus, opener=opener)
    assert record.status == "success"
    assert record.http_status == 200
    assert record.checksum_sha256
    assert (tmp_corpus.raw_html / "who_stress_qa.html").is_file()


def test_fetch_http_error(sample_manifest_path: Path, tmp_corpus: CorpusPaths) -> None:
    from urllib.error import HTTPError

    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "who_stress_qa")

    def opener(request, timeout=30):  # noqa: ANN001
        raise HTTPError(
            url="https://example.org",
            code=404,
            msg="Not Found",
            hdrs=None,  # type: ignore[arg-type]
            fp=io.BytesIO(b"missing"),
        )

    record = fetch_source(source, tmp_corpus, opener=opener, timeout=1)
    assert record.status == "error"
    assert record.error


def test_html_saved_as_pdf_rejected(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "nimh_stress_pdf")

    def opener(request, timeout=30):  # noqa: ANN001
        return FakeResponse(
            b"<!DOCTYPE html><html><body>login required</body></html>",
            content_type="text/html",
            url="https://www.nimh.nih.gov/example.pdf",
        )

    record = fetch_source(source, tmp_corpus, opener=opener)
    assert record.status == "rejected"
    assert "HTML" in (record.error or "")
    assert (tmp_corpus.rejected / "nimh_stress_pdf.html").is_file()


def test_skip_unchanged_unless_force(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths, sample_html: str
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "who_stress_qa")
    dest = tmp_corpus.raw_html / "who_stress_qa.html"
    dest.write_text(sample_html, encoding="utf-8")

    calls = {"n": 0}

    def opener(request, timeout=30):  # noqa: ANN001
        calls["n"] += 1
        return FakeResponse(sample_html.encode())

    skipped = fetch_source(source, tmp_corpus, opener=opener, force=False)
    assert skipped.status == "skipped"
    assert calls["n"] == 0

    forced = fetch_source(source, tmp_corpus, opener=opener, force=True)
    assert forced.status == "success"
    assert calls["n"] == 1


def test_dry_run_does_not_write(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths
) -> None:
    manifest = load_manifest(sample_manifest_path)
    sources = manifest.filter(enabled_only=True, max_sources=1)
    records = run_fetch(sources, tmp_corpus, dry_run=True)
    assert records[0].status == "dry_run"
    assert list(tmp_corpus.raw_html.glob("*.html")) == []
    assert list(tmp_corpus.raw_pdf.glob("*.pdf")) == []


def test_acquisition_report_written(
    sample_manifest_path: Path, tmp_corpus: CorpusPaths, sample_html: str
) -> None:
    manifest = load_manifest(sample_manifest_path)
    source = next(s for s in manifest.sources if s.id == "who_stress_qa")

    def opener(request, timeout=30):  # noqa: ANN001
        return FakeResponse(sample_html.encode())

    records = run_fetch([source], tmp_corpus, opener=opener, sleep_between=0)
    path = write_acquisition_report(
        records, tmp_corpus.reports / "acquisition_report.json"
    )
    assert path.is_file()
    assert "success" in path.read_text(encoding="utf-8")
