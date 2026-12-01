from app.ingestion.documentation.crawler import (
    fetch_page,
    BASE_URL
)
from app.ingestion.documentation.extractor import extract_document

html = fetch_page(BASE_URL)

document = extract_document(html, BASE_URL)

if document:
    print("Title:", document["title"])
    print("Source:", document["source_url"])
    print("Content length:", len(document["content"]))
    print("\nExtracted content preview:\n")
    print(document["content"][:2000])
else:
    print("No meaningful content extracted.")