"""Hashing and near-duplicate helpers."""

from __future__ import annotations

import hashlib
import re
from difflib import SequenceMatcher


def sha256_bytes(data: bytes) -> str:
    """Return hex SHA-256 of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    """Return hex SHA-256 of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_for_similarity(text: str) -> str:
    """Lowercase and collapse whitespace for fuzzy comparison."""
    lowered = text.lower()
    lowered = re.sub(r"\s+", " ", lowered)
    return lowered.strip()


def text_similarity(a: str, b: str) -> float:
    """Return a 0–1 similarity ratio on normalized text."""
    na = normalize_for_similarity(a)
    nb = normalize_for_similarity(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    # Cap comparison length for performance on long documents.
    return SequenceMatcher(None, na[:20000], nb[:20000]).ratio()


def is_highly_repetitive(text: str, *, threshold: float = 0.45) -> bool:
    """Heuristic: many repeated short lines suggest scrape/chrome garbage."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) < 8:
        return False
    unique = set(lines)
    repetition_ratio = 1.0 - (len(unique) / len(lines))
    return repetition_ratio >= threshold


def word_count(text: str) -> int:
    """Count whitespace-separated tokens."""
    return len(text.split())
