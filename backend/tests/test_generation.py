
from llm.generator import generate_rag_answer
query = "Why can a Spring Boot application lose PostgreSQL connections after being idle?"

context = """
[Source 1]
Title: HikariCP Configuration
Source type: documentation
URL: https://docs.spring.io/spring-boot/reference/data/sql.html

Content:
Spring Boot uses HikariCP as its default JDBC connection pool
when available. Connection pool properties can be configured
using spring.datasource.hikari.

[Source 2]
Title: PostgreSQL Connection Management
Source type: documentation
URL: https://www.postgresql.org/docs/current/runtime-config-connection.html

Content:
PostgreSQL provides configuration options for managing
client connections and connection timeouts.
"""

answer = generate_rag_answer(
    query=query,
    context=context,
)

print("\nGenerated Answer:\n")
print(answer)
