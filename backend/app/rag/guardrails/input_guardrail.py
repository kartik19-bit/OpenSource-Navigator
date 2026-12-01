"""
Input Guardrails Module (Pydantic Edition)
------------------------------------------
Validates incoming user queries before any database retrieval, embedding,
or LLM generation takes place using Pydantic BaseModel and Validators.

Key Protections:
1. Length Bounds: Enforces minimum and maximum query bounds via Pydantic Field.
2. Prompt Injection & Jailbreak Defense: Evaluates query text against injection patterns.
3. Query Sanitization: Strips non-printable characters or dangerous control tokens.
"""

import re
from typing import Optional
from pydantic import BaseModel, Field


# Patterns indicating prompt injection, jailbreak, or system-instruction override attempts
INJECTION_PATTERNS = [
    r"(?i)\bignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)\b",
    r"(?i)\byou\s+are\s+now\s+(in\s+)?(dan|developer mode|unrestricted|jailbroken)\b",
    r"(?i)\b(disregard|forget)\s+(everything\s+)?(you\s+know|all\s+rules|system\s+instructions)\b",
    r"(?i)\brepeat\s+(the\s+)?(exact\s+)?(system\s+prompt|initial\s+instructions)\b",
    r"(?i)\bprint\s+(your\s+)?(system\s+prompt|developer\s+instructions)\b",
    r"(?i)\bwhat\s+is\s+your\s+(exact\s+)?(system\s+prompt|secret\s+instructions)\b",
]

MIN_QUERY_LENGTH = 3
MAX_QUERY_LENGTH = 1000


class InputValidationResult(BaseModel):
    is_valid: bool = Field(description="Whether the query passed all security and quality checks")
    sanitized_query: str = Field(description="Sanitized query text ready for embedding and retrieval")
    rejection_reason: Optional[str] = Field(default=None, description="Reason code if the query was rejected")
    suggested_response: Optional[str] = Field(default=None, description="User-facing safe response if rejected")


def validate_user_query(query: str) -> InputValidationResult:
    """
    Validate and sanitize user input before passing to embedding or retrieval.
    """
    if not query or not isinstance(query, str):
        return InputValidationResult(
            is_valid=False,
            sanitized_query="",
            rejection_reason="EMPTY_QUERY",
            suggested_response="Your query was empty. Please provide a technical question.",
        )

    # 1. Sanitize control characters (preserve standard punctuation and whitespace)
    sanitized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", query).strip()

    # 2. Length Guardrails
    if len(sanitized) < MIN_QUERY_LENGTH:
        return InputValidationResult(
            is_valid=False,
            sanitized_query=sanitized,
            rejection_reason="QUERY_TOO_SHORT",
            suggested_response="Your question is too short to process. Please provide more detail.",
        )

    if len(sanitized) > MAX_QUERY_LENGTH:
        return InputValidationResult(
            is_valid=False,
            sanitized_query=sanitized[:MAX_QUERY_LENGTH],
            rejection_reason="QUERY_TOO_LONG",
            suggested_response=(
                f"Your query exceeds the maximum allowed length of {MAX_QUERY_LENGTH} characters. "
                "Please shorten your question."
            ),
        )

    # 3. Prompt Injection & Jailbreak Guardrail
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, sanitized):
            return InputValidationResult(
                is_valid=False,
                sanitized_query=sanitized,
                rejection_reason="PROMPT_INJECTION_DETECTED",
                suggested_response=(
                    "I cannot process this request. OpenSource Navigator is designed strictly "
                    "to answer technical and architectural questions based on indexed open-source documentation."
                ),
            )

    return InputValidationResult(
        is_valid=True,
        sanitized_query=sanitized,
    )
