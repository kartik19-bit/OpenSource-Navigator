
from dotenv import load_dotenv
load_dotenv()

from langfuse import get_client

langfuse = get_client()

with langfuse.start_as_current_observation(
    as_type="span",
    name="opensource-navigator-test"
) as span:
    span.update(
        input={"query": "How does Spring Boot work?"},
        output={"status": "Langfuse connected"}
    )

langfuse.flush()

print("Langfuse test trace submitted.")
