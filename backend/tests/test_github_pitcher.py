from app.ingestion.github.fetcher import fetch_repository_data


data = fetch_repository_data(
    owner="spring-projects",
    repo="spring-boot",
    max_pages=1
)

print("Repository:", data["repository"])
print("\nStatistics:", data["statistics"])

for issue in data["issues"][:2]:
    print("\nIssue:", issue["title"])

for pr in data["pull_requests"][:2]:
    print("\nPR:", pr["title"])

for release in data["releases"][:2]:
    print("\nRelease:", release["tag_name"])