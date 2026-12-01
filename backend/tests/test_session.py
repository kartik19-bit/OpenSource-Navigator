from sqlalchemy import text
from app.db.database import SessionLocal

db = SessionLocal()

try:
    result = db.execute(text("SELECT current_database()"))
    print("Connected database:", result.scalar())

finally:
    db.close()