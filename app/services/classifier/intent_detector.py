"""Intent detection service.

Preserves the exact original INTENT_PATTERNS and match_intents logic.
"""

import json
import logging
import os
import re
import urllib.request
import urllib.error

logger = logging.getLogger(__name__)

# ─── INTENT PATTERNS ──────────────────────────────────────────────────────────
# PRESERVED EXACTLY from original code

INTENT_PATTERNS = {
    "Emergency Request": [
        r"\bemergency\b",
        r"\burgent\b",
        r"\b911\b",
        r"\bnine[\s\-]*one[\s\-]*one\b",
        r"\bchest pain\b",
        r"\bsevere pain\b",
        r"\bextreme pain\b",
        r"\bcan't breathe\b",
        r"\bcannot breathe\b",
        r"\bdifficulty breathing\b",
        r"\bshortness of breath\b",
        r"\bunconscious\b",
        r"\bfainted\b",
        r"\bpassed out\b",
        r"\bbleeding\b",
        r"\bsevere bleeding\b",
        r"\ballergic reaction\b",
        r"\bsevere swelling\b",
        r"\bbit by\b",
        r"\bstung by\b",
        r"\bneed help immediately\b",
        r"\blife threatening\b",
        r"\bcritical\b",
        r"\bright now\b",
    ],
    "Cancel Appointment": [
        r"\bcancel\b",
        r"\bcancel appointment\b",
        r"\bcancel my appointment\b",
        r"\bcancel appointments\b",
        r"\bcancel all\b",
        r"\bcancel all those\b",
        r"\bremove appointment\b",
        r"\bdelete appointment\b",
        r"\bdon't need appointment\b",
        r"\bno longer need appointment\b",
        r"\bnot coming\b",
        r"\bwon't be coming\b",
        r"\btake me off\b",
    ],
    "Reschedule Appointment": [
        r"\breschedule\b",
        r"\bre[- ]schedule\b",
        r"\bmove appointment\b",
        r"\bmove my appointment\b",
        r"\bchange appointment date\b",
        r"\bchange appointment time\b",
        r"\banother day\b",
        r"\banother time\b",
        r"\bcan't make it\b",
        r"\bcannot make it\b",
        r"\bwon't make it\b",
        r"\bscheduling conflict\b",
        r"\bdifferent date\b",
        r"\bdifferent time\b",
    ],
    "Modify Appointment": [
        r"\bchange provider\b",
        r"\bswitch provider\b",
        r"\bchange doctor\b",
        r"\bswitch doctor\b",
        r"\bchange location\b",
        r"\bswitch location\b",
        r"\bchange appointment type\b",
        r"\bvideo visit\b",
        r"\bvirtual visit\b",
        r"\btelehealth\b",
        r"\btelevisit\b",
        r"\bupdate insurance\b",
        r"\bchange insurance\b",
    ],
    "Schedule Appointment": [
        r"\bschedule\b",
        r"\bschedule appointment\b",
        r"\bschedule an appointment\b",
        r"\bbook appointment\b",
        r"\bmake appointment\b",
        r"\bnew appointment\b",
        r"\bneed appointment\b",
        r"\bwant appointment\b",
        r"\bsee doctor\b",
        r"\bsee provider\b",
        r"\bcome in\b",
        r"\bearliest available\b",
        r"\bavailability\b",
        r"\bopenings\b",
        r"\bavailable\b",
        r"\bnext week\b",
        r"\btomorrow\b",
    ],
    "Appointment Confirmation/Inquiry": [
        r"\bupcoming appointments\b",
        r"\bupcoming appointment\b",
        r"\bcheck appointment\b",
        r"\bconfirm appointment\b",
        r"\bappointment details\b",
        r"\bappointment information\b",
        r"\bwhat appointments do i have\b",
        r"\bdo i have appointment\b",
        r"\bshow appointments\b",
        r"\blist appointments\b",
        r"\bcheck my appointments\b",
        r"\bwhat are my appointments\b",
        r"\bdo i have any appointments\b",
        r"\bupcoming visits\b",
        r"\bwhat upcoming appointments\b",
        r"\bappointment status\b",
        r"\bwhat is my appointment\b",
        r"\bwhen is my appointment\b",
    ],
    "Medication Refill Request": [
        r"\brefill\b",
        r"\brefills\b",
        r"\bprescription\b",
        r"\bprescriptions\b",
        r"\bmedication refill\b",
        r"\brenew medication\b",
        r"\brenew prescription\b",
        r"\bneed medication\b",
        r"\bneed medicine\b",
        r"\brx refill\b",
        r"\brunning out\b",
        r"\bout of medication\b",
        r"\bout of medicine\b",
        r"\bneed refill\b",
        r"\brefill request\b",
    ],
    "Billing/Insurance Question": [
        r"\binsurance\b",
        r"\bcoverage\b",
        r"\bcovered\b",
        r"\bbenefits\b",
        r"\bcopay\b",
        r"\bdeductible\b",
        r"\bbilling\b",
        r"\bbill\b",
        r"\bpayment\b",
        r"\bprice\b",
        r"\bcost\b",
        r"\bpricing\b",
        r"\bfee\b",
        r"\bfees\b",
        r"\bcharges\b",
        r"\bconsultation fee\b",
        r"\bhow much\b",
        r"\bself pay\b",
        r"\bcash pay\b",
        r"\baccept insurance\b",
        r"\btake insurance\b",
    ],
    "Front Desk Request": [
        r"\btalk to agent\b",
        r"\btalk to representative\b",
        r"\bspeak to\b",
        r"\boperator\b",
        r"\brepresentative\b",
        r"\bagent\b",
        r"\bhuman\b",
        r"\breal person\b",
        r"\bfront desk\b",
        r"\breceptionist\b",
        r"\btransfer\b",
        r"\bleave message\b",
        r"\bcall back\b",
        r"\bnurse\b",
        r"\btest results\b",
        r"\blab results\b",
        r"\breferral\b",
    ],
    "General Inquiry": [
        r"\baddress\b",
        r"\blocation\b",
        r"\boffice location\b",
        r"\bdirections\b",
        r"\bfax\b",
        r"\bphone number\b",
        r"\bhours\b",
        r"\boffice hours\b",
        r"\bwebsite\b",
        r"\bemail\b",
        r"\bparking\b",
        r"\brepeat\b",
        r"\bwhere are you located\b",
    ],
}


