"""Path helpers for the Companion Guide corpus layout."""

from __future__ import annotations

from pathlib import Path

# Repository root = parent of the companion_guide package directory.
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_ROOT = REPO_ROOT / "data" / "companion_guide"
DEFAULT_MANIFEST = DEFAULT_DATA_ROOT / "manifests" / "source_manifest.yaml"


class CorpusPaths:
    """Normalized directory layout under data/companion_guide/."""

    def __init__(self, data_root: Path | str | None = None) -> None:
        self.root = Path(data_root) if data_root else DEFAULT_DATA_ROOT
        self.manifests = self.root / "manifests"
        self.raw_pdf = self.root / "raw" / "pdf"
        self.raw_html = self.root / "raw" / "html"
        self.extracted_markdown = self.root / "extracted" / "markdown"
        self.extracted_text = self.root / "extracted" / "text"
        self.chunks = self.root / "chunks"
        self.embeddings = self.root / "embeddings"
        self.metadata = self.root / "metadata"
        self.rejected = self.root / "rejected"
        self.reports = self.root / "reports"

    def ensure(self) -> None:
        """Create all corpus directories if missing."""
        for path in (
            self.manifests,
            self.raw_pdf,
            self.raw_html,
            self.extracted_markdown,
            self.extracted_text,
            self.chunks,
            self.embeddings,
            self.metadata,
            self.rejected,
            self.reports,
        ):
            path.mkdir(parents=True, exist_ok=True)

    def raw_path_for(self, source_id: str, extension: str) -> Path:
        """Return the deterministic raw file path for a source."""
        ext = extension if extension.startswith(".") else f".{extension}"
        if ext.lower() == ".pdf":
            return self.raw_pdf / f"{source_id}.pdf"
        return self.raw_html / f"{source_id}.html"

    def markdown_path_for(self, source_id: str) -> Path:
        return self.extracted_markdown / f"{source_id}.md"

    def text_path_for(self, source_id: str) -> Path:
        return self.extracted_text / f"{source_id}.txt"

    def metadata_path_for(self, source_id: str) -> Path:
        return self.metadata / f"{source_id}.json"

    def chunks_path_for(self, source_id: str) -> Path:
        """Return the deterministic JSONL chunk artifact path."""
        return self.chunks / f"{source_id}.jsonl"

    def embeddings_path_for(self, source_id: str) -> Path:
        """Return the deterministic JSONL embedding artifact path."""
        return self.embeddings / f"{source_id}.jsonl"

    def rejected_path_for(self, source_id: str, extension: str) -> Path:
        ext = extension if extension.startswith(".") else f".{extension}"
        return self.rejected / f"{source_id}{ext}"


def deterministic_filename(source_id: str, extension: str) -> str:
    """Build a stable filename from source id and extension."""
    ext = extension if extension.startswith(".") else f".{extension}"
    safe_id = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in source_id)
    return f"{safe_id}{ext.lower()}"


def relative_to_repo(path: Path) -> str:
    """Return a repo-relative POSIX path string when possible."""
    try:
        return path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()
