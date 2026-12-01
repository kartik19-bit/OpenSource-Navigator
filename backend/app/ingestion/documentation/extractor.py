import trafilatura
from bs4 import BeautifulSoup


def sanitize_text(text: str) -> str:
    """Strip PostgreSQL-prohibited NUL (0x00) bytes and normalize."""
    return text.replace("\x00", "") if text else ""


def extract_document(html: str, url: str) -> dict | None:
    # 1. Extract clean documentation content using trafilatura
    content = trafilatura.extract(
        html,
        include_links=True,
        include_tables=True,
        include_comments=False
    )

    if not content or len(content.strip()) < 100:
        return None

    # Sanitize NUL bytes immediately
    cleaned_content = sanitize_text(content.strip())

    # 2. Quality Guardrail: Filter out index / directory / module list pages
    lines = [line.strip() for line in cleaned_content.splitlines() if line.strip()]
    sentence_endings = sum(cleaned_content.count(p) for p in [". ", ".\n", "? ", "! "])

    if len(lines) > 10 and sentence_endings < 3:
        return None

    # 3. Extract page title
    soup = BeautifulSoup(html, "lxml")

    title = (
        sanitize_text(soup.title.get_text(strip=True))
        if soup.title
        else "Untitled Document"
    )

    return {
        "title": title,
        "content": cleaned_content,
        "source_url": url,
        "source_type": "documentation",
        "metadata": {
            "source": "spring_boot"
        }
    }
