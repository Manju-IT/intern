"""Repository for intent pattern database operations."""

import logging

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from models.intent_pattern import IntentPattern

logger = logging.getLogger(__name__)


class IntentRepository:
    """Repository for managing intent pattern records.

    Args:
        db: SQLAlchemy database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialize repository with database session.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    def get_patterns_by_priority(self) -> list[IntentPattern]:
        """Get all intent patterns ordered by priority.

        Returns:
            List of IntentPattern objects sorted by priority descending.
        """
        return (
            self.db.query(IntentPattern).order_by(IntentPattern.priority.desc()).all()
        )

    def get_patterns_for_intent(self, intent_name: str) -> list[IntentPattern]:
        """Get all patterns for a specific intent.

        Args:
            intent_name: The intent category name.

        Returns:
            List of matching IntentPattern objects.
        """
        return (
            self.db.query(IntentPattern)
            .filter(IntentPattern.intent_name == intent_name)
            .all()
        )
