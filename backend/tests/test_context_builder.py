
from app.rag.context_builder import build_context


sample_chunks = [
    {
        "chunk_id": "1",
        "document_title": "Spring Boot Database Configuration",
        "source_type": "documentation",
        "source_url": "https://docs.spring.io/spring-boot/",
        "content": (
            "Spring Boot uses HikariCP as its default "
            "JDBC connection pool."
        ),
        "reranker_score": 0.95,
    },
    {
        "chunk_id": "2",
        "document_title": "PostgreSQL Connection Troubleshooting",
        "source_type": "github_issue",
        "source_url": "https://github.com/example/issues/123",
        "content": (
            "Database connections can be closed after "
            "remaining idle for a configured period."
        ),
        "reranker_score": 0.89,
    },
    {
        "chunk_id": "3",
        "document_title": "Spring Boot Database Configuration",
        "source_type": "documentation",
        "source_url": "https://docs.spring.io/spring-boot/",
        "content": (
            "Spring Boot uses HikariCP as its default "
            "JDBC connection pool."
        ),
        "reranker_score": 0.80,
    },
]


result = build_context(
    chunks=sample_chunks,
    token_budget=4000,
)

print("Selected chunks:", result["total_chunks"])
print("Estimated tokens:", result["estimated_tokens"])
print("\nFinal context:\n")
print(result["context"])
