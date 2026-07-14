"""Outcome detection service.

Preserves the exact original SUCCESS_PATTERNS, FAILED_PATTERNS,
ABANDON_PATTERNS, and detect_outcome logic.
"""

import logging
import re

logger = logging.getLogger(__name__)

# ─── OUTCOME PATTERNS ─────────────────────────────────────────────────────────
# PRESERVED EXACTLY from original code

SUCCESS_PATTERNS = [
    r"\b(confirmed|booked|scheduled|rescheduled|all\s*set|successfully|"
    r"appointment\s*is\s*set|you'?re?\s*set|we'?ll?\s*see\s*you|"
    r"see\s*you\s*(on|at|then)|taken\s*care\s*of|done\s*for\s*you|"
    r"processed|submitted|requested|refill\s*(has\s*been\s*)?sent|"
    r"your\s*appointment\s*has\s*been)\b",
]

FAILED_PATTERNS = [
    r"\b(unable\s*to|can'?t\s*find|not\s*found|no\s*record|no\s*match|"
    r"cannot\s*locate|not\s*in\s*(our\s*)?system|no\s*appointments?\s*available)\b",
]

ABANDON_PATTERNS = [
    r"\b(never\s*mind|forget\s*it|don'?t\s*worry|wrong\s*number|"
    r"call\s*back\s*later|i'?ll?\s*call\s*back)\b",
]

SILENT_FILLERS = re.compile(
    r"^(hello|hi|hey|yes|no|okay|ok|sure|thank\s*you|thanks|"
    r"good\s*day|good\s*morning|good\s*afternoon|uh|um|hmm|"
    r"what|huh|you\s*may\s*be\s*found|i'?m\s*in\s*the\s*room|"
    r"my\s*friend|\.\.\.|)\s*[.!?]*$",
    re.IGNORECASE,
)


class OutcomeDetector:
    """Detects call outcomes from agent and patient conversation.

    Uses the exact original outcome detection patterns and logic.
    """

    @staticmethod
    def is_silent_call(patient_lines: list[str]) -> bool:
        """Check if the call is silent (no meaningful patient input).

        Args:
            patient_lines: List of patient message strings.

        Returns:
            True if the call is silent, False otherwise.
        """
        if not patient_lines:
            return True

        meaningful = [
            line for line in patient_lines if not SILENT_FILLERS.match(line.strip())
        ]
        return len(meaningful) == 0

    @staticmethod
    def get_request_text(patient_lines: list[str]) -> str:
        """Extract the first meaningful patient request.

        Args:
            patient_lines: List of patient message strings.

        Returns:
            First meaningful request text or empty string.
        """
        for line in patient_lines:
            text = line.strip().lower()

            if SILENT_FILLERS.match(text):
                continue
            return text

        return ""

    @staticmethod
    def detect(agent_lines: list[str], patient_lines: list[str]) -> str:
        """Detect call outcome from conversation.

        Args:
            agent_lines: List of agent message strings.
            patient_lines: List of patient message strings.

        Returns:
            Outcome string: "Success", "Failed", or "Call Ended Early".
        """
        agent_text = " ".join(agent_lines).lower()
        patient_text = " ".join(patient_lines).lower()

        for pat in ABANDON_PATTERNS:
            if re.search(pat, patient_text, re.IGNORECASE):
                logger.debug(
                    "Outcome detected: Call Ended Early (abandon pattern)")
                return "Call Ended Early"

        for pat in SUCCESS_PATTERNS:
            if re.search(pat, agent_text, re.IGNORECASE):
                logger.debug("Outcome detected: Success")
                return "Success"

        failed = any(re.search(p, agent_text) for p in FAILED_PATTERNS)
        if failed and len(agent_lines) < 10:
            logger.debug("Outcome detected: Failed")
            return "Failed"

        total_turns = len(patient_lines) + len(agent_lines)
        if total_turns < 6:
            logger.debug("Outcome detected: Call Ended Early (short call)")
            return "Call Ended Early"

        verification_done = re.search(
            r"\b(date\s*of\s*birth|dob|last\s*name|first\s*name)\b", agent_text
        )
        if verification_done and not any(
            re.search(p, agent_text) for p in SUCCESS_PATTERNS
        ):
            logger.debug(
                "Outcome detected: Call Ended Early (verification without success)"
            )
            return "Call Ended Early"

        logger.debug("Outcome detected: Call Ended Early (default)")
        return "Call Ended Early"
