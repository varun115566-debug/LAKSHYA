"""Text slug normalization helper."""

import re


def slugify(value: str) -> str:
    """Convert a display label into a clean URL/database-safe slug."""
    normalized = value.strip().lower()
    normalized = re.sub(r"[^a-z0-9\s-]", "", normalized)
    normalized = re.sub(r"[\s_-]+", "-", normalized).strip("-")
    return normalized or "item"
