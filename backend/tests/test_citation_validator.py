
from app.rag.citation_validator import validate_citations


chunks = [
    {
        "document_title": "HikariCP Documentation",
        "source_type": "documentation",
        "source_url": "https://example.com/hikari",
    },
    {
        "document_title": "PostgreSQL Documentation",
        "source_type": "documentation",
        "source_url": "https://example.com/postgres",
    },
]


def test_valid_citations():
    result = validate_citations(
        "HikariCP manages connections [1]. PostgreSQL manages sessions [2].",
        chunks,
    )
    assert result["is_valid"] is True
    assert len(result["cited_sources"]) == 2


def test_invalid_citation():
    result = validate_citations(
        "This is supported by source [3].",
        chunks,
    )
    assert result["is_valid"] is False
    assert result["invalid_labels"] == ["3"]


def test_no_citations():
    result = validate_citations(
        "The connection might have timed out.",
        chunks,
    )
    assert result["is_valid"] is True
    assert result["cited_sources"] == []
    assert len(result["uncited_sources"]) == 2


def test_mixed_citations():
    result = validate_citations(
        "The connection issue is documented [1] and [5].",
        chunks,
    )
    assert result["is_valid"] is False
    assert result["invalid_labels"] == ["5"]
    assert len(result["cited_sources"]) == 1


if __name__ == "__main__":
    test_valid_citations()
    test_invalid_citation()
    test_no_citations()
    test_mixed_citations()
    print("All citation validator tests passed!")
