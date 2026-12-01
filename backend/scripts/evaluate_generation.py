import sys
from pathlib import Path

_backend_root = str(Path(__file__).resolve().parent.parent)
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)

import json
import csv
from pathlib import Path
from collections import defaultdict
import math

from app.db.database import SessionLocal
from app.rag.pipeline import answer_question
from app.rag.citation_validator import validate_citations


BASE_DIR = Path(__file__).resolve().parent
EVAL_DIR = BASE_DIR / "data" / "evaluation"
QUERIES_FILE = EVAL_DIR / "retrieval" / "queries.json"
QRELS_FILE = EVAL_DIR / "retrieval" / "qrels.json"
REFERENCE_ANSWERS_FILE = EVAL_DIR / "generation" / "reference_answers.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_qrels(raw):
    result = defaultdict(dict)
    for item in raw:
        qid = item.get("query_id", item.get("qid"))
        if qid is None:
            continue
        if "relevant_documents" in item and isinstance(item["relevant_documents"], list):
            for rel_doc in item["relevant_documents"]:
                doc_id = rel_doc.get("document_id", rel_doc.get("doc_id"))
                relevance = rel_doc.get("relevance", 1)
                if doc_id:
                    result[str(qid)][str(doc_id)] = int(relevance)
        else:
            doc_id = item.get("document_id", item.get("doc_id"))
            relevance = item.get("relevance", 1)
            if doc_id:
                result[str(qid)][str(doc_id)] = int(relevance)
    return dict(result)


def normalize_reference_answers(raw):
    lookup = {}
    for item in raw:
        qid = str(item.get("query_id", ""))
        if qid:
            lookup[qid] = item
    return lookup


def evaluate_end_to_end(limit: int = 20):
    """
    RAG Generation Benchmark:
    Evaluates grounding, citation validity, key point coverage, and token usage.
    """
    queries = load_json(QUERIES_FILE)
    qrels = normalize_qrels(load_json(QRELS_FILE))
    references = normalize_reference_answers(load_json(REFERENCE_ANSWERS_FILE))

    if isinstance(queries, dict):
        queries = [{"query_id": qid, **val} for qid, val in queries.items()]

    db = SessionLocal()
    results = []

    print("=" * 70)
    print("STARTING END-TO-END RAG GENERATION EVALUATION")
    print("=" * 70)

    try:
        evaluated_count = 0
        for item in queries:
            if evaluated_count >= limit:
                break

            qid = str(item.get("query_id", ""))
            query = item["query"]

            if qid not in references:
                continue

            evaluated_count += 1
            print(f"\n[{evaluated_count}/{limit}] QID {qid}: {query[:75]}...")

            # Run full RAG pipeline
            rag_output = answer_question(
                db=db,
                query=query,
                retrieval_k=20,
                final_k=5,
                context_budget=4000,
            )

            answer = rag_output.get("answer", "")
            sources = rag_output.get("sources", [])

            # 1. Citation Validation
            citation_report = rag_output.get("citation_validation")
            if not citation_report:
                citation_report = validate_citations(answer, sources)
            is_citation_valid = citation_report["is_valid"]
            num_cited = len(citation_report["cited_labels"])
            num_invalid = len(citation_report["invalid_labels"])

            # 2. Key Points Coverage
            ref = references[qid]
            key_points = ref.get("expected_key_points_draft", [])
            key_points_hit = 0
            if key_points:
                for kp in key_points:
                    if kp.lower() in answer.lower():
                        key_points_hit += 1
                key_point_coverage = key_points_hit / len(key_points)
            else:
                key_point_coverage = 1.0

            results.append({
                "query_id": qid,
                "technology": item.get("technology", "unknown"),
                "category": item.get("category", "unknown"),
                "retrieved_chunks": rag_output.get("retrieved_chunks", 0),
                "used_chunks": rag_output.get("used_chunks", 0),
                "citation_valid": 1 if is_citation_valid else 0,
                "num_cited": num_cited,
                "num_hallucinated_citations": num_invalid,
                "key_point_coverage": round(key_point_coverage, 3),
                "estimated_tokens": rag_output.get("estimated_context_tokens", 0),
            })

        # Summary Aggregates
        print("\n" + "=" * 70)
        print("AGGREGATE GENERATION BENCHMARK RESULTS")
        print("=" * 70)

        total = len(results)
        if total > 0:
            avg_citation_validity = sum(r["citation_valid"] for r in results) / total
            avg_coverage = sum(r["key_point_coverage"] for r in results) / total
            avg_used_chunks = sum(r["used_chunks"] for r in results) / total
            avg_tokens = sum(r["estimated_tokens"] for r in results) / total

            print(f"Evaluated Queries            : {total}")
            print(f"Citation Validity Rate       : {avg_citation_validity * 100:.1f}%")
            print(f"Key Point Fact Coverage      : {avg_coverage * 100:.1f}%")
            print(f"Average Used Chunks/Query    : {avg_used_chunks:.2f}")
            print(f"Average Context Tokens/Query : {avg_tokens:.1f}")

            # Export to CSV
            out_csv = EVAL_DIR / "generation" / "generation_evaluation_results.csv"
            out_csv.parent.mkdir(parents=True, exist_ok=True)
            with open(out_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=results[0].keys())
                writer.writeheader()
                writer.writerows(results)

            print(f"\nDetailed report saved to: {out_csv}")

    finally:
        db.close()


if __name__ == "__main__":
    evaluate_end_to_end(limit=15)

