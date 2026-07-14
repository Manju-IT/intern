"""SQLAlchemy model for intent detection patterns."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base


class IntentPattern(Base):
    """Stores regex patterns for intent detection.

    Provides database-backed intent pattern management if needed.
    """

    __tablename__ = "intent_patterns"
    __table_args__ = {"schema": "public"}

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True)
    intent_name: Mapped[str] = mapped_column(
        String(200), nullable=False, index=True)
    pattern: Mapped[str] = mapped_column(String(1000), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    def __repr__(self) -> str:
        return (
            f"<IntentPattern(intent={self.intent_name}, priority={self.priority})>"
        )
