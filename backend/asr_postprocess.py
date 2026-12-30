"""Domain-adapted post-ASR normalization for citizen service terminology."""

import re
from typing import Dict

# Common ASR phonetic/spelling variants mapped to canonical info-pack terms
_DOMAIN_CORRECTIONS: Dict[str, str] = {
    r"\baadhar\b": "Aadhaar",
    r"\badhar\b": "Aadhaar",
    r"\bform\s*1\s*a\b": "Form 1A",
    r"\bform\s*one\s*a\b": "Form 1A",
    r"\bparivahan\s*seva\b": "Parivahan Sewa",
    r"\bdriving\s*license\b": "Driving Licence",
    r"\bvoter\s*i\.?d\.?\b": "Voter ID",
}


def normalize_asr_transcript(text: str) -> str:
    """Normalize common ASR errors on citizen-service domain terms."""
    if not text:
        return text
    out = text
    for pattern, replacement in _DOMAIN_CORRECTIONS.items():
        out = re.sub(pattern, replacement, out, flags=re.IGNORECASE)
    return out
