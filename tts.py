"""
Offline text-to-speech (TTS) module using pyttsx3 and Windows SAPI voices.

Design note for beginners:
Gradio runs user actions on background worker threads, where Windows COM/SAPI5
inside pyttsx3 can sometimes stall if reused across threads. Running each speech
synthesis in a quick helper subprocess keeps every spoken answer clean and reliable.
"""

from __future__ import annotations

import argparse
import atexit
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Optional, Tuple

import pyttsx3

# Common female-sounding Windows SAPI5 voice names/tokens (checked case-insensitively).
FEMALE_VOICE_HINTS = (
    "zira",
    "hazel",
    "susan",
    "eva",
    "jenny",
    "aria",
    "sonia",
    "libby",
    "clara",
    "natasha",
    "heera",
    "neerja",
    "catherine",
    "linda",
    "emma",
    "sara",
    "female",
)

ENGLISH_HINTS = ("en-us", "en_us", "en-gb", "en_gb", "english")

# Dedicated temp folder for generated answer audio, cleaned up automatically.
_TTS_TEMP_DIR = tempfile.mkdtemp(prefix="personal_ai_teacher_tts_")


def cleanup_audio_file(filepath: Optional[str]) -> None:
    """Safely remove a temporary audio file if it exists inside the OS temp folder."""
    if not filepath:
        return
    try:
        abs_path = os.path.normcase(os.path.abspath(filepath))
        abs_temp = os.path.normcase(os.path.abspath(tempfile.gettempdir()))
        if os.path.commonpath([abs_path, abs_temp]) == abs_temp and os.path.exists(abs_path):
            os.remove(abs_path)
    except (OSError, ValueError):
        pass


def cleanup_tts_temp_dir() -> None:
    """Remove the temporary TTS directory when the app exits."""
    shutil.rmtree(_TTS_TEMP_DIR, ignore_errors=True)


atexit.register(cleanup_tts_temp_dir)


def prepare_text_for_speech(text: str) -> str:
    """
    Strip Markdown formatting and emojis so Windows SAPI speaks naturally
    without reading symbols or Unicode emoji descriptions aloud.
    """
    cleaned = text
    # Convert Markdown links [label](url) -> label
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    # Remove code fences and inline backticks
    cleaned = re.sub(r"```[\s\S]*?```", " ", cleaned)
    cleaned = cleaned.replace("`", "")
    # Remove heading markers and bold/italic markers
    cleaned = re.sub(r"^#{1,6}\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"__([^_]+)__", r"\1", cleaned)
    cleaned = cleaned.replace("*", "")
    # Remove emojis / pictographs / variation selectors so SAPI doesn't read them aloud
    cleaned = re.sub(
        r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE00-\uFE0F\u200D]+",
        " ",
        cleaned,
    )
    # Collapse extra blank lines and extra spaces
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n{2,}", "\n", cleaned)
    return cleaned.strip()


def select_preferred_voice(voices: list) -> Optional[object]:
    """
    Pick an installed female-sounding Windows voice when available;
    otherwise fall back to a sensible installed voice (preferring English).
    """
    if not voices:
        return None

    def _voice_text(voice: object) -> str:
        name = str(getattr(voice, "name", "") or "")
        vid = str(getattr(voice, "id", "") or "")
        gender = str(getattr(voice, "gender", "") or "")
        return f"{name} {vid} {gender}".lower()

    def _is_english(voice: object) -> bool:
        info = _voice_text(voice)
        return any(hint in info for hint in ENGLISH_HINTS)

    def _is_female(voice: object) -> bool:
        gender = str(getattr(voice, "gender", "") or "").lower()
        if "female" in gender:
            return True
        info = _voice_text(voice)
        return any(hint in info for hint in FEMALE_VOICE_HINTS)

    # 1. Prefer an English female-sounding voice first.
    for voice in voices:
        if _is_female(voice) and _is_english(voice):
            return voice

    # 2. Any installed female-sounding voice.
    for voice in voices:
        if _is_female(voice):
            return voice

    # 3. Any installed English voice.
    for voice in voices:
        if _is_english(voice):
            return voice

    # 4. Fallback to the first installed voice.
    return voices[0]


