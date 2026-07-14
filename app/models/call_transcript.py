"""SQLAlchemy model for the call_transcripts table."""

from datetime import datetime

# pyrefly: ignore [missing-import]
from sqlalchemy import Integer, DateTime, JSON

# pyrefly: ignore [missing-import]
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class CallTranscript(Base):
    """Represents a raw call transcript stored in the database.

    Maps to the existing public.call_transcripts table.
    """

    __tablename__ = "call_transcripts"
    __table_args__ = {"schema": "public"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    call_record_id: Mapped[int] = mapped_column(Integer, nullable=False)
    transcript: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    def __repr__(self) -> str:
        return f"<CallTranscript(id={self.id}, call_record_id={self.call_record_id})>"
