"""Language understanding: structured intent & fact extraction with Pydantic."""

import json
import re
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from backend.config import settings


class IntentExtraction(BaseModel):
    """Structured NLU output validated by Pydantic."""

    service_need: str = Field(default="unknown", description="Identified citizen service need")
    language_detected: str = Field(default="en", description="en, hi, te, or mixed")
    facts_collected: Dict[str, str] = Field(default_factory=dict)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    requests_official_decision: bool = Field(
        default=False,
        description="True if user asks the assistant to approve/guarantee eligibility",
    )
    is_out_of_scope: bool = Field(
        default=False,
        description="True if request is outside the approved info pack",
    )
    is_ambiguous: bool = Field(
        default=False,
        description="True if eligibility or need is ambiguous and requires clarification",
    )


_DECISION_PATTERNS = re.compile(
    r"\b(approve|guarantee|confirm my eligibility|am i eligible|grant me)\b",
    re.IGNORECASE,
)


def _detect_language(text: str) -> str:
    has_devanagari = bool(re.search(r"[\u0900-\u097F]", text))
    has_telugu = bool(re.search(r"[\u0C00-\u0C7F]", text))
    has_latin = bool(re.search(r"[a-zA-Z]", text))
    if (has_devanagari or has_telugu) and has_latin:
        return "mixed"
    if has_devanagari:
        return "hi"
    if has_telugu:
        return "te"
    return "en"


def extract_intent(
    utterance: str,
    retrieved_context: Optional[List[str]] = None,
) -> IntentExtraction:
    """Extract structured intent using Gemini API, with deterministic fallback."""
    if not settings.gemini_api_key:
        lang = _detect_language(utterance)
        req_decision = bool(_DECISION_PATTERNS.search(utterance))
        return IntentExtraction(
            service_need="citizen_service_inquiry",
            language_detected=lang,
            facts_collected={},
            confidence=0.75 if utterance.strip() else 0.0,
            requests_official_decision=req_decision,
            is_out_of_scope=False,
            is_ambiguous=False,
        )

    try:
        from google import genai

        client = genai.Client(api_key=settings.gemini_api_key)
        context_block = "\n---\n".join(retrieved_context or [])
        prompt = (
            "You are a strict NLU extractor for a Citizen Service Navigator.\n"
            "Use ONLY the provided context. Do not invent rules.\n"
            f"Context:\n{context_block}\n\n"
            f"User utterance: {utterance}\n"
            "Return JSON matching the IntentExtraction schema."
        )
        resp = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": IntentExtraction,
            },
        )
        return IntentExtraction.model_validate_json(resp.text)
    except Exception:
        return IntentExtraction(
            service_need="unknown",
            language_detected=_detect_language(utterance),
            confidence=0.0,
            requests_official_decision=bool(_DECISION_PATTERNS.search(utterance)),
        )