def _synthesize_to_wav_in_process(text: str, output_wav_path: str) -> None:
    """Initialize pyttsx3, choose the best voice, and save spoken audio to a WAV file."""
    engine = pyttsx3.init("sapi5" if sys.platform.startswith("win") else None)
    try:
        voices = engine.getProperty("voices") or []
        chosen = select_preferred_voice(voices)
        if chosen is not None and getattr(chosen, "id", None):
            engine.setProperty("voice", chosen.id)

        # Slightly calmer speaking speed (~170 wpm) is easier to follow for learners.
        engine.setProperty("rate", 170)
        engine.setProperty("volume", 1.0)

        engine.save_to_file(text, output_wav_path)
        engine.runAndWait()
    finally:
        try:
            engine.stop()
        except Exception:
            pass


def synthesize_speech(text: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Generate a temporary WAV file speaking `text` offline using Windows SAPI.

    Returns:
        (wav_filepath, warning_message)
        If TTS fails, wav_filepath is None and warning_message explains why,
        while the written explanation can still be shown to the user.
    """
    spoken_text = prepare_text_for_speech(text)
    if not spoken_text:
        return None, "Nothing to read aloud."

    fd_txt, txt_path = tempfile.mkstemp(
        prefix="speech_input_", suffix=".txt", dir=_TTS_TEMP_DIR
    )
    fd_wav, wav_path = tempfile.mkstemp(
        prefix="teacher_answer_", suffix=".wav", dir=_TTS_TEMP_DIR
    )
    os.close(fd_wav)

    try:
        with os.fdopen(fd_txt, "w", encoding="utf-8") as handle:
            handle.write(spoken_text)

        result = subprocess.run(
            [sys.executable, os.path.abspath(__file__), "--text-file", txt_path, "--out", wav_path],
            capture_output=True,
            text=True,
            timeout=45,
        )
        if result.returncode != 0:
            cleanup_audio_file(wav_path)
            detail = (result.stderr or result.stdout or "Unknown TTS error").strip()
            return None, (
                "Written answer is ready, but Windows voice output had an error. "
                f"(Details: {detail})"
            )

        if not os.path.exists(wav_path) or os.path.getsize(wav_path) < 100:
            cleanup_audio_file(wav_path)
            return None, (
                "Written answer is ready, but no spoken audio was produced. "
                "Please check that Windows Speech voices are installed in Windows Settings."
            )

        return wav_path, None
    except subprocess.TimeoutExpired:
        cleanup_audio_file(wav_path)
        return None, "Written answer is ready, but generating spoken audio took too long."
    except Exception as exc:
        cleanup_audio_file(wav_path)
        return None, f"Written answer is ready, but speech synthesis failed: {exc}"
    finally:
        cleanup_audio_file(txt_path)


def synthesize_speech_bytes(text: str) -> Tuple[Optional[bytes], Optional[str]]:
    """
    Generate spoken WAV bytes in memory and immediately remove the temporary file.
    Ideal for low-latency WebSocket streaming playback.
    """
    wav_path, warning = synthesize_speech(text)
    if not wav_path:
        return None, warning
    try:
        with open(wav_path, "rb") as handle:
            return handle.read(), None
    except OSError as exc:
        return None, f"Could not read synthesized audio: {exc}"
    finally:
        cleanup_audio_file(wav_path)


def _main() -> int:
    parser = argparse.ArgumentParser(description="Offline Windows SAPI WAV generator")
    parser.add_argument("--text-file", required=True, help="UTF-8 text file to speak")
    parser.add_argument("--out", required=True, help="Output WAV file path")
    args = parser.parse_args()

    with open(args.text_file, "r", encoding="utf-8") as handle:
        text = handle.read()

    _synthesize_to_wav_in_process(text, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
