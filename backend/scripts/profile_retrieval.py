import sys, os, time
sys.path.insert(0, os.path.abspath("."))

from app.db.database import SessionLocal
from app.retrieval.dense import dense_search
from app.retrieval.keyword import keyword_search
from app.retrieval.reranker import rerank_results
from app.retrieval.hybrid import reciprocal_rank_fusion

db = SessionLocal()
query = "How do I run tests?"

t0 = time.time()
dense_results = dense_search(db=db, query=query, top_k=20, min_similarity=0.30)
t1 = time.time()
print(f"1. Dense search ({len(dense_results)} chunks): {round(t1 - t0, 3)}s")

keyword_results = keyword_search(db=db, query=query, top_k=20)
t2 = time.time()
print(f"2. Keyword search ({len(keyword_results)} chunks): {round(t2 - t1, 3)}s")

results = reciprocal_rank_fusion([dense_results, keyword_results], k=60, top_k=4)
t3 = time.time()
print(f"3. RRF Fusion: {round(t3 - t2, 3)}s")

reranked = rerank_results(query=query, candidates=results, top_k=4)
t4 = time.time()
print(f"4. Cross-encoder Rerank ({len(reranked)} chunks): {round(t4 - t3, 3)}s")

print(f"Total Retrieval Time: {round(t4 - t0, 3)}s")
