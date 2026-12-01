from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.embeddings.embedder import embed_query


def dense_search(
    db: Session,
    query: str,
    top_k: int = 5,
    min_similarity: float = 0.30,
    repo_name: str | None = None,
) -> list[dict]:
    """
    Retrieve semantically similar document chunks using pgvector cosine distance.
    Applies min_similarity threshold to reject unrelated noise.
    Supports optional repository filtering to eliminate cross-repo pollution.
    """

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    # 1. Generate query embedding.
    query_vector = embed_query(query)

    # 2. Calculate cosine distance.
    distance = DocumentChunk.embedding.cosine_distance(
        query_vector
    ).label("distance")

    where_conditions = [DocumentChunk.embedding.is_not(None)]

    statement = (
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            DocumentChunk.content,
            DocumentChunk.chunk_index,
            DocumentChunk.chunk_metadata,
            DocumentChunk.chunking_version,
            Document.title,
            Document.source_type,
            Document.source_url,
            distance,
        )
        .join(
            Document,
            DocumentChunk.document_id == Document.id
        )
    )

    if repo_name:
        from app.models.data_source import DataSource
        statement = statement.join(DataSource, Document.data_source_id == DataSource.id)
        where_conditions.append(DataSource.name.ilike(f"%{repo_name}%"))

    statement = statement.where(*where_conditions).order_by(distance).limit(top_k)

    results = db.execute(statement).all()

    # 3. Format retrieval results and apply quality cutoff.
    retrieved_chunks = []

    for result in results:
        similarity_score = 1.0 - result.distance

        # Filter out chunks that do not meet the minimum similarity threshold
        if similarity_score < min_similarity:
            continue

        retrieved_chunks.append({
            "chunk_id": str(result.id),
            "document_id": str(result.document_id),
            "content": result.content,
            "chunk_index": result.chunk_index,
            "chunk_metadata": result.chunk_metadata,
            "chunking_version": result.chunking_version,
            "document_title": result.title,
            "source_type": result.source_type.value,
            "source_url": result.source_url,
            "similarity_score": float(similarity_score),
        })

    return retrieved_chunks
