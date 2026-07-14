"""SQLAlchemy model for the call_classifications table."""

from datetime import datetime

# pyrefly: ignore [missing-import]
from sqlalchemy import Integer, DateTime, JSON, Text, func

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class CallClassification(Base):
    """Stores classification results for processed transcripts.

    Maps to the public.call_classifications table.
    """

    __tablename__ = "call_classifications"
    __table_args__ = {"schema": "public"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    source_id: Mapped[int] = mapped_column(
        Integer, unique=True, nullable=False, index=True
    )
    call_id: Mapped[int] = mapped_column(Integer, nullable=False)
    clinic_name: Mapped[str | None] = mapped_column(Text, nullable=True, index=True)
    primary_intent: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    secondary_intent: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    raw_label: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcript: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    classified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    def __repr__(self) -> str:
        return (
            f"<CallClassification(source_id={self.source_id}, "
            f"primary_intent={self.primary_intent})>"
        )
