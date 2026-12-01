import tiktoken


DEFAULT_CONTEXT_BUDGET = 4000


def count_tokens(text: str) -> int:
    """Estimate token count using cl100k_base."""
    tokenizer = tiktoken.get_encoding("cl100k_base")
    return len(tokenizer.encode(text))


def deduplicate_chunks(
    chunks: list[dict],
) -> list[dict]:
    """
    Remove duplicate chunks while preserving ranking order.
    """
    seen = set()
    unique_chunks = []

    for chunk in chunks:
        content = chunk["content"].strip()

        if not content:
            continue

        normalized_content = " ".join(content.split()).casefold()

        if normalized_content in seen:
            continue

        seen.add(normalized_content)
        unique_chunks.append(chunk)

    return unique_chunks


def organize_context(chunks: list[dict]) -> str:
    """
    Format retrieved chunks with clear XML isolation boundaries.
    Context Isolation defends against indirect prompt injection embedded inside untrusted repository text.
    """
    sections = []

    for index, chunk in enumerate(chunks, start=1):
        section = (
            f'<evidence_chunk id="{index}">\n'
            f"Source Label: [{index}]\n"
            f"Title: {chunk.get('document_title', 'Unknown')}\n"
            f"Source Type: {chunk.get('source_type', 'unknown')}\n"
            f"URL: {chunk.get('source_url', '')}\n"
            f"Content:\n{chunk['content']}\n"
            f"</evidence_chunk>"
        )
        sections.append(section)

    return "<retrieved_evidence>\n" + "\n\n".join(sections) + "\n</retrieved_evidence>"


def build_context(
    chunks: list[dict],
    token_budget: int = DEFAULT_CONTEXT_BUDGET,
) -> dict:
    """
    Deduplicate and select ranked chunks within a token budget.
    """
    if token_budget < 1:
        raise ValueError("Token budget must be positive.")

    unique_chunks = deduplicate_chunks(chunks)

    selected_chunks = []
    current_tokens = 0

    for chunk in unique_chunks:
        formatted_chunk = organize_context([chunk])
        chunk_tokens = count_tokens(formatted_chunk)

        # Stop when budget is reached so lower-ranked chunks never leapfrog higher ones
        if current_tokens + chunk_tokens > token_budget:
            break

        selected_chunks.append(chunk)
        current_tokens += chunk_tokens

    final_context = organize_context(selected_chunks)

    return {
        "context": final_context,
        "selected_chunks": selected_chunks,
        "total_chunks": len(selected_chunks),
        "estimated_tokens": count_tokens(final_context),
    }
