"""Repository for classification results database operations."""

import logging
from typing import Optional, Any

# pyrefly: ignore [missing-import]
from sqlalchemy.dialects.postgresql import insert

# pyrefly: ignore [missing-import]
from sqlalchemy import func

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from models.call_classification import CallClassification

logger = logging.getLogger(__name__)


class ClassificationRepository:
    """Repository for managing classification results.

    Args:
        db: SQLAlchemy database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialize repository with database session.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    def save(
        self,
        source_id: int,
        call_id: Optional[int],
        clinic_name: Optional[str],
        primary_intent: str,
        secondary_intent: Optional[str],
        outcome: str,
        raw_label: str,
        transcript: dict,
        created_at: Optional[Any],
    ) -> CallClassification:
        """Save or update a classification record.

        Uses upsert (ON CONFLICT DO UPDATE) to handle existing records.

        Args:
            source_id: The source transcript ID.
            call_id: The call identifier.
            clinic_name: Detected clinic name.
            primary_intent: Primary detected intent.
            secondary_intent: Secondary detected intent.
            outcome: Detected call outcome.
            raw_label: Raw classification label.
            transcript: Original transcript data.
            created_at: Original transcript creation timestamp.

        Returns:
            The saved CallClassification object.
        """
        stmt = insert(CallClassification).values(
            source_id=source_id,
            call_id=call_id,
            clinic_name=clinic_name,
            primary_intent=primary_intent,
            secondary_intent=secondary_intent,
            outcome=outcome,
            raw_label=raw_label,
            transcript=transcript,
            created_at=created_at,
            classified_at=func.now(),
        )

        stmt = stmt.on_conflict_do_update(
            index_elements=["source_id"],
            set_={
                "call_id": stmt.excluded.call_id,
                "clinic_name": stmt.excluded.clinic_name,
                "primary_intent": stmt.excluded.primary_intent,
                "secondary_intent": stmt.excluded.secondary_intent,
                "outcome": stmt.excluded.outcome,
                "raw_label": stmt.excluded.raw_label,
                "transcript": stmt.excluded.transcript,
                "created_at": stmt.excluded.created_at,
                "classified_at": func.now(),
            },
        )

        self.db.execute(stmt)
        self.db.commit()

        return (
            self.db.query(CallClassification)
            .filter(CallClassification.source_id == source_id)
            .first()
        )

    def save_batch(self, records: list[dict]) -> int:
        """Save multiple classification records in bulk.

        Args:
            records: List of classification record dictionaries.

        Returns:
            Number of records processed.
        """
        if not records:
            return 0

        for record in records:
            stmt = insert(CallClassification).values(**record)
            stmt = stmt.on_conflict_do_update(
                index_elements=["source_id"],
                set_={
                    "call_id": stmt.excluded.call_id,
                    "clinic_name": stmt.excluded.clinic_name,
                    "primary_intent": stmt.excluded.primary_intent,
                    "secondary_intent": stmt.excluded.secondary_intent,
                    "outcome": stmt.excluded.outcome,
                    "raw_label": stmt.excluded.raw_label,
                    "transcript": stmt.excluded.transcript,
                    "created_at": stmt.excluded.created_at,
                    "classified_at": func.now(),
                },
            )
            self.db.execute(stmt)

        self.db.commit()
        return len(records)

    def update(self, classification: CallClassification) -> CallClassification:
        """Update an existing classification record.

        Args:
            classification: The CallClassification object to update.

        Returns:
            The updated CallClassification object.
        """
        classification.classified_at = func.now()
        self.db.commit()
        self.db.refresh(classification)
        return classification

    def exists(self, source_id: int) -> bool:
        """Check if a classification exists for the given source ID.

        Args:
            source_id: The source transcript ID.

        Returns:
            True if classification exists, False otherwise.
        """
        return (
            self.db.query(CallClassification)
            .filter(CallClassification.source_id == source_id)
            .first()
            is not None
        )

    def find_by_source(self, source_id: int) -> Optional[CallClassification]:
        """Find a classification by source ID.

        Args:
            source_id: The source transcript ID.

        Returns:
            CallClassification object if found, None otherwise.
        """
        return (
            self.db.query(CallClassification)
            .filter(CallClassification.source_id == source_id)
            .first()
        )

    def get_all(self) -> list[CallClassification]:
        """Get all classification records.

        Returns:
            List of all CallClassification objects.
        """
        return self.db.query(CallClassification).all()

    def truncate(self) -> None:
        """Truncate the classifications table."""
        self.db.execute("TRUNCATE TABLE public.call_classifications;")
        self.db.commit()
        logger.info("Classification table truncated.")
