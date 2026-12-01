from sqlalchemy.orm import Session
from langfuse import get_client

from app.core.config import settings
from app.rag.citation_validator import validate_citations
from app.rag.context_builder import build_context
from app.retrieval.hybrid import hybrid_search
from app.llm.generator import generate_rag_answer, stream_rag_answer
from app.rag.guardrails import (
    validate_user_query,
    check_evidence_sufficiency,
    validate_and_sanitize_output,
)


def get_langfuse_client():
    try:
        return get_client()
    except Exception:
        return None


def resolve_repo_scope(query: str, explicit_repo: str | None = None) -> str | None:
    """Automatically detect repository scope from query intent to prevent cross-repo pollution."""
    if explicit_repo:
        return explicit_repo
    q = query.lower()
    if "spring" in q or "boot" in q:
        return "spring"
    if "redis" in q:
        return "redis"
    if "kafka" in q:
        return "kafka"
    if "hibernate" in q:
        return "hibernate"
    if "compose" in q or "docker" in q:
        return "compose"
    return None


def answer_question(
    db: Session,
    query: str,
    retrieval_k: int = 25,
    final_k: int = 6,
    context_budget: int = 4200,
    chat_history: list[dict] | None = None,
) -> dict:
    langfuse = get_langfuse_client()

    # If Langfuse is available, wrap the execution in a root observation span
    if langfuse:
        with langfuse.start_as_current_observation(
            as_type="span",
            name="rag-pipeline-query",
        ) as root_span:
            root_span.update(input={"query": query})
            response = _execute_pipeline(
                db=db,
                query=query,
                retrieval_k=retrieval_k,
                final_k=final_k,
                context_budget=context_budget,
                langfuse=langfuse,
                chat_history=chat_history,
            )
            root_span.update(output=response)
            return response

    return _execute_pipeline(
        db=db,
        query=query,
        retrieval_k=retrieval_k,
        final_k=final_k,
        context_budget=context_budget,
        langfuse=None,
        chat_history=chat_history,
    )


