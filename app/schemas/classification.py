"""Pydantic schemas for classification API."""

from datetime import datetime
from typing import Optional, Any

# pyrefly: ignore [missing-import]
from pydantic import BaseModel, Field


class ClassificationRequest(BaseModel):
    """Request schema for classifying a transcript.

    Attributes:
        transcript: List of conversation turns in ElevenLabs format.
    """

    transcript: list[dict[str, Any]] = Field(
        ...,
        description="List of conversation turns with role and message fields.",
        examples=[
            [
                {"role": "agent", "message": "Hello, this is Alpha OBGYN..."},
                {"role": "user", "message": "I need to schedule an appointment."},
            ]
        ],
    )


class ClassificationResponse(BaseModel):
    """Response schema for classification results.

    Attributes:
        clinic_name: Detected clinic name or None.
        primary_intent: Primary detected intent.
        secondary_intent: Secondary detected intent or None.
        outcome: Detected call outcome.
        raw_label: Raw classification label string.
    """

    clinic_name: str | None = Field(None, description="Detected clinic name.")
    primary_intent: str = Field(..., description="Primary detected intent.")
    secondary_intent: str | None = Field(
        None, description="Secondary detected intent."
    )  # ... means required
    outcome: str = Field(..., description="Detected call outcome.")
    raw_label: str = Field(..., description="Raw classification label.")

    model_config = {"from_attributes": True}


class StoredClassificationResponse(ClassificationResponse):
    """Response schema for stored classification results.

    Extends ClassificationResponse with metadata fields.
    """

    id: int = Field(..., description="Classification record ID.")
    source_id: int = Field(..., description="Source transcript ID.")
    call_id: int = Field(None, description="Call identifier.")
    classified_at: Optional[datetime] = Field(
        None, description="Classification timestamp."
    )
