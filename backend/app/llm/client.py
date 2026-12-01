from functools import lru_cache

from openai import OpenAI

from app.core.config import settings


@lru_cache(maxsize=1)
def get_openai_client() -> OpenAI:
    return OpenAI(
        api_key=settings.OPENAI_API_KEY,
        timeout=60.0,
        max_retries=2,
    )


def generate_response(
    system_prompt: str,
    user_prompt: str,
) -> str:

    client = get_openai_client()

    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=350,
        temperature=0.2,
    )

    return response.choices[0].message.content or ""


def stream_response(
    system_prompt: str,
    user_prompt: str,
):
    """Yields streaming tokens from OpenAI as they arrive."""
    client = get_openai_client()

    stream = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=350,
        temperature=0.2,
        stream=True,
    )

    for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            yield delta
