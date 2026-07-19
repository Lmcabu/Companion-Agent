"""Tests for Companion Guide manifest parsing and filtering."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from companion_guide.models import ManifestError, SourceManifest, load_manifest
from companion_guide.paths import DEFAULT_MANIFEST, deterministic_filename


def test_repo_manifest_loads() -> None:
    manifest = load_manifest(DEFAULT_MANIFEST)
    assert manifest.version == 1
    assert len(manifest.sources) >= 20
    ids = [s.id for s in manifest.sources]
    assert len(ids) == len(set(ids))


def test_manifest_parsing(sample_manifest_path: Path) -> None:
    manifest = load_manifest(sample_manifest_path)
    assert len(manifest.sources) == 3
    assert manifest.sources[0].id == "who_stress_qa"


def test_duplicate_id_validation(tmp_path: Path, sample_manifest_dict: dict) -> None:
    sample_manifest_dict["sources"].append(
        dict(
            sample_manifest_dict["sources"][0],
            id="who_stress_qa",
            url="https://example.org/dupe",
        )
    )
    path = tmp_path / "bad.yaml"
    path.write_text(yaml.safe_dump(sample_manifest_dict), encoding="utf-8")
    with pytest.raises(ManifestError, match="Duplicate source id"):
        load_manifest(path)


def test_duplicate_url_validation(tmp_path: Path, sample_manifest_dict: dict) -> None:
    first = sample_manifest_dict["sources"][0]
    sample_manifest_dict["sources"].append(
        dict(first, id="another_id", url=first["url"])
    )
    path = tmp_path / "bad_url.yaml"
    path.write_text(yaml.safe_dump(sample_manifest_dict), encoding="utf-8")
    with pytest.raises(ManifestError, match="Duplicate source URL"):
        load_manifest(path)


def test_unknown_topic_rejected(tmp_path: Path, sample_manifest_dict: dict) -> None:
    sample_manifest_dict["sources"][0]["topics"] = ["not_a_real_topic"]
    path = tmp_path / "bad_topic.yaml"
    path.write_text(yaml.safe_dump(sample_manifest_dict), encoding="utf-8")
    with pytest.raises(ManifestError):
        load_manifest(path)


def test_filter_by_source_id_and_topic(sample_manifest_path: Path) -> None:
    manifest = load_manifest(sample_manifest_path)
    by_id = manifest.filter(source_id="who_stress_qa", enabled_only=True)
    assert len(by_id) == 1
    by_topic = manifest.filter(topic="grounding", enabled_only=True)
    assert [s.id for s in by_topic] == ["nimh_stress_pdf"]
    enabled = manifest.filter(enabled_only=True)
    assert all(s.enabled for s in enabled)
    assert "disabled_source" not in [s.id for s in enabled]


def test_filter_missing_source_id(sample_manifest_path: Path) -> None:
    manifest = load_manifest(sample_manifest_path)
    with pytest.raises(ManifestError, match="No source found"):
        manifest.filter(source_id="does_not_exist")


def test_deterministic_filenames() -> None:
    assert deterministic_filename("who_stress_qa", "html") == "who_stress_qa.html"
    assert deterministic_filename("nimh_stress_pdf", ".PDF") == "nimh_stress_pdf.pdf"


def test_required_fields_enforced() -> None:
    with pytest.raises(Exception):
        SourceManifest.model_validate({"sources": [{"id": "x"}]})
