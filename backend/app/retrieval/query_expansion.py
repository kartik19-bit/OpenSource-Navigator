import re

def expand_query_intents(query: str) -> list[str]:
    """
    Production-Grade Query Expansion (HyDE / Multi-Query variant).
    Decomposes abstract developer questions into concrete architectural facets.
    """
    q_lower = query.lower()
    queries = [query]

    # Pattern: Performance / Latency / Speed
    if any(k in q_lower for k in ["latency", "performance", "slow", "speed", "throughput", "optimize", "tuning"]):
        if "spring" in q_lower or "boot" in q_lower:
            queries.extend([
                "Spring Boot database connection pool HikariCP configuration properties",
                "Spring Boot Task Execution scheduling ThreadPoolTaskExecutor virtual threads",
                "Spring Boot caching provider Redis Caffeine auto configuration",
                "Spring Boot WebClient reactive non blocking client",
            ])
        elif "redis" in q_lower:
            queries.extend([
                "Redis latency monitoring slowlog maxmemory-policy configuration",
                "Redis pipeline batch commands multi io threads",
            ])
        elif "kafka" in q_lower:
            queries.extend([
                "Kafka producer consumer batch size linger ms compression type",
                "Kafka partition throughput consumer group concurrency",
            ])

    # Pattern: Security / Auth / Token
    elif any(k in q_lower for k in ["security", "auth", "oauth", "jwt", "csrf"]):
        if "spring" in q_lower or "boot" in q_lower:
            queries.extend([
                "Spring Security SecurityFilterChain OAuth2 resource server JWT",
                "Spring Security CSRF protection configuration authentication manager",
            ])

    # Pattern: Database / Connection / Transaction
    elif any(k in q_lower for k in ["database", "sql", "datasource", "transaction"]):
        if "spring" in q_lower or "boot" in q_lower:
            queries.extend([
                "Spring Boot SQL Databases datasource connection pool HikariCP",
                "Spring Data JPA transaction management query methods batching",
            ])

    # Deduplicate while preserving order
    seen = set()
    return [q for q in queries if not (q.lower() in seen or seen.add(q.lower()))]

