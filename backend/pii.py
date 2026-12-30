"""PII masking utilities for logs, audit trails, and case files."""

import re

# Matches 12-digit Aadhaar numbers (with optional spaces or hyphens)
_AADHAAR_RE = re.compile(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b")
# Matches 10-digit Indian mobile numbers (with optional +91 / 0 prefix)
_PHONE_RE = re.compile(r"(?:\+91[\s-]?|0)?\b([6-9]\d{9})\b")


def mask_pii(text: str) -> str:
    """Mask Aadhaar numbers and Indian phone numbers in free text."""
    if not text:
        return text
    masked = _AADHAAR_RE.sub(r"XXXX-XXXX-\3", text)
    masked = _PHONE_RE.sub(lambda m: f"XXXXXX{m.group(1)[-4:]}", masked)
    return masked
