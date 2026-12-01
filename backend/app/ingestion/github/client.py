import httpx

from typing import Iterator

from app.core.config import settings


class GitHubAPIError(Exception):
    pass


class GitHubClient:

    BASE_URL = "https://api.github.com"

    def __init__(self):
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "OpenSourceNavigator/1.0"
        }

        if settings.GITHUB_TOKEN:
            headers["Authorization"] = (
                f"Bearer {settings.GITHUB_TOKEN}"
            )

        self.client = httpx.Client(
            base_url=self.BASE_URL,
            headers=headers,
            timeout=30,
            follow_redirects=True
        )

    def close(self):
        self.client.close()

    def get(self, endpoint: str, params: dict | None = None):
        response = self.client.get(
            endpoint,
            params=params
        )

        if response.status_code in (403, 429):
            remaining = response.headers.get(
                "X-RateLimit-Remaining"
            )
            reset = response.headers.get(
                "X-RateLimit-Reset"
            )
            retry_after = response.headers.get("Retry-After")

            if remaining == "0" or retry_after:
                raise GitHubAPIError(
                    f"GitHub rate limit reached. "
                    f"Remaining: {remaining}, "
                    f"Reset: {reset}, "
                    f"Retry-After: {retry_after}"
                )

        if response.is_error:
            raise GitHubAPIError(
                f"GitHub API error {response.status_code}: "
                f"{response.text}"
            )

        return response

    def paginate(
        self,
        endpoint: str,
        params: dict | None = None,
        max_pages: int | None = None
    ) -> Iterator[dict]:

        response = self.get(
            endpoint,
            params=params or {"per_page": 100}
        )

        page_count = 0

        while True:
            data = response.json()

            if not isinstance(data, list):
                raise GitHubAPIError(
                    "Expected a list from GitHub API"
                )

            for item in data:
                yield item

            page_count += 1

            if max_pages and page_count >= max_pages:
                break

            next_url = response.links.get("next", {}).get("url")

            if not next_url:
                break

            response = self.get(next_url)

    def get_issues(
        self,
        owner: str,
        repo: str,
        max_pages: int | None = None
    ) -> Iterator[dict]:

        endpoint = f"/repos/{owner}/{repo}/issues"

        for issue in self.paginate(
            endpoint,
            params={
                "state": "all",
                "per_page": 100
            },
            max_pages=max_pages
        ):
            # GitHub's issues endpoint also returns pull requests.
            if "pull_request" not in issue:
                yield issue

    def get_pull_requests(
        self,
        owner: str,
        repo: str,
        max_pages: int | None = None
    ) -> Iterator[dict]:

        endpoint = f"/repos/{owner}/{repo}/pulls"

        yield from self.paginate(
            endpoint,
            params={
                "state": "all",
                "per_page": 100
            },
            max_pages=max_pages
        )

    def get_releases(
        self,
        owner: str,
        repo: str,
        max_pages: int | None = None
    ) -> Iterator[dict]:

        endpoint = f"/repos/{owner}/{repo}/releases"

        yield from self.paginate(
            endpoint,
            params={
                "per_page": 100
            },
            max_pages=max_pages
        )