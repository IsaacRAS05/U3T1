import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Uses the credentials defined in docker-compose.yml
DATABASE_URL = os.getenv("DATABASE_URL", 
                         "postgresql+psycopg://user:password@db:5432/doc_intelligence"
                         )

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()