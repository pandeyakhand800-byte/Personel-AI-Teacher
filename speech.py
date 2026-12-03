"""
Local speech-to-text module using faster-whisper (Whisper 'base' model).

Everything runs offline on your CPU after the first-time model download.
"""

from __future__ import annotations

import os
import threading
from typing import Optional, Tuple

from faster_whisper import WhisperModel

WHISPER_MODEL_SIZE = "base"

# Keep one loaded Whisper model in memory so we don't reload it on every question.
_model_lock = threading.Lock()
_whisper_model: Optional[WhisperModel] = None


def _get_whisper_model() -> WhisperModel:
    """Load the Whisper 'base' model on first use and reuse it afterward."""
    global _whisper_model
    with _model_lock:
        if _whisper_model is None:
            # 'cpu' + 'int8' works reliably on standard Windows PCs without a GPU.
            _whisper_model = WhisperModel(
                WHISPER_MODEL_SIZE,
                device="cpu",
                compute_type="int8",
            )
        return _whisper_model


def preload_whisper() -> Tuple[bool, str]:
    """Preload Whisper 'base' into memory at startup so the first voice turn is fast."""
    try:
        _get_whisper_model()
        return True, "Whisper 'base' model loaded in memory."
    except Exception as exc:
        return False, f"Could not preload Whisper 'base': {exc}"


# Common Whisper silence hallucinations when mic captures brief room noise.
_NOISE_HALLUCINATIONS = {
    "thank you",
    "thank you.",
    "thanks for watching",
    "thanks for watching.",
    "bye",
    "bye.",
    "you",
    "you.",
}


def transcribe_audio(
    audio_path: Optional[str],
    pre_trimmed: bool = False,
) -> Tuple[str, Optional[str]]:
    """
    Transcribe a local microphone recording to text.

    Args:
        audio_path: Path to local WAV/audio file.
        pre_trimmed: Set True when browser VAD already isolated the speech segment
            for faster decoding with beam_size=1.

    Returns:
        (transcribed_text, error_message)
    """
    if not audio_path:
        return "", (
            "No microphone recording was received. Please allow microphone access "
            "and speak clearly."
        )

    if not os.path.exists(audio_path):
        return "", "The microphone audio file could not be found. Please try speaking again."

    if os.path.getsize(audio_path) < 1000:
        return "", (
            "The recording seems empty or too short. Please check your microphone "
            "and speak clearly."
        )

    try:
        model = _get_whisper_model()
        segments, _info = model.transcribe(
            audio_path,
            beam_size=1 if pre_trimmed else 3,
            best_of=1,
            condition_on_previous_text=False,
            vad_filter=not pre_trimmed,
            vad_parameters={"min_silence_duration_ms": 400} if not pre_trimmed else None,
        )
        segment_list = list(segments)
        text_parts = []
        for seg in segment_list:
            text = seg.text.strip()
            if not text:
                continue
            no_speech = getattr(seg, "no_speech_prob", 0.0) or 0.0
            if no_speech > 0.78:
                continue
            if len(segment_list) == 1 and no_speech > 0.50 and text.lower() in _NOISE_HALLUCINATIONS:
                continue
            text_parts.append(text)
        transcript = " ".join(text_parts).strip()
    except Exception as exc:
        return "", (
            "Could not transcribe your voice. Make sure your microphone is working "
            "and the Whisper 'base' model is downloaded. "
            f"(Details: {exc})"
        )

    if not transcript or len(transcript) < 2:
        return "", (
            "I couldn't catch clear speech. Please try saying that again."
        )

    return transcript, None