def _execute_pipeline(
    db: Session,
    query: str,
    retrieval_k: int,
    final_k: int,
    context_budget: int,
    langfuse,
    chat_history: list[dict] | None = None,
) -> dict:
    # ---------------------------------------------------------
    # STAGE 1: Input Guardrails (Validation, Sanitization, Injection Defense)
    # ---------------------------------------------------------
    input_guard = validate_user_query(query)
    if not input_guard.is_valid:
        return {
            "query": query,
            "answer": input_guard.suggested_response,
            "sources": [],
            "retrieved_chunks": 0,
            "used_chunks": 0,
            "estimated_context_tokens": 0,
            "guardrail_status": {
                "passed": False,
                "stage": "INPUT_GUARDRAIL",
                "reason": input_guard.rejection_reason,
            },
        }

    clean_query = input_guard.sanitized_query
    target_repo = resolve_repo_scope(clean_query)

    # ---------------------------------------------------------
    # STAGE 2: Hybrid Retrieval + Reranking
    # ---------------------------------------------------------
    if langfuse:
        with langfuse.start_as_current_observation(
            as_type="span",
            name="hybrid-retrieval-and-reranking",
        ) as retrieval_span:
            retrieved_chunks = hybrid_search(
                db,
                clean_query,
                retrieval_k=retrieval_k,
                top_k=final_k,
                repo_name=target_repo,
            )
            retrieval_span.update(
                input={"query": clean_query, "retrieval_k": retrieval_k, "final_k": final_k},
                output={
                    "retrieved_count": len(retrieved_chunks),
                    "document_ids": list({
                        str(c.get("document_id"))
                        for c in retrieved_chunks
                    }),
                },
            )
    else:
        retrieved_chunks = hybrid_search(
            db,
            clean_query,
            retrieval_k=retrieval_k,
            top_k=final_k,
            repo_name=target_repo,
        )

    # ---------------------------------------------------------
    # STAGE 3: Evidence Sufficiency Check (Fail-Fast Gate)
    # ---------------------------------------------------------
    sufficiency_check = check_evidence_sufficiency(retrieved_chunks)
    if not sufficiency_check.is_sufficient:
        return {
            "query": clean_query,
            "answer": sufficiency_check.fallback_message,
            "sources": [],
            "retrieved_chunks": len(retrieved_chunks),
            "used_chunks": 0,
            "estimated_context_tokens": 0,
            "guardrail_status": {
                "passed": False,
                "stage": "EVIDENCE_SUFFICIENCY",
                "confidence_score": sufficiency_check.confidence_score,
                "reason": sufficiency_check.reason,
            },
        }

    usable_chunks = sufficiency_check.usable_chunks

    # ---------------------------------------------------------
    # STAGE 4: Context Isolation (Structured XML Boundaries)
    # ---------------------------------------------------------
    if langfuse:
        with langfuse.start_as_current_observation(
            as_type="span",
            name="context-building",
        ) as context_span:
            context_result = build_context(
                chunks=usable_chunks,
                token_budget=context_budget,
            )
            selected_chunks = context_result["selected_chunks"]
            context_span.update(
                input={"token_budget": context_budget, "input_chunks": len(usable_chunks)},
                output={
                    "selected_chunks_count": len(selected_chunks),
                    "estimated_tokens": context_result["estimated_tokens"],
                },
            )
    else:
        context_result = build_context(
            chunks=usable_chunks,
            token_budget=context_budget,
        )
        selected_chunks = context_result["selected_chunks"]

    if not selected_chunks:
        return {
            "query": clean_query,
            "answer": "I could not construct sufficient context to answer this question.",
            "sources": [],
            "retrieved_chunks": len(retrieved_chunks),
            "used_chunks": 0,
            "estimated_context_tokens": 0,
            "guardrail_status": {"passed": False, "stage": "CONTEXT_BUILDER"},
        }

    # ---------------------------------------------------------
    # STAGE 5: LLM Answer Generation
    # ---------------------------------------------------------
    if langfuse:
        with langfuse.start_as_current_observation(
            as_type="generation",
            name="llm-answer-generation",
            model=settings.OPENAI_MODEL,
        ) as gen_span:
            raw_answer = generate_rag_answer(
                query=clean_query,
                context=context_result["context"],
                chat_history=chat_history,
            )
            gen_span.update(
                input={"query": clean_query, "context_length": len(context_result["context"])},
                output=raw_answer,
            )
    else:
        raw_answer = generate_rag_answer(
            query=clean_query,
            context=context_result["context"],
            chat_history=chat_history,
        )

    # ---------------------------------------------------------
    # STAGE 6: Citation + Output Validation & Sanitization
    # ---------------------------------------------------------
    output_guard = validate_and_sanitize_output(
        answer=raw_answer,
        selected_chunks=selected_chunks,
    )

    final_answer = output_guard.sanitized_answer
    cited_sources = output_guard.cited_sources

    # ---------------------------------------------------------
    # STAGE 7: Final Validated Response
    # ---------------------------------------------------------
    return {
        "query": clean_query,
        "answer": final_answer,
        "context": context_result["context"],
        "citation_validation": {
            "is_valid": output_guard.is_valid,
            "cited_labels": [s["label"] for s in cited_sources],
            "invalid_labels": output_guard.invalid_labels,
            "warning": output_guard.warning,
        },
        "sources": cited_sources,
        "retrieved_chunks": len(retrieved_chunks),
        "used_chunks": len(selected_chunks),
        "estimated_context_tokens": context_result["estimated_tokens"],
        "guardrail_status": {
            "passed": True,
            "evidence_confidence": sufficiency_check.confidence_score,
            "citation_valid": output_guard.is_valid,
        },
    }


