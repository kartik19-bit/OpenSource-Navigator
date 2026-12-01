import sys
from pathlib import Path

# Ensure backend root is in sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import asyncio
import csv
import inspect
import json
import re

from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.embeddings import embedding_factory
from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
)

from app.core.config import settings
from app.db.database import SessionLocal
from app.rag.pipeline import answer_question

EVAL_DIR = BACKEND_DIR / "data" / "evaluation"
QUERIES_FILE = EVAL_DIR / "retrieval" / "queries.json"
REFERENCES_FILE = EVAL_DIR / "generation" / "reference_answers.json"
OUTPUT_FILE = EVAL_DIR / "generation" / "ragas_results.csv"

EVALUATOR_MODEL = "gpt-4o-mini"


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_references():
    data = load_json(REFERENCES_FILE)

    if isinstance(data, list):
        return {
            item["query_id"]: (
                item.get("reference_answer_draft")
                or item.get("reference_answer")
                or ""
            )
            for item in data
        }

    return {
        key: (
            value.get("reference_answer_draft")
            or value.get("reference_answer")
            or value.get("reference")
            or ""
        )
        for key, value in data.items()
    }


def extract_contexts(result):
    """
    Extracts the individual text passages from the pipeline's formatted context string.
    Each chunk was formatted as:
    [Source X]
    Title: ...
    URL: ...
    Content:
    ...
    """
    raw_context = result.get("context", "")
    if not raw_context:
        return []

    # Split by source boundary: "[Source "
    parts = re.split(r"\[Source \d+\]", raw_context)
    contexts = [p.strip() for p in parts if p.strip()]
    return contexts if contexts else [raw_context]


async def main():
    queries = load_json(QUERIES_FILE)
    references = load_references()

    if isinstance(queries, dict):
        queries = [
            {"query_id": qid, **value}
            for qid, value in queries.items()
        ]

    # Initialize OpenAI client and Ragas wrappers
    client = AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY
    )

    llm = llm_factory(
        EVALUATOR_MODEL,
        client=client,
    )

    embeddings = embedding_factory(
        provider="openai",
        model="text-embedding-3-small",
        client=client,
    )

    # Instantiate the 4 core Ragas metrics
    metrics = {
        "faithfulness": Faithfulness(llm=llm),
        "answer_relevancy": AnswerRelevancy(
            llm=llm,
            embeddings=embeddings,
        ),
        "context_precision": ContextPrecision(llm=llm),
        "context_recall": ContextRecall(llm=llm),
    }

    db = SessionLocal()
    results = []

    print("=" * 70)
    print("STARTING RAGAS LLM-AS-A-JUDGE EVALUATION")
    print(f"Evaluator Model: {EVALUATOR_MODEL}")
    print(f"Total Reference Queries Available: {len(references)}")
    print("=" * 70)

    try:
        # Evaluate up to 10 queries by default to balance thoroughness and OpenAI API credits
        eval_limit = 10
        processed_count = 0

        for index, item in enumerate(queries, start=1):
            if processed_count >= eval_limit:
                break

            qid = str(item.get("query_id", item.get("id")))
            query = item["query"]
            reference = references.get(qid)

            if not reference:
                continue

            processed_count += 1
            print(f"\n[{processed_count}/{eval_limit}] Evaluating {qid}: {query[:60]}...")

            try:
                # 1. Run live RAG pipeline
                rag_result = answer_question(db, query)
                answer = rag_result["answer"]
                contexts = extract_contexts(rag_result)

                if not contexts:
                    print(f"  [Warning] Skipping {qid}: no retrieved contexts found.")
                    continue

                # 2. Build the standard Ragas evaluation sample contract
                sample = {
                    "user_input": query,
                    "response": answer,
                    "retrieved_contexts": contexts,
                    "reference": reference,
                }

                row = {
                    "query_id": qid,
                    "question": query,
                }

                # 3. Score across all metrics concurrently for optimal speed
                async def evaluate_single_metric(name, metric):
                    try:
                        sig = inspect.signature(metric.ascore)
                        kwargs = {k: v for k, v in sample.items() if k in sig.parameters}
                        score = await metric.ascore(**kwargs)
                        val = round(float(score.value), 4)
                        print(f"  --> {name:<18}: {val:.4f}")
                        return name, val
                    except Exception as exc:
                        print(f"  --> {name:<18}: [FAILED - {exc}]")
                        return name, None

                scored_pairs = await asyncio.gather(
                    *(evaluate_single_metric(name, metric) for name, metric in metrics.items())
                )
                for name, val in scored_pairs:
                    row[name] = val

                results.append(row)

            except Exception as exc:
                print(f"Query {qid} pipeline execution failed: {exc}")

    finally:
        db.close()
        await client.close()

    if not results:
        print("\nNo evaluation results generated.")
        return

    # Write per-query scores to CSV
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "query_id",
        "question",
        "faithfulness",
        "answer_relevancy",
        "context_precision",
        "context_recall",
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    # Print summary averages
    print("\n" + "=" * 70)
    print("RAGAS AGGREGATE BENCHMARK SCORES")
    print("=" * 70)

    for metric in metrics:
        values = [
            row[metric]
            for row in results
            if row.get(metric) is not None
        ]
        average = sum(values) / len(values) if values else 0.0
        print(f"{metric:<20}: {average:.4f}")

    print(f"\nDetailed per-query results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    asyncio.run(main())
