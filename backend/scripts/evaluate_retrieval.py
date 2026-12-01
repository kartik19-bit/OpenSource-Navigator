import sys
from pathlib import Path

_backend_root = str(Path(__file__).resolve().parent.parent)
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)


import json
import csv
from pathlib import Path
from collections import defaultdict

from app.db.database import SessionLocal
from app.retrieval.dense import dense_search
from app.retrieval.keyword import keyword_search
from app.retrieval.hybrid import reciprocal_rank_fusion, hybrid_search


BASE_DIR = Path(__file__).resolve().parent
EVAL_DIR = BASE_DIR / "data" / "evaluation" / "retrieval"

QUERIES_FILE = EVAL_DIR / "queries.json"
QRELS_FILE = EVAL_DIR / "qrels.json"

TOP_K = 5
RETRIEVAL_K = 20


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_qrels(raw):
    """
    Expected format:
    {
        "q001": {
            "document-uuid-1": 3,
            "document-uuid-2": 2
        }
    }
    """
    if isinstance(raw, dict):
        return raw

    # Also support list-based qrels.
    result = defaultdict(dict)

    for item in raw:
        qid = item.get("query_id", item.get("qid"))
        if qid is None:
            continue

        # Check for nested 'relevant_documents' list
        if "relevant_documents" in item and isinstance(item["relevant_documents"], list):
            for rel_doc in item["relevant_documents"]:
                doc_id = rel_doc.get("document_id", rel_doc.get("doc_id"))
                relevance = rel_doc.get("relevance", rel_doc.get("relevance_score", 1))
                if doc_id is not None:
                    result[str(qid)][str(doc_id)] = int(relevance)
        else:
            doc_id = item.get("document_id", item.get("doc_id"))
            relevance = item.get("relevance", item.get("relevance_score", 1))
            if doc_id is not None:
                result[str(qid)][str(doc_id)] = int(relevance)

    return dict(result)


def get_document_id(result):
    return str(result.get("document_id") or result.get("doc_id") or "")


def deduplicate_by_document(results):
    """
    Multiple chunks may belong to the same document.
    Keep the highest-ranked occurrence of each document.
    """
    seen = set()
    unique = []

    for result in results:
        doc_id = get_document_id(result)

        if not doc_id or doc_id in seen:
            continue

        seen.add(doc_id)
        unique.append(result)

    return unique


def precision_at_k(results, relevant, k):
    if k == 0:
        return 0.0

    retrieved = [get_document_id(r) for r in results[:k]]
    hits = sum(1 for doc_id in retrieved if doc_id in relevant)

    return hits / k


def recall_at_k(results, relevant, k):
    if not relevant:
        return 0.0

    retrieved = {get_document_id(r) for r in results[:k]}
    return len(retrieved.intersection(relevant)) / len(relevant)


def reciprocal_rank(results, relevant, k):
    for rank, result in enumerate(results[:k], start=1):
        if get_document_id(result) in relevant:
            return 1.0 / rank

    return 0.0


def dcg_at_k(results, relevance, k):
    score = 0.0

    for rank, result in enumerate(results[:k], start=1):
        rel = relevance.get(get_document_id(result), 0)
        score += (2**rel - 1) / __import__("math").log2(rank + 1)

    return score


def ndcg_at_k(results, relevance, k):
    actual_dcg = dcg_at_k(results, relevance, k)

    ideal_relevance = sorted(relevance.values(), reverse=True)[:k]
    ideal_dcg = sum(
        (2**rel - 1) / __import__("math").log2(rank + 1)
        for rank, rel in enumerate(ideal_relevance, start=1)
    )

    return actual_dcg / ideal_dcg if ideal_dcg else 0.0


def calculate_metrics(results, qrels):
    results = deduplicate_by_document(results)
    relevant = set(qrels.keys())

    return {
        "precision@5": precision_at_k(results, relevant, TOP_K),
        "recall@5": recall_at_k(results, relevant, TOP_K),
        "mrr@5": reciprocal_rank(results, relevant, TOP_K),
        "ndcg@5": ndcg_at_k(results, qrels, TOP_K),
    }


def evaluate():
    queries = load_json(QUERIES_FILE)
    qrels = normalize_qrels(load_json(QRELS_FILE))

    # Support either a list of query objects or a dictionary.
    if isinstance(queries, dict):
        queries = [
            {"query_id": qid, **value}
            for qid, value in queries.items()
        ]

    methods = ["dense", "keyword", "hybrid_rrf", "hybrid_reranked"]

    scores = {
        method: defaultdict(list)
        for method in methods
    }

    db = SessionLocal()

    try:
        for index, item in enumerate(queries, start=1):
            qid = str(item.get("query_id", item.get("id", item.get("qid"))))
            query = item["query"]

            if qid not in qrels:
                print(f"Skipping {qid}: no relevance judgments")
                continue

            print(f"[{index}/{len(queries)}] Evaluating {qid}: {query}")

            # Dense and keyword candidate retrieval.
            dense_results = dense_search(
                db, query, top_k=RETRIEVAL_K
            )

            keyword_results = keyword_search(
                db, query, top_k=RETRIEVAL_K
            )

            # Hybrid RRF without reranking.
            hybrid_results = reciprocal_rank_fusion(
                [dense_results, keyword_results],
                k=60,
                top_k=RETRIEVAL_K,
            )

            # Hybrid retrieval with cross-encoder reranking.
            reranked_results = hybrid_search(
                db,
                query,
                retrieval_k=RETRIEVAL_K,
                top_k=TOP_K,
            )

            result_sets = {
                "dense": dense_results,
                "keyword": keyword_results,
                "hybrid_rrf": hybrid_results,
                "hybrid_reranked": reranked_results,
            }

            for method, results in result_sets.items():
                metrics = calculate_metrics(results, qrels[qid])

                for metric, value in metrics.items():
                    scores[method][metric].append(value)

        # Print aggregate results.
        print("\n========== RETRIEVAL EVALUATION ==========\n")

        aggregate = {}

        for method in methods:
            aggregate[method] = {}

            print(f"\n{method.upper()}")

            for metric, values in scores[method].items():
                average = sum(values) / len(values) if values else 0.0
                aggregate[method][metric] = round(average, 4)
                print(f"{metric}: {average:.4f}")

        # Save results.
        output_file = EVAL_DIR / "retrieval_results.csv"

        with open(output_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["method", "metric", "score"])

            for method, metrics in aggregate.items():
                for metric, score in metrics.items():
                    writer.writerow([method, metric, score])

        print(f"\nResults saved to: {output_file}")

    finally:
        db.close()


if __name__ == "__main__":
    evaluate()
