from app.llm.prompt_builder import build_user_prompt
from app.llm.client import generate_response, stream_response
from app.llm.prompts import SYSTEM_PROMPT


def generate_rag_answer(query: str, context: str, chat_history: list[dict] | None = None) -> str:
    user_prompt = build_user_prompt(
        query=query,
        context=context,
        chat_history=chat_history,
    )

    answer = generate_response(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )

    return answer


def stream_rag_answer(query: str, context: str, chat_history: list[dict] | None = None):
    user_prompt = build_user_prompt(
        query=query,
        context=context,
        chat_history=chat_history,
    )

    yield from stream_response(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )
