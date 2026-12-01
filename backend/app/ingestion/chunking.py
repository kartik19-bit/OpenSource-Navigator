from app.embeddings.embedder import get_embedding_model
from langchain_text_splitters import (
    HTMLHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

# Configuration: Keep base chunk size conservative (260 tokens)
# so that adding context prefixes never exceeds the 512 model token limit!
CHUNK_SIZE = 260
CHUNK_OVERLAP = 40
CHUNKING_VERSION = "v4"


def count_model_tokens(text: str) -> int:
    """Measure exact tokens using the embedding model's actual tokenizer."""
    model = get_embedding_model()
    return len(model.tokenizer.encode(text, add_special_tokens=False))


def get_recursive_splitter() -> RecursiveCharacterTextSplitter:
    """Create a token-aware recursive text splitter using the model's tokenizer."""
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=count_model_tokens,
        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            ""
        ],
        keep_separator=True,
    )


def chunk_documentation(
    html: str,
    url: str
) -> list[dict]:
    """
    Split HTML documentation using heading hierarchy.
    Applies Contextual Chunking safely without exceeding model token limits.
    """
    # Sanitize any raw null bytes from HTML
    clean_html = html.replace("\x00", "") if html else ""

    headers_to_split_on = [
        ("h1", "h1"),
        ("h2", "h2"),
        ("h3", "h3"),
    ]

    html_splitter = HTMLHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on
    )

    sections = html_splitter.split_text(clean_html)
    recursive_splitter = get_recursive_splitter()

    chunks = []

    for section in sections:
        content = section.page_content.strip()

        if not content:
            continue

        metadata = section.metadata
        
        # Build concise contextual prefix
        heading_parts = [
            val for key, val in metadata.items()
            if key in ("h1", "h2", "h3") and val
        ]
        context_prefix = (
            f"Section: {' > '.join(heading_parts[-2:])}\n\n" # Keep last 2 headings for conciseness
            if heading_parts
            else ""
        )

        split_sections = recursive_splitter.split_text(content)

        for split_content in split_sections:
            clean_split = split_content.strip().replace("\x00", "")
            if not clean_split:
                continue

            enriched_content = f"{context_prefix}{clean_split}" if context_prefix else clean_split

            chunks.append({
                "content": enriched_content,
                "chunk_metadata": {
                    "source_url": url,
                    "heading_hierarchy": metadata,
                },
                "chunking_version": CHUNKING_VERSION,
            })

    return chunks


def chunk_github_document(
    content: str,
    source_url: str
) -> list[dict]:
    """
    Split GitHub issues, PRs and releases recursively using the model tokenizer.
    """
    splitter = get_recursive_splitter()
    clean_content = content.replace("\x00", "") if content else ""
    split_sections = splitter.split_text(clean_content)

    chunks = []

    for chunk in split_sections:
        clean_chunk = chunk.strip().replace("\x00", "")
        if not clean_chunk:
            continue

        chunks.append({
            "content": clean_chunk,
            "chunk_metadata": {
                "source_url": source_url,
            },
            "chunking_version": CHUNKING_VERSION,
        })

    return chunks
