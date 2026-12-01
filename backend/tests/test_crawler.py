from app.ingestion.documentation.crawler import (
    fetch_page,
    discover_links,
    BASE_URL
)

html = fetch_page(BASE_URL)

print("HTML downloaded:", len(html), "characters")

urls = discover_links(html, BASE_URL)

print("Discovered URLs:", len(urls))

for url in urls[:10]:
    print(url)