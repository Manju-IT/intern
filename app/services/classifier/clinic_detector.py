"""
Clinic name detection service.
Preserves the exact original clinic name extraction logic.
"""

import logging
from typing import Optional
from utils.regex_utils import normalize_clinic_name, extract_clinic_name

logger = logging.getLogger(__name__)


class ClinicDetector:
    """
    Detects clinic names from agent conversation lines.

    Uses the original normalize_clinic_name and extract_clinic_name
    functions from clinic_name_utils.py without modification.

    """

    @staticmethod
    def normalize(raw: str) -> str:
        """Normalize a raw clinic name string.

        Args:
            raw: Raw text from agent message.

        Returns:
            Normalized clinic name or "Unknown Clinic".
        """
        return normalize_clinic_name(raw)

    @staticmethod
    def extract(agent_lines: list[str]) -> Optional[str]:
        """Extract clinic name from agent lines.

        Args:
            agent_lines: List of agent message strings.

        Returns:
            Extracted clinic name or None.
        """
        logger.debug(
            "Extracting clinic name from %d agent lines", len(agent_lines or [])
        )
        result = extract_clinic_name(agent_lines)
        logger.info("Detected clinic: %s", result)
        return result
