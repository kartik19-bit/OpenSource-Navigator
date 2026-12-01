from app.ingestion.github.fetcher import fetch_repository_data
from app.ingestion.github.normalizer import normalize_repository_data


data = fetch_repository_data(
    owner="spring-projects",
    repo="spring-boot",
    max_pages=2
)

documents = normalize_repository_data(data)

print("Total normalized documents:", len(documents))

for document in documents[:5]:
    print("\nType:", document["source_type"])
    print("ID:", document["external_id"])
    print("Title:", document["title"])
    print("Content length:", len(document["content"]))
    print("Hash:", document["content_hash"])