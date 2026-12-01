
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@patch("app.api.routes.answer_question")
def test_query_endpoint(mock_answer):
    mock_answer.return_value = {
        "query": "How does Spring Boot work?",
        "answer": "Spring Boot provides auto-configuration. [1]",
        "sources": [
            {
                "source_id": 1,
                "title": "Spring Boot Reference",
                "source_type": "documentation",
                "url": "https://docs.spring.io/spring-boot/",
                "document_id": "test-document-id",
                "chunk_id": "test-chunk-id"
            }
        ],
        "citation_validation": {
            "is_valid": True,
            "invalid_labels": []
        },
        "context_stats": {
            "selected_chunks": 1,
            "estimated_tokens": 100
        }
    }

    response = client.post(
        "/api/v1/query",
        json={"query": "How does Spring Boot work?"}
    )

    assert response.status_code == 200
    assert response.json()["answer"].startswith("Spring Boot")
    assert len(response.json()["sources"]) == 1
    mock_answer.assert_called_once()


def test_query_validation():
    response = client.post(
        "/api/v1/query",
        json={"query": "Hi"}
    )

    assert response.status_code == 422


def test_empty_query():
    response = client.post(
        "/api/v1/query",
        json={"query": ""}
    )

    assert response.status_code == 422
