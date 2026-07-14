"""Database engine, session management, and table initialization."""

import logging
from typing import Generator

# pyrefly: ignore [missing-import]
from sqlalchemy import create_engine, text

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session, sessionmaker

from core.config import settings
from db.base import Base

logger = logging.getLogger(__name__)

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a database session.

    Yields:
        Session: SQLAlchemy database session.

    Usage:
        @app.get("/items")
        def get_items(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    """Create all tables defined in SQLAlchemy models if they don't exist."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("All tables created successfully.")
    except Exception as e:
        logger.error("Failed to create tables: %s", str(e))
        raise


def create_call_classifications_table() -> None:
    """Create the call_classifications table with proper schema and indexes.

    This function creates the table exactly as in the original prototype,
    matching the existing schema.
    """
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS public.call_classifications (
        id SERIAL PRIMARY KEY,
        source_id INT UNIQUE,
        call_id TEXT,
        clinic_name TEXT,
        primary_intent TEXT NOT NULL,
        secondary_intent TEXT,
        outcome TEXT NOT NULL,
        raw_label TEXT,
        transcript JSON,
        created_at TIMESTAMP,
        classified_at TIMESTAMP DEFAULT NOW()
    );
    """
    create_indexes_sql = """
    CREATE INDEX IF NOT EXISTS idx_cc_source_id 
        ON public.call_classifications(source_id);
    CREATE INDEX IF NOT EXISTS idx_cc_intent 
        ON public.call_classifications(primary_intent);
    CREATE INDEX IF NOT EXISTS idx_cc_outcome 
        ON public.call_classifications(outcome);
    CREATE INDEX IF NOT EXISTS idx_cc_clinic_name 
        ON public.call_classifications(clinic_name);
    """

    try:
        with engine.connect() as conn:
            conn.execute(text(create_table_sql))
            conn.execute(text(create_indexes_sql))
            conn.commit()
            logger.info("call_classifications table verified/created successfully.")
    except Exception as e:
        logger.error("Failed to create call_classifications table: %s", str(e))
        raise


def init_db() -> None:
    """Initialize database tables on application startup."""
    logger.info("Initializing database tables...")
    create_tables()
    create_call_classifications_table()
    logger.info("Database initialization complete.")
