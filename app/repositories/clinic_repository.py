"""Repository for clinic alias database operations."""

import logging
from typing import Optional

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Session

from models.clinic_alias import ClinicAlias

logger = logging.getLogger(__name__)


class ClinicRepository:
    """Repository for managing clinic alias records.

    Args:
        db: SQLAlchemy database session.
    """

    def __init__(self, db: Session) -> None:
        """Initialize repository with database session.

        Args:
            db: SQLAlchemy database session.
        """
        self.db = db

    def find_canonical(self, alias: str) -> Optional[str]:
        """Find the canonical name for a clinic alias.

        Args:
            alias: The clinic name alias to look up.

        Returns:
            Canonical clinic name if found, None otherwise.
        """
        result = (
            self.db.query(ClinicAlias)
            .filter(ClinicAlias.alias == alias.lower().strip())
            .first()
        )
        return result.canonical_name if result else None

    def get_all_aliases(self) -> list[ClinicAlias]:
        """Get all clinic alias mappings.

        Returns:
            List of all ClinicAlias objects.
        """
        return self.db.query(ClinicAlias).all()
