from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk
from app.embeddings.embedder import (
    get_embedding_model,
    embed_documents,
    EMBEDDING_DIMENSION,
    MODEL_NAME,
)


def generate_missing_embeddings(
    db: Session,
    batch_size: int = 32,
) -> dict:

    stats = {
        "processed": 0,
        "failed": 0,
    }

    model = get_embedding_model()
    tokenizer = model.tokenizer

    while True:
        # Only query chunks that have neither an embedding nor were marked as failed
        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.embedding.is_(None),
                DocumentChunk.embedding_model.is_(None)
            )
            .order_by(DocumentChunk.created_at)
            .limit(batch_size)
        )

        chunks = db.scalars(statement).all()

        if not chunks:
            break

        valid_chunks = []
        texts = []
        failed_chunks = []

        for chunk in chunks:
            # Validate actual model token length.
            token_count = len(
                tokenizer.encode(
                    chunk.content,
                    add_special_tokens=True
                )
            )

            if token_count > 512:
                print(
                    f"Chunk {chunk.id} exceeds 512 tokens: "
                    f"{token_count} (marking as failed to avoid infinite loop)"
                )
                chunk.embedding_model = "FAILED_OVERSIZED"
                failed_chunks.append(chunk)
                stats["failed"] += 1
                continue

            valid_chunks.append(chunk)
            texts.append(chunk.content)

        try:
            if texts:
                vectors = embed_documents(texts)

                if any(
                    len(vector) != EMBEDDING_DIMENSION
                    for vector in vectors
                ):
                    raise ValueError("Unexpected embedding dimension.")

                for chunk, vector in zip(valid_chunks, vectors):
                    chunk.embedding = vector
                    chunk.embedding_model = MODEL_NAME

                stats["processed"] += len(valid_chunks)

            # Commit both successfully embedded chunks AND marked failed chunks
            db.commit()

        except Exception:
            db.rollback()
            raise

        print("Embedding progress:", stats)

    return stats
