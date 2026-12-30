"""Phase 2 unit tests: pluggable ASR, error handling, synthetic noise, and WER."""

import io
import struct
import wave

from backend.asr import MockASRProvider, SarvamASRProvider, get_asr_provider
from backend.audio_utils import add_synthetic_noise_wav, compute_wer


def _make_dummy_wav(num_samples: int = 160) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(struct.pack(f"<{num_samples}h", *([0] * num_samples)))
    return buf.getvalue()


def test_mock_asr_provider_fallback_and_bytes() -> None:
    asr = MockASRProvider()
    res = asr.transcribe(b"mera driving licence renew karna hai", language_hint="hi-IN")
    assert res.text == "mera driving licence renew karna hai"
    assert res.language_code == "hi-IN"
    assert res.provider == "mock"
    assert res.error is None


def test_sarvam_asr_missing_key_graceful_error() -> None:
    asr = SarvamASRProvider(api_key="")
    res = asr.transcribe(b"fake-wav", language_hint="te-IN")
    assert res.text == ""
    assert res.error is not None
    assert "SARVAM_API_KEY" in res.error


def test_get_asr_provider_factory() -> None:
    assert isinstance(get_asr_provider("mock"), MockASRProvider)
    assert isinstance(get_asr_provider("sarvam"), SarvamASRProvider)


def test_compute_wer() -> None:
    assert compute_wer("hello world", "hello world") == 0.0
    assert compute_wer("hello world", "hello") == 0.5
    assert compute_wer("", "") == 0.0


def test_add_synthetic_noise_wav() -> None:
    clean = _make_dummy_wav()
    noisy = add_synthetic_noise_wav(clean, noise_level=0.1)
    assert len(noisy) == len(clean)
    assert noisy != clean
