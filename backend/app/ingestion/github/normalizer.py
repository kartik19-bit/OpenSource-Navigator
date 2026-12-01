from datetime import datetime, timezone
from app.ingestion.utils import generate_content_hash


def normalize_github_record(
    record: dict,
    source_type: str
) -> dict | None:

    body = (record.get("body") or "").strip()

    if source_type == "github_issue":
        external_id = f"issue:{record['number']}"

        # Quality check: Skip empty or trivial 1-word issues
        if not body and len(record.get("title", "")) < 10:
            return None

        content = (
            f"Issue: {record['title']}\n\n"
            f"Description:\n{body if body else 'No additional description provided.'}"
        )

        metadata = {
            "number": record["number"],
            "state": record["state"],
            "labels": [
                label["name"]
                for label in record.get("labels", [])
            ],
            "author": record.get("user", {}).get("login"),
            "comments": record.get("comments", 0),
        }

        source_created_at = record.get("created_at")
        source_updated_at = record.get("updated_at")

    elif source_type == "github_pr":
        external_id = f"pr:{record['number']}"

        # Quality check: Skip trivial 1-word PRs
        if not body and len(record.get("title", "")) < 10:
            return None

        content = (
            f"Pull Request: {record['title']}\n\n"
            f"Description:\n{body if body else 'No description provided.'}"
        )

        metadata = {
            "number": record["number"],
            "state": record["state"],
            "author": record.get("user", {}).get("login"),
            "merged": record.get("merged", False),
            "draft": record.get("draft", False),
        }

        source_created_at = record.get("created_at")
        source_updated_at = record.get("updated_at")

    elif source_type == "github_release":
        external_id = f"release:{record['id']}"

        content = (
            f"Release: {record['name'] or record['tag_name']}\n\n"
            f"Tag: {record['tag_name']}\n\n"
            f"Release notes:\n{body if body else 'No release notes.'}"
        )

        metadata = {
            "tag_name": record["tag_name"],
            "draft": record.get("draft", False),
            "prerelease": record.get("prerelease", False),
            "author": record.get("author", {}).get("login"),
        }

        source_created_at = record.get("created_at")
        source_updated_at = record.get("published_at")

    else:
        raise ValueError(f"Unsupported source type: {source_type}")

    title = record.get("title") or record.get("name") or record.get("tag_name")

    if not title:
        raise ValueError("GitHub record has no usable title")

    normalized = {
        "source_type": source_type,
        "external_id": external_id,
        "title": title,
        "content": content,
        "source_url": record["html_url"],
        "metadata": metadata,
        "source_created_at": (
            datetime.fromisoformat(source_created_at.replace("Z", "+00:00"))
            if source_created_at else None
        ),
        "source_updated_at": (
            datetime.fromisoformat(source_updated_at.replace("Z", "+00:00"))
            if source_updated_at else None
        ),
    }

    normalized["content_hash"] = generate_content_hash(
        normalized["title"],
        normalized["content"]
    )

    return normalized


def normalize_repository_data(data: dict) -> list[dict]:

    documents = []

    for issue in data.get("issues", []):
        doc = normalize_github_record(issue, "github_issue")
        if doc:
            documents.append(doc)

    for pr in data.get("pull_requests", []):
        doc = normalize_github_record(pr, "github_pr")
        if doc:
            documents.append(doc)

    for release in data.get("releases", []):
        doc = normalize_github_record(release, "github_release")
        if doc:
            documents.append(doc)

    return documents
