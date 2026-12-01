import sys
from pathlib import Path

_backend_root = str(Path(__file__).resolve().parent.parent)
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)

from app.db.database import SessionLocal
from app.embeddings.embedding_pipeline import generate_missing_embeddings

db = SessionLocal()

try:
    stats = generate_missing_embeddings(db)

    print("\nEmbedding generation completed!")
    print(stats)

finally:
    db.close()