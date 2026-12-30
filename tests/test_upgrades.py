"""Unit tests for paper-inspired upgrades: post-ASR normalization, speed perturbation, and RTF."""

import io
import struct
import wave

from backend.asr_postprocess import normalize_asr_transcript
from backend.audio_utils import compute_rtf, speed_perturb_wav


def _make_wav(num_samples: int = 1600) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(struct.pack(f"<{num_samples}h", *([100] * num_samples)))
    return buf.getvalue()


def test_normalize_asr_transcript() -> None:
    raw = "I need aadhar and form one a for driving license on parivahan seva"
    norm = normalize_asr_transcript(raw)
    assert "Aadhaar" in norm
    assert "Form 1A" in norm
    assert "Driving Licence" in norm
    assert "Parivahan Sewa" in norm


def test_speed_perturb_wav_and_rtf() -> None:
    wav = _make_wav()
    perturbed = speed_perturb_wav(wav, factor=0.9)
    with wave.open(io.BytesIO(perturbed), "rb") as wf:
        assert wf.getframerate() == 14400
    assert compute_rtf(0.2, 2.0) == 0.1
