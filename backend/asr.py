"""Pluggable ASR interface and Indian-language providers (Sarvam AI + Mock fallback)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
import time
from typing import Optional
import httpx

from backend.config import settings


@dataclass(frozen=True)
class TranscriptResult:
    """Structured output from an ASR provider."""

    text: str
    language_code: str
    confidence: float
    latency_ms: float
    provider: str
    cost_usd: float = 0.0
    error: Optional[str] = None


class ASRProvider(ABC):
    """Abstract base class for pluggable speech-to-text providers."""

    @abstractmethod
    def transcribe(
        self, audio_bytes: bytes, language_hint: str = "en-IN"
    ) -> TranscriptResult:
        """Transcribe raw audio bytes into text."""


class MockASRProvider(ASRProvider):
    """Deterministic mock/text-fallback ASR provider for testing."""

    def __init__(self, fallback_text: str = "") -> None:
        self.fallback_text = fallback_text

    def transcribe(
        self, audio_bytes: bytes, language_hint: str = "en-IN"
    ) -> TranscriptResult:
        start = time.perf_counter()
        if self.fallback_text:
            text = self.fallback_text
        else:
            try:
                text = audio_bytes.decode("utf-8", errors="ignore").strip()
            except Exception:
                text = ""
        latency_ms = (time.perf_counter() - start) * 1000.0
        return TranscriptResult(
            text=text,
            language_code=language_hint,
            confidence=0.99 if text else 0.0,
            latency_ms=round(latency_ms, 2),
            provider="mock",
            cost_usd=0.0,
        )


class SarvamASRProvider(ASRProvider):
    """Sarvam AI Speech-to-Text provider supporting hi-IN, te-IN, en-IN, and code-mixed speech."""

    API_URL = "https://api.sarvam.ai/speech-to-text"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def transcribe(
        self, audio_bytes: bytes, language_hint: str = "hi-IN"
    ) -> TranscriptResult:
        start = time.perf_counter()
        if not self.api_key:
            return TranscriptResult(
                text="",
                language_code=language_hint,
                confidence=0.0,
                latency_ms=0.0,
                provider="sarvam",
                error="SARVAM_API_KEY is not configured.",
            )

        headers = {"api-subscription-key": self.api_key}
        files = {"file": ("audio.wav", audio_bytes, "audio/wav")}
        data = {"language_code": language_hint, "model": "saarika:v2"}

        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.post(self.API_URL, headers=headers, files=files, data=data)
                resp.raise_for_status()
                body = resp.json()
            latency_ms = (time.perf_counter() - start) * 1000.0
            return TranscriptResult(
                text=body.get("transcript", "").strip(),
                language_code=body.get("language_code", language_hint),
                confidence=float(body.get("confidence", 0.9)),
                latency_ms=round(latency_ms, 2),
                provider="sarvam",
                cost_usd=0.0005,
            )
        except Exception as exc:
            latency_ms = (time.perf_counter() - start) * 1000.0
            return TranscriptResult(
                text="",
                language_code=language_hint,
                confidence=0.0,
                latency_ms=round(latency_ms, 2),
                provider="sarvam",
                error=f"ASR request failed: {exc}",
            )


def get_asr_provider(provider_name: Optional[str] = None) -> ASRProvider:
    """Factory returning the configured ASR provider."""
    name = (provider_name or settings.asr_provider).lower()
    if name == "sarvam":
        return SarvamASRProvider(api_key=settings.sarvam_api_key)
    return MockASRProvider()
