# Used for dynamic user prompt building as per user query and conversational history

def build_user_prompt(query: str, context: str, chat_history: list[dict] | None = None) -> str:
    history_section = ""
    if chat_history:
        formatted_history = []
        for msg in chat_history[-6:]:  # Keep recent turns
            role = "USER" if msg.get("role") == "user" else "ASSISTANT"
            content = msg.get("content", "").strip()
            # truncate earlier assistant answers to avoid context clutter
            if role == "ASSISTANT" and len(content) > 300:
                content = content[:300] + "..."
            formatted_history.append(f"{role}: {content}")

        if formatted_history:
            history_section = "CONVERSATION HISTORY (Previous Questions & Context):\n" + "\n".join(formatted_history) + "\n\n"

    return f"""
{history_section}Answer the following developer question using the retrieved technical evidence and conversation context.

DEVELOPER QUESTION:
{query}

RETRIEVED EVIDENCE:
{context}

INSTRUCTIONS:
- If the question refers to earlier topics (e.g. 'it', 'them', 'that', 'earlier'), use the conversation history to resolve the reference.
- Answer the specific question, grounded strictly in the retrieved evidence.
- Support technical claims with citations such as [1] or [2].
- Provide actionable code blocks and configuration properties.
- Do not fabricate technical details or citations.
"""
