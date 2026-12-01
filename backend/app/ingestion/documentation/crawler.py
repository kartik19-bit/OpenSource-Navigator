import httpx
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup


# Comprehensive seed URLs covering Spring Framework, Data JPA, Security, Cloud, WebFlux & Boot
SEED_URLS = [
    # --- 1. Spring Boot Core & Data ---
    "https://docs.spring.io/spring-boot/reference/data/sql.html",
    "https://docs.spring.io/spring-boot/reference/data/nosql.html",
    "https://docs.spring.io/spring-boot/reference/features/spring-application.html",
    "https://docs.spring.io/spring-boot/reference/features/external-config.html",
    "https://docs.spring.io/spring-boot/reference/features/profiles.html",
    "https://docs.spring.io/spring-boot/reference/web/servlet.html",
    "https://docs.spring.io/spring-boot/reference/web/reactive.html",
    "https://docs.spring.io/spring-boot/reference/actuator/endpoints.html",
    "https://docs.spring.io/spring-boot/reference/actuator/monitoring.html",
    "https://docs.spring.io/spring-boot/reference/features/security.html",
    "https://docs.spring.io/spring-boot/reference/messaging/kafka.html",
    "https://docs.spring.io/spring-boot/reference/features/caching.html",
    "https://docs.spring.io/spring-boot/reference/testing/index.html",

    # --- 2. Spring Framework (DI, IoC, AOP, Transactions, WebFlux) ---
    "https://docs.spring.io/spring-framework/reference/core/beans.html",
    "https://docs.spring.io/spring-framework/reference/core/aop.html",
    "https://docs.spring.io/spring-framework/reference/data-access/transaction.html",
    "https://docs.spring.io/spring-framework/reference/web/webmvc.html",
    "https://docs.spring.io/spring-framework/reference/web/webflux.html",
    "https://docs.spring.io/spring-framework/reference/web/webflux-webclient.html",

    # --- 3. Spring Data JPA (Repositories, Query Methods, Auditing) ---
    "https://docs.spring.io/spring-data/jpa/reference/jpa/repositories.html",
    "https://docs.spring.io/spring-data/jpa/reference/jpa/query-methods.html",
    "https://docs.spring.io/spring-data/jpa/reference/jpa/auditing.html",

    # --- 4. Spring Security (Architecture, Filters, OAuth2, Authentication) ---
    "https://docs.spring.io/spring-security/reference/servlet/architecture.html",
    "https://docs.spring.io/spring-security/reference/servlet/authentication/index.html",
    "https://docs.spring.io/spring-security/reference/servlet/oauth2/index.html",
    "https://docs.spring.io/spring-security/reference/servlet/exploits/csrf.html",
]


def fetch_page(url: str) -> str:
    headers = {
        "User-Agent": "OpenSourceNavigator/1.0"
    }

    with httpx.Client(
        headers=headers,
        timeout=30,
        follow_redirects=True
    ) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.text


def discover_links(html: str, current_url: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    links = set()

    for anchor in soup.find_all("a", href=True):
        raw_href = anchor["href"].split("#")[0].strip()
        if not raw_href:
            continue

        absolute_url = urljoin(current_url, raw_href)
        parsed = urlparse(absolute_url)

        # Allow docs.spring.io reference documentation across Spring projects
        if (
            parsed.netloc == "docs.spring.io"
            and (
                parsed.path.startswith("/spring-boot/reference/")
                or parsed.path.startswith("/spring-framework/reference/")
                or parsed.path.startswith("/spring-security/reference/")
                or parsed.path.startswith("/spring-data/jpa/reference/")
                or parsed.path.startswith("/spring-cloud-commons/reference/")
            )
            and parsed.path.endswith(".html")
            and parsed.scheme == "https"
        ):
            links.add(absolute_url)

    return sorted(links)


def crawl_documentation(max_pages: int = 40) -> list[dict]:
    to_visit = list(SEED_URLS)
    visited = set()
    documents = []

    while to_visit and len(documents) < max_pages:
        url = to_visit.pop(0)
        if url in visited:
            continue

        visited.add(url)

        try:
            html = fetch_page(url)
            documents.append({
                "url": url,
                "html": html
            })

            # Discover further reference guide pages
            for link in discover_links(html, url):
                if link not in visited and link not in to_visit:
                    to_visit.append(link)

        except httpx.HTTPError as exc:
            print(f"Failed to fetch {url}: {exc}")

    return documents
