from app.ingestion.github.client import GitHubClient


def fetch_repository_data(
    owner: str,
    repo: str,
    max_pages: int = 5
) -> dict:

    client = GitHubClient()

    try:
        issues = list(
            client.get_issues(owner, repo, max_pages)
        )

        pull_requests = list(
            client.get_pull_requests(owner, repo, max_pages)
        )

        releases = list(
            client.get_releases(owner, repo, max_pages)
        )

        return {
            "repository": f"{owner}/{repo}",
            "issues": issues,
            "pull_requests": pull_requests,
            "releases": releases,
            "statistics": {
                "issues": len(issues),
                "pull_requests": len(pull_requests),
                "releases": len(releases)
            }
        }

    finally:
        client.close()