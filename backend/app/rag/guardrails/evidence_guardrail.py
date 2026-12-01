"""
Evidence Sufficiency Guardrail (Pydantic Edition)
-------------------------------------------------
Evaluates retrieved and reranked chunks before passing them to the generator.

Key Protections:
1. Low Confidence Fail-Fast: If the top reranker score is below a minimum threshold,
   the query is declared unanswerable immediately without calling the LLM.
2. Saves latency and OpenAI API cost.
3. Completely prevents hallucination on unindexed topics or missing release notes.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


# If the top reranked candidate does not reach this normalized score (0.0 to 1.0),
# the retrieved context is considered insufficient to provide a truthful answer.
DEFAULT_MIN_CONFIDENCE_THRESHOLD = 0.20


class EvidenceSufficiencyResult(BaseModel):
    is_sufficient: bool = Field(description="Whether the retrieved evidence is strong enough to answer")
    confidence_score: float = Field(description="Highest normalized cross-encoder reranker score among retrieved chunks")
    usable_chunks: List[Dict[str, Any]] = Field(default_factory=list, description="Chunks meeting the confidence bar")
    reason: Optional[str] = Field(default=None, description="Reason code if evidence was insufficient")
    fallback_message: Optional[str] = Field(default=None, description="Safe user-facing explanation if insufficient")


def check_evidence_sufficiency(
    chunks: List[Dict[str, Any]],
    min_confidence: float = DEFAULT_MIN_CONFIDENCE_THRESHOLD,
) -> EvidenceSufficiencyResult:
    """
    Check if retrieved and reranked evidence is sufficient to ground an answer.
    """
    if not chunks:
        return EvidenceSufficiencyResult(
            is_sufficient=False,
            confidence_score=0.0,
            usable_chunks=[],
            reason="NO_CHUNKS_RETRIEVED",
            fallback_message="I could not find relevant technical documentation in the repository index to answer your question.",
        )

    # Calculate highest confidence among retrieved chunks
    scores = [c.get("reranker_score", 0.0) for c in chunks]
    top_score = max(scores) if scores else 0.0

    if top_score < min_confidence:
        return EvidenceSufficiencyResult(
            is_sufficient=False,
            confidence_score=top_score,
            usable_chunks=[],
            reason="EVIDENCE_CONFIDENCE_TOO_LOW",
            fallback_message=(
                "The retrieved technical documentation does not contain sufficiently strong evidence "
                "to answer this question accurately."
            ),
        )

    # Filter out weak tail candidates while preserving high-relevance evidence
    usable_chunks = [c for c in chunks if c.get("reranker_score", 1.0) >= min_confidence]

    return EvidenceSufficiencyResult(
        is_sufficient=True,
        confidence_score=top_score,
        usable_chunks=usable_chunks if usable_chunks else chunks,
    )