def stream_answer_question(
    db: Session,
    query: str,
    retrieval_k: int = 25,
    final_k: int = 6,
    context_budget: int = 4200,
    chat_history: list[dict] | None = None,
):
    """
    Generator yielding Server-Sent Events (SSE):
    1. {"event": "meta", "data": {...sources, context_stats, guardrail_status...}}
    2. {"event": "delta", "data": {"text": "word"}}
    3. {"event": "done", "data": {...final citation validation...}}
    """
    import json

    # STAGE 1: Input Guardrail
    input_guard = validate_user_query(query)
    if not input_guard.is_valid:
        yield f"event: error\ndata: {json.dumps({'error': input_guard.rejection_reason})}\n\n"
        return

    clean_query = input_guard.sanitized_query
    target_repo = resolve_repo_scope(clean_query)

    # Resolve search query with conversation memory if query is short / referential
    search_query = clean_query
    if chat_history and any(w in clean_query.lower().split() for w in ["it", "them", "that", "this", "also", "how", "why"]):
        for prev in reversed(chat_history):
            if prev.get("role") == "user" and prev.get("content"):
                prev_text = prev.get("content", "").strip()
                if prev_text and prev_text != clean_query:
                    search_query = f"{prev_text} {clean_query}"
                    if not target_repo:
                        target_repo = resolve_repo_scope(search_query)
                    break

    # STAGE 2: Hybrid Retrieval + Reranking (Preserves full final_k=6 context)
    retrieved_chunks = hybrid_search(
        db,
        search_query,
        retrieval_k=retrieval_k,
        top_k=final_k,
        repo_name=target_repo,
    )

    # STAGE 3: Evidence Sufficiency Check
    sufficiency_check = check_evidence_sufficiency(retrieved_chunks)
    if not sufficiency_check.is_sufficient:
        fallback_msg = sufficiency_check.fallback_message
        yield f"event: delta\ndata: {json.dumps({'text': fallback_msg})}\n\n"
        yield f"event: done\ndata: {json.dumps({'sources': [], 'context_stats': {'retrieved_chunks': len(retrieved_chunks), 'used_chunks': 0, 'estimated_context_tokens': 0}, 'guardrail_status': {'passed': False, 'stage': 'EVIDENCE_SUFFICIENCY'}})}\n\n"
        return

    # STAGE 4: Context Building
    usable_chunks = sufficiency_check.usable_chunks
    context_result = build_context(chunks=usable_chunks, token_budget=context_budget)
    selected_chunks = context_result["selected_chunks"]

    if not selected_chunks:
        yield f"event: delta\ndata: {json.dumps({'text': 'I could not construct sufficient context to answer this question.'})}\n\n"
        yield f"event: done\ndata: {json.dumps({'sources': [], 'context_stats': {'retrieved_chunks': len(retrieved_chunks), 'used_chunks': 0, 'estimated_context_tokens': 0}, 'guardrail_status': {'passed': False, 'stage': 'CONTEXT_BUILDER'}})}\n\n"
        return

    # Build sources array with labels
    sources = []
    for idx, c in enumerate(selected_chunks):
        label = str(idx + 1)
        raw_score = c.get("reranker_score") or c.get("rrf_score") or 0.75
        content_preview = (c.get("content") or c.get("chunk_content") or "").strip()
        if len(content_preview) > 350:
            content_preview = content_preview[:350] + "..."

        sources.append({
            "label": label,
            "title": c.get("document_title") or c.get("title") or "Source Document",
            "source_type": c.get("source_type") or "doc",
            "url": c.get("source_url") or c.get("url") or "",
            "document_id": str(c.get("document_id") or ""),
            "chunk_id": str(c.get("id") or ""),
            "content": content_preview,
            "score": round(float(raw_score) * 100, 1) if raw_score <= 1.0 else round(float(raw_score), 1),
        })

    # Yield initial metadata immediately so the UI can populate the Evidence panel right away!
    meta_payload = {
        "sources": sources,
        "context_stats": {
            "retrieved_chunks": len(retrieved_chunks),
            "used_chunks": len(selected_chunks),
            "estimated_context_tokens": context_result["estimated_tokens"],
        },
        "guardrail_status": {
            "passed": True,
            "evidence_confidence": sufficiency_check.confidence_score,
            "citation_valid": True,
        },
    }
    yield f"event: meta\ndata: {json.dumps(meta_payload)}\n\n"

    # STAGE 5: Stream LLM Generation
    streamed_text_parts = []
    for token in stream_rag_answer(query=clean_query, context=context_result["context"], chat_history=chat_history):
        streamed_text_parts.append(token)
        yield f"event: delta\ndata: {json.dumps({'text': token})}\n\n"

    # STAGE 6 & 7: Final citation validation on complete text
    full_text = "".join(streamed_text_parts)
    output_guard = validate_and_sanitize_output(answer=full_text, selected_chunks=selected_chunks)

    done_payload = {
        "citation_validation": {
            "is_valid": output_guard.is_valid,
            "cited_labels": [s["label"] for s in output_guard.cited_sources],
            "invalid_labels": output_guard.invalid_labels,
            "warning": output_guard.warning,
        },
        "sources": output_guard.cited_sources if output_guard.cited_sources else sources,
        "guardrail_status": {
            "passed": True,
            "evidence_confidence": sufficiency_check.confidence_score,
            "citation_valid": output_guard.is_valid,
        },
    }
    yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"

