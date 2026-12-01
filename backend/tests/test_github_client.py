from itertools import islice

from app.ingestion.github.client import GitHubClient


client = GitHubClient()

owner = "spring-projects"
repo = "spring-boot"

try:
    issues = list(islice(
        client.get_issues(owner, repo, max_pages=1), 5
    ))

    pull_requests = list(islice(
        client.get_pull_requests(owner, repo, max_pages=1), 5
    ))

    releases = list(islice(
        client.get_releases(owner, repo, max_pages=1), 5
    ))

    print("Issues fetched:", len(issues))
    print("PRs fetched:", len(pull_requests))
    print("Releases fetched:", len(releases))

    if issues:
        print("\nSample issue:", issues[0]["title"])

    if pull_requests:
        print("\nSample PR:", pull_requests[0]["title"])

    if releases:
        print("\nSample release:", releases[0]["tag_name"])

finally:
    client.close()