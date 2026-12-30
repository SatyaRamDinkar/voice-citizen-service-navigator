"""Audio utilities: synthetic noise injection for stress testing and WER computation."""

import io
import random
import struct
import wave
from typing import List


def compute_wer(reference: str, hypothesis: str) -> float:
    """Compute Word Error Rate (WER) between reference and hypothesis strings."""
    ref_words: List[str] = reference.lower().split()
    hyp_words: List[str] = hypothesis.lower().split()
    if not ref_words:
        return 0.0 if not hyp_words else 1.0

    # Levenshtein distance at word level
    d = [[0] * (len(hyp_words) + 1) for _ in range(len(ref_words) + 1)]
    for i in range(len(ref_words) + 1):
        d[i][0] = i
    for j in range(len(hyp_words) + 1):
        d[0][j] = j

    for i in range(1, len(ref_words) + 1):
        for j in range(1, len(hyp_words) + 1):
            cost = 0 if ref_words[i - 1] == hyp_words[j - 1] else 1
            d[i][j] = min(
                d[i - 1][j] + 1,
                d[i][j - 1] + 1,
                d[i - 1][j - 1] + cost,
            )

    return round(d[len(ref_words)][len(hyp_words)] / len(ref_words), 4)


def add_synthetic_noise_wav(wav_bytes: bytes, noise_level: float = 0.05, seed: int = 42) -> bytes:
    """Add deterministic white noise to 16-bit PCM WAV bytes for stress testing."""
    rng = random.Random(seed)
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        params = wf.getparams()
        frames = wf.readframes(params.nframes)

    if params.sampwidth != 2:
        return wav_bytes

    samples = list(struct.unpack(f"<{len(frames) // 2}h", frames))
    max_amp = int(32767 * noise_level)
    noisy = [
        max(-32768, min(32767, s + rng.randint(-max_amp, max_amp)))
        for s in samples
    ]
    out_buf = io.BytesIO()
    with wave.open(out_buf, "wb") as wf_out:
        wf_out.setparams(params)
        wf_out.writeframes(struct.pack(f"<{len(noisy)}h", *noisy))
    return out_buf.getvalue()


def speed_perturb_wav(wav_bytes: bytes, factor: float = 0.9) -> bytes:
    """Resample 16-bit PCM WAV by adjusting framerate (speed perturbation)."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        params = wf.getparams()
        frames = wf.readframes(params.nframes)

    new_rate = max(8000, int(params.framerate * factor))
    out_buf = io.BytesIO()
    with wave.open(out_buf, "wb") as wf_out:
        wf_out.setnchannels(params.nchannels)
        wf_out.setsampwidth(params.sampwidth)
        wf_out.setframerate(new_rate)
        wf_out.writeframes(frames)
    return out_buf.getvalue()


def compute_rtf(processing_time_sec: float, audio_duration_sec: float) -> float:
    """Compute Real-Time Factor (RTF = Tp / Ta)."""
    if audio_duration_sec <= 0:
        return 0.0
    return round(processing_time_sec / audio_duration_sec, 4)
