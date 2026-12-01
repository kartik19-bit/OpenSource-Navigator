import numpy as np

from app.embeddings.embedder import (
    embed_documents,
    embed_query,
    EMBEDDING_DIMENSION,
)

documents = [
    "Spring Boot uses HikariCP for JDBC connection pooling.",
    "PostgreSQL connections may be closed after remaining idle.",
    "Spring Data JPA provides repository abstractions.",
]

query = "Why are my Spring Boot database connections closing?"

document_vectors = embed_documents(documents)
query_vector = embed_query(query)

print("Document embeddings:", len(document_vectors))
print("Document vector dimensions:", len(document_vectors[0]))
print("Query vector dimensions:", len(query_vector))

scores = np.asarray(document_vectors) @ np.asarray(query_vector)

print("\nSimilarity scores:")

for text, score in sorted(
    zip(documents, scores),
    key=lambda item: item[1],
    reverse=True,
):
    print(f"{score:.4f} | {text}")

assert len(document_vectors) == len(documents)
assert all(len(v) == EMBEDDING_DIMENSION for v in document_vectors)
assert len(query_vector) == EMBEDDING_DIMENSION

print("\nEmbedding test passed.")