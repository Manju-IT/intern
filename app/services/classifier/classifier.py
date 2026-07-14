"""Main classifier service that orchestrates the classification pipeline.

Preserves the exact original classify() logic and ClassificationResult.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from services.classifier.clinic_detector import ClinicDetector
from services.classifier.intent_detector import IntentDetector
from services.classifier.outcome_detector import OutcomeDetector

logger = logging.getLogger(__name__)


@dataclass
class ClassificationResult:
    """Result of transcript classification.

    Attributes:
        primary_intent: Primary detected intent.
        secondary_intent: Secondary detected intent or None.
        outcome: Detected call outcome.
        raw_label: Raw classification label.
        clinic_name: Detected clinic name or None.
    """

    primary_intent: str
    secondary_intent: str | None
    outcome: str
    raw_label: str
    clinic_name: str | None


class ClassifierService:
    """Orchestrates the full classification pipeline.

    Combines clinic detection, intent detection, and outcome detection
    into a single classification workflow.
    """

    def __init__(
        self,
        clinic_detector: Optional[ClinicDetector] = None,
        intent_detector: Optional[IntentDetector] = None,
        outcome_detector: Optional[OutcomeDetector] = None,
    ) -> None:
        """Initialize classifier service with detectors.

        Args:
            clinic_detector: Clinic name detector instance.
            intent_detector: Intent detector instance.
            outcome_detector: Outcome detector instance.
        """
        self.clinic_detector = clinic_detector or ClinicDetector()
        self.intent_detector = intent_detector or IntentDetector()
        self.outcome_detector = outcome_detector or OutcomeDetector()

    @staticmethod
    def extract_lines(
        transcript_data: list[dict],
    ) -> tuple[list[str], list[str], list[str]]:
        """Extract agent, patient, and ordered lines from transcript.

        Args:
            transcript_data: List of conversation turn dictionaries.

        Returns:
            Tuple of (agent_lines, patient_lines, ordered_lines).
        """
        agent_lines = []
        patient_lines = []
        ordered_lines = []

        for turn in transcript_data:
            role = str(turn.get("role", "")).lower()

            message = turn.get("message")
            if message is None:
                continue
            message = str(message).strip()

            if not message:
                continue
            if role == "agent":
                agent_lines.append(message)
                ordered_lines.append(f"AGENT: {message}")

            elif role == "user":
                patient_lines.append(message)
                ordered_lines.append(f"PATIENT: {message}")

        return (agent_lines, patient_lines, ordered_lines)

    @staticmethod
    def extract_call_id(
        transcript_data: list[dict] | dict, fallback_id: int | None = None
    ) -> Optional[str]:
        """Extract call ID from transcript metadata.

        Args:
            transcript_data: Transcript data or list of turns.
            fallback_id: Fallback identifier if no call ID found.

        Returns:
            Call ID string or None.
        """
        if isinstance(transcript_data, dict):
            for key in (
                "call_id",
                "callId",
                "call_uuid",
                "conversation_id",
                "session_id",
            ):
                if key in transcript_data:
                    return str(transcript_data[key])
        if fallback_id is not None:
            return str(fallback_id)
        return None

    def classify(self, transcript_data: list[dict]) -> ClassificationResult:
        """Classify a transcript into intent, outcome, and clinic.

        Args:
            transcript_data: List of conversation turn dictionaries.

        Returns:
            ClassificationResult with all detected attributes.
        """
        agent_lines, patient_lines, _ = self.extract_lines(transcript_data)

        clinic_name = self.clinic_detector.extract(agent_lines)

        logger.info("FINAL CLINIC DETECTED: %s", clinic_name)

        if self.outcome_detector.is_silent_call(patient_lines):
            return ClassificationResult(
                primary_intent="No User Request",
                secondary_intent=None,
                outcome="Silent Call",
                raw_label="No User Request (Silent Call)",
                clinic_name=clinic_name,
            )

        intents = self.intent_detector.detect(patient_lines)

        if not intents:
            return ClassificationResult(
                primary_intent="No User Request",
                secondary_intent=None,
                outcome="Silent Call",
                raw_label="No User Request (Silent Call)",
                clinic_name=clinic_name,
            )

        primary = intents[0]
        secondary = intents[1] if len(intents) > 1 else None
        outcome = self.outcome_detector.detect(agent_lines, patient_lines)

        if secondary:
            raw_label = f"{primary} / {secondary}"
            if outcome == "Call Ended Early":
                raw_label += " / (Call Ended Early)"
        else:
            raw_label = primary if outcome == "Success" else f"{primary} / ({outcome})"

        return ClassificationResult(
            primary_intent=primary,
            secondary_intent=secondary,
            outcome=outcome,
            raw_label=raw_label,
            clinic_name=clinic_name,
        )
