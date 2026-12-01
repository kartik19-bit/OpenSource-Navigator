import hashlib
import re


def normalize_content(content: str) -> str:
    """Normalize whitespace before hashing."""
    return re.sub(r"\s+", " ", content).strip()


def generate_content_hash(title: str, content: str) -> str:
    """Generate a stable SHA-256 hash for a document."""
    normalized = f"{title.strip()}\n{normalize_content(content)}"

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()