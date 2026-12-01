from app.db.database import SessionLocal
from app.models.document import Document
from app.ingestion.chunking import chunk_github_document
from app.ingestion.persistence import save_document_chunks

db = SessionLocal()

try:
    document = db.query(Document).filter(
        Document.source_type == "github_issue"
    ).first()

    chunks = chunk_github_document(
        content=document.content,
        source_url=document.source_url
    )

    print("Document:", document.title)
    print("Generated chunks:", len(chunks))

    save_document_chunks(
        db=db,
        document=document,
        chunks=chunks
    )

    db.commit()

    print("Chunks persisted successfully")

except Exception:
    db.rollback()
    raise

finally:
    db.close()