class IntentDetector:
    """Detects intents from patient conversation text.

    Uses the exact original INTENT_PATTERNS and priority ordering.
    """

    # Priority order preserved exactly from original
    INTENT_PRIORITY = [
        "Emergency Request",
        "Medication Refill Request",
        "Cancel Appointment",
        "Reschedule Appointment",
        "Modify Appointment",
        "Schedule Appointment",
        "Appointment Confirmation/Inquiry",
        "Billing/Insurance Question",
        "Front Desk Request",
        "General Inquiry",
    ]

    @staticmethod
    def detect(patient_lines: list[str]) -> list[str]:
        """Match intents from patient text using Ollama local LLM (qwen:7b),
        with a robust fallback to regex patterns.

        Args:
            patient_lines: List of patient conversation message strings.

        Returns:
            List of matched intent names in priority order.
        """
        if not patient_lines:
            return []

        # Try Ollama classification first
        try:
            ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
            ollama_model = os.getenv("OLLAMA_MODEL", "qwen:7b")

            url = f"{ollama_host.rstrip('/')}/api/generate"
            patient_text = "\n".join(patient_lines)

            # Build a clear, concise prompt for qwen:7b
            prompt = (
                "Classify the patient's conversation into up to 2 intents from the list below, ordered by priority/relevance.\n\n"
                "Allowed intents:\n"
                "- Emergency Request\n"
                "- Medication Refill Request\n"
                "- Cancel Appointment\n"
                "- Reschedule Appointment\n"
                "- Modify Appointment\n"
                "- Schedule Appointment\n"
                "- Appointment Confirmation/Inquiry\n"
                "- Billing/Insurance Question\n"
                "- Front Desk Request\n"
                "- General Inquiry\n\n"
                "Return a JSON array of strings containing the matched intents.\n"
                'Example output format: ["Schedule Appointment", "Billing/Insurance Question"]\n\n'
                f"Patient conversation:\n{patient_text}"
            )

            payload = {
                "model": ollama_model,
                "prompt": prompt,
                "format": "json",
                "stream": False,
                "options": {"temperature": 0.0, "num_predict": 50},
            }

            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url, data=data, headers={"Content-Type": "application/json"}
            )

            # Set a 3.0 second timeout for quick response
            with urllib.request.urlopen(req, timeout=100.0) as response:
                res = json.loads(response.read().decode("utf-8"))
                output_text = res.get("response", "").strip()
                logger.info("Ollama intent detection output: %s", output_text)

                # Parse the response as a list
                detected = json.loads(output_text)
                if isinstance(detected, list):
                    # Filter and validate against known INTENT_PRIORITY to keep it safe
                    valid_detected = [
                        intent
                        for intent in detected
                        if intent in IntentDetector.INTENT_PRIORITY
                    ]
                    if valid_detected:
                        return valid_detected

        except Exception as e:
            logger.warning(
                "Ollama classification failed or timed out: %s. Falling back to regex.",
                e,
            )

        # Fallback to Regex patterns
        from services.classifier.outcome_detector import OutcomeDetector

        request_text = OutcomeDetector.get_request_text(patient_lines)
        text_lower = request_text.lower()

        matched = []
        for intent in IntentDetector.INTENT_PRIORITY:
            for pat in INTENT_PATTERNS[intent]:
                if re.search(pat, text_lower, re.IGNORECASE):
                    if intent not in matched:
                        matched.append(intent)
                    break

        logger.debug("Detected intents (Regex Fallback): %s", matched)
        return matched
