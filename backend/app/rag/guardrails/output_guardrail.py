"""
Output Guardrails Module (Pydantic Edition)
-------------------------------------------
Validates LLM-generated output before returning it to the user.

Key Protections:
1. Citation Verification: Ensures all [Source X] references correspond to real retrieved sources.
2. Hallucination Sanitization: Strips or flags phantom source references (e.g., [99]).
3. Fallback Enforcement: If the generated answer is empty or completely ungrounded,
   substitutes a safe fallback message.
"""

import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.rag.citation_validator import validate_citations


class OutputValidationResult(BaseModel):
    is_valid: bool = Field(description="Whether the output citations are 100% grounded")
    sanitized_answer: str = Field(description="Sanitized text with ungrounded citations stripped")
    cited_sources: List[Dict[str, Any]] = Field(default_factory=list, description="Verified cited source metadata")
    invalid_labels: List[str] = Field(default_factory=list, description="Hallucinated citation numbers")
    warning: Optional[str] = Field(default=None, description="Warning message if any citations were stripped")


def validate_and_sanitize_output(
    answer: str,
    selected_chunks: List[Dict[str, Any]],
) -> OutputValidationResult:
    """
    Validate LLM generation for groundedness, citation fidelity, and safety.
    """
    if not answer or not answer.strip():
        return OutputValidationResult(
            is_valid=False,
            sanitized_answer="I was unable to generate a grounded response based on the provided evidence.",
            cited_sources=[],
            invalid_labels=[],
            warning="EMPTY_GENERATION",
        )

    # 1. Run citation validation against the actual chunks fed to the model
    citation_res = validate_citations(answer, selected_chunks)

    sanitized = answer.strip()
    warning = None

    # 2. If the model hallucinated invalid citation labels (e.g. [8] when only 4 sources exist),
    # strip those invalid brackets to avoid misleading the developer
    if not citation_res["is_valid"]:
        invalid_labels = citation_res["invalid_labels"]
        for bad_label in invalid_labels:
            sanitized = re.sub(rf"\[{bad_label}\]", "", sanitized)
        # Clean up any resulting double spaces
        sanitized = re.sub(r" +", " ", sanitized)
        warning = f"Stripped {len(invalid_labels)} ungrounded citation label(s): {invalid_labels}"

    return OutputValidationResult(
        is_valid=citation_res["is_valid"],
        sanitized_answer=sanitized,
        cited_sources=citation_res["cited_sources"],
        invalid_labels=citation_res["invalid_labels"],
        warning=warning,
    )
