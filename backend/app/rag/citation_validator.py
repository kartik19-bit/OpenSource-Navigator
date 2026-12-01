
import re


def validate_citations(answer: str, selected_chunks: list[dict]) -> dict:
    available_sources = {
        str(index): {
            "title": chunk.get("document_title") or chunk.get("title", "Unknown"),
            "source_type": chunk.get("source_type", "unknown"),
            "url": chunk.get("source_url") or chunk.get("url", ""),
        }
        for index, chunk in enumerate(selected_chunks, start=1)
    }

    cited_labels = set(
        re.findall(r"\[(\d+)\]", answer)
    )

    valid_labels = cited_labels.intersection(available_sources.keys())
    invalid_labels = cited_labels.difference(available_sources.keys())

    cited_sources = [
        {
            "label": label,
            **available_sources[label],
        }
        for label in sorted(valid_labels, key=int)
    ]

    return {
        "is_valid": len(invalid_labels) == 0,
        "cited_labels": sorted(cited_labels, key=int),
        "invalid_labels": sorted(invalid_labels, key=int),
        "cited_sources": cited_sources,
        "uncited_sources": [
            source
            for label, source in available_sources.items()
            if label not in cited_labels
        ],
    }
