"""Clinic name normalization and extraction utilities.

Preserved exactly from the original clinic_name_utils.py implementation.
"""

import html
import re

# ─────────────────────────────────────────────────────────────────────────────
# CANONICAL CLINIC NAME MAP
# ─────────────────────────────────────────────────────────────────────────────

_CLINIC_MAP = {
    # Alpha
    "alpha": "Alpha OBGYN",
    "alpha obgyn": "Alpha OBGYN",
    "alpha obgyn clinic": "Alpha OBGYN",
    # Lenox (includes typo "linox")
    "lenox": "Lenox Medical",
    "lenox medical": "Lenox Medical",
    "lenox medical clinic": "Lenox Medical",
    "linox medical": "Lenox Medical",
    # Swift Care Health
    "swift care": "Swift Care Health",
    "swift care health": "Swift Care Health",
    "swift care health clinic": "Swift Care Health",
    # SwiftCare Medical (separate)
    "swiftcare medical": "SwiftCare Medical",
    # EzMedTech
    "ezmedtech": "EzMedTech",
    "ezmedtech clinic": "EzMedTech",
    "easy med tech": "EzMedTech",
    "easy med tech clinic": "EzMedTech",
    # Windermere
    "windermere medical": "Windermere Medical Group",
    "windermere medical group": "Windermere Medical Group",
    # Greenfield Dental
    "greenfield dental": "Greenfield Dental",
    "from greenfield dental": "Greenfield Dental",
    # Greenfield Medical (separate)
    "greenfield medical": "Greenfield Medical",
    "greenfield medical center": "Greenfield Medical",
    # Aspire
    "aspire medical group": "Aspire Medical Group",
    "aspire medical group clinic": "Aspire Medical Group",
    # Wecare
    "we care health & wellness": "WE CARE HEALTH & WELLNESS",
    "we care health and wellness": "WE CARE HEALTH & WELLNESS",
}


def _canonicalize(name: str) -> str:
    """
    Map a clinic name to its canonical form.

    Args:
        name: Raw clinic name string.

    Returns:
        Canonical clinic name if found, otherwise the original name.
    """
    key = name.lower().strip()

    if key in _CLINIC_MAP:
        return _CLINIC_MAP[key]

    # partial aliases
    for alias, canonical in _CLINIC_MAP.items():
        if alias in key:
            return canonical

    return name


# ─────────────────────────────────────────────────────────────────────────────
# PRE-CLEAN  – strip leading greeting noise before pattern matching
# ─────────────────────────────────────────────────────────────────────────────
_PRE_CLEAN_RE = re.compile(
    r"^(?:"
    r"(?:hello|hi|hey|good\s+(?:morning|afternoon|evening))[!,.\s]*"
    r"|there[!,.\s]+"
    r")+",
    re.IGNORECASE,
)

# ─────────────────────────────────────────────────────────────────────────────
# EXTRACTION PATTERNS  (specific → general)
# ─────────────────────────────────────────────────────────────────────────────

_PATTERNS = [
    # "Thank you for calling Greenfield Dental …"
    re.compile(
        r"thank\s+you\s+for\s+calling[^\w]*(?P<clinic>[A-Z][^,.;]+)",
        re.IGNORECASE,
    ),
    # "Welcome to Swift Care Health …"
    re.compile(
        r"welcome\s+to\s+(?P<clinic>[A-Z][^,.;]+)",
        re.IGNORECASE,
    ),
    # "I am Olivia from Martha's Dispensary …"
    # "Olivia calling from Greenfield Dental …"
    re.compile(
        r"(?:i\s+am|i'm)\s+\w+(?:\s+\w+)?\s+from\s+(?P<clinic>[A-Z][^,.;]+)",
        re.IGNORECASE,
    ),
    re.compile(
        r"\w+\s+calling\s+from\s+(?P<clinic>[A-Z][^,.;]+)",
        re.IGNORECASE,
    ),
    # "calling from XYZ"
    re.compile(
        r"calling\s+from\s+(?P<clinic>[A-Z][^,.;]+)",
        re.IGNORECASE,
    ),
]

# ─────────────────────────────────────────────────────────────────────────────
# STOP WORDS  – truncate capture at these words
# ─────────────────────────────────────────────────────────────────────────────
_STOP_RE = re.compile(
    # catches both "... If this" and "MedicalIf"
    r"(?i)(?:\s*\bif\b|\bIf(?=[A-Z])).*$"
    r"|\s*\b(?:otherwise|how|what|please|"
    r"this\s+(?:call|is)|about|regarding|today|"
    r"thank(?:s)?|may\s+i|can\s+i|could\s+i"
    r")\b.*$",
    re.DOTALL,
)

# Strip trailing legal/generic suffixes
_TAIL_RE = re.compile(
    r"\s*\b(?:pllc|llc|inc|ltd|clinic|center|group|medical\s+center)\b\s*$",
    re.IGNORECASE,
)

# Reject obvious non-clinic captures
_GARBAGE_RE = re.compile(
    r"^(?:[^a-z]*$|(?:thank|may\s+i|there|from)\b|.{0,2}$)",
    re.IGNORECASE,
)

_VALID_RE = re.compile(r"[a-z]{2,}", re.IGNORECASE)


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def _clean(text: str) -> str:
    """Clean HTML entities and normalize whitespace.

    Args:
        text: Raw input text.

    Returns:
        Cleaned text string.
    """
    text = html.unescape(str(text)).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip(" ,;:-.")
    return text


def _trim_clinic(raw: str) -> str:
    """Remove stop words and suffixes from extracted clinic name.

    Args:
        raw: Raw extracted clinic name.

    Returns:
        Trimmed clinic name string.
    """
    raw = _STOP_RE.sub("", raw)
    raw = _TAIL_RE.sub("", raw)
    return raw.strip(" ,;:-.")


# Fix 2: reject bare ambiguous single-word clinic fragments
_AMBIGUOUS = {"test"}


def _is_valid(name: str) -> bool:
    """Check if extracted clinic name is valid.

    Args:
        name: Extracted clinic name string.

    Returns:
        True if the name appears valid, False otherwise.
    """
    if not name or len(name) < 3:
        return False
    if _GARBAGE_RE.match(name):
        return False
    if not _VALID_RE.search(name):
        return False
    # Reject known ambiguous single fragments
    if name.lower().strip() in _AMBIGUOUS:
        return False
    return True


# ─────────────────────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────────────────────


def normalize_clinic_name(raw: str) -> str:
    """Normalize a raw clinic name string from an agent greeting.

    Args:
        raw: Raw text from agent's first message.

    Returns:
        Normalized clinic name or "Unknown Clinic" if not recognized.
    """
    if not raw or str(raw).strip().upper() in ("NULL", "NONE", ""):
        return "Unknown Clinic"

    text = _clean(raw)
    text = _PRE_CLEAN_RE.sub("", text).strip(" ,;:-.")

    for pat in _PATTERNS:
        m = pat.search(text)
        if m:
            clinic = _trim_clinic(m.group("clinic"))
            clinic = _canonicalize(clinic)
            if _is_valid(clinic):
                return clinic

    return "Unknown Clinic"


def extract_clinic_name(agent_lines: list[str]) -> str | None:
    """Extract clinic name from the first few agent messages.

    Args:
        agent_lines: List of agent message strings.

    Returns:
        Clinic name string or None if not found.
    """

    for line in (agent_lines or [])[:5]:
        result = normalize_clinic_name(line)
        if result != "Unknown Clinic":
            return result
    return None
