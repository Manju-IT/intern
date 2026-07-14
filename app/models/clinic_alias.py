"""SQLAlchemy model for clinic alias mappings."""

# pyrefly: ignore [missing-import]
from sqlalchemy import Integer, String

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base


class ClinicAlias(Base):
    """Maps clinic name aliases to canonical names.

    Provides database-backed clinic name normalization if needed.
    """

    __tablename__ = "clinic_aliases"
    __table_args__ = {"schema": "public"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    alias: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    canonical_name: Mapped[str] = mapped_column(String(500), nullable=False)

    def __repr__(self) -> str:
        return f"<ClinicAlias(alias={self.alias}, canonical={self.canonical_name})>"
