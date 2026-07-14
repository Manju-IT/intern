"""Repository for call transcript database operations."""

import logging
from typing import Optional

# pyrefly: ignore [missing-import]
from sqlalchemy import text

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from models.call_transcript import CallTranscript

logger = logging.getLogger(__name__)


class TranscriptRepository:
    """Repository for managing call transcript records.

    Args:
        db: SQLAlchemy database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialize repository with database session.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    def get_by_id(self, source_id: int) -> Optional[CallTranscript]:
        """Fetch a transcript by its ID.

        Args:
            source_id: The transcript's primary key.

        Returns:
            CallTranscript object if found, None otherwise.
        """
        return (
            self.db.query(CallTranscript).filter(CallTranscript.id == source_id).first()
        )

    def get_all(self, limit: Optional[int] = None) -> list[CallTranscript]:
        """Fetch all transcripts.

        Args:
            limit: Optional maximum number of records to return.

        Returns:
            List of CallTranscript objects.
        """
        query = self.db.query(CallTranscript)
        if limit:
            query = query.limit(limit)
        return query.all()

    def get_unclassified(self, batch_size: int = 500) -> list[CallTranscript]:
        """Fetch transcripts that haven't been classified yet.

        Args:
            batch_size: Maximum number of records to return.

        Returns:
            List of unclassified CallTranscript objects.
        """
        return (
            self.db.query(CallTranscript)
            .filter(
                ~CallTranscript.id.in_(
                    text("SELECT source_id FROM public.call_classifications")
                )
            )
            .limit(batch_size)
            .all()
        )

    def get_all_batched(self, batch_size: int = 500):
        """Generator that yields batches of transcripts.

        Args:
            batch_size: Number of records per batch.

        Yields:
            List of CallTranscript objects for each batch.
        """
        offset = 0
        while True:
            batch = (
                self.db.query(CallTranscript)
                .order_by(CallTranscript.id)
                .offset(offset)
                .limit(batch_size)
                .all()
            )
            if not batch:
                break
            yield batch
            offset += batch_size

    def count(self) -> int:
        """Get total count of transcripts.

        Returns:
            Total number of transcript records.
        """
        return self.db.query(CallTranscript).count()
