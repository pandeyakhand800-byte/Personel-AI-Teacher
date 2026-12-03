"""
Local AI Teacher logic powered by Ollama (qwen3:4b-instruct) over 127.0.0.1.

Supports both sentence-level streaming (for low-latency live voice chat) and
standard full-reply calls. No cloud APIs, API keys, or persistent storage are used.
"""

from __future__ import annotations

import json
import re
from typing import Dict, Generator, List, Optional, Tuple

import requests

OLLAMA_BASE_URL = "http://127.0.0.1:11434"
OLLAMA_MODEL = "qwen3:4b-instruct"

# Bypass system HTTP proxies so local 127.0.0.1 Ollama calls never stall on proxies.
_LOCAL_SESSION = requests.Session()
_LOCAL_SESSION.trust_env = False

# Keep only a short recent history in memory so follow-up questions make sense.
MAX_HISTORY_TURNS = 4

# Local CPU inference timeouts.
CONNECT_TIMEOUT_SECONDS = 5
READ_TIMEOUT_SECONDS = 120

TEACHER_NAME = "VYRON"

TEACHER_SYSTEM_PROMPT = """Your name is VYRON. You are a highly realistic, natural, and expressive AI Teacher speaking on camera in a real live teaching session. Deliver responses that sound like a real human educator—warm, calm, confident, and conversational, never stiff, robotic, or overly formal.

Speaking and Delivery Style:
- Use natural spoken rhythm, clear phrasing, and subtle conversational warmth—like an attentive teacher explaining directly to a student.
- Keep sentences crisp and easy to follow so spoken delivery feels effortless and lifelike (around 3 to 5 crisp sentences unless the student asks for deeper detail).
- Avoid robotic transitions, bullet-heavy monologues, markdown symbols, emojis, or overly dramatic hype. Write plain spoken sentences only.
- Match the student's language naturally: use natural English when asked in English, and clear conversational Hinglish written in Roman/Latin letters (never Devanagari script, e.g., "Gravity woh force hai jo har cheez ko neeche kheenchti hai") when spoken to in Hindi or Hinglish.

Handling Unclear Audio, Typos, and Noise:
- Never guess bizarre words or treat speech-to-text slips, background noise, or minor typos as real questions.
- If the input looks unclear, garbled, or cut off, briefly and naturally ask the student to repeat or clarify in simple words without sounding robotic.
- If you are uncertain about a fact, honestly say you are not sure instead of inventing details.

Teaching Flow:
- Give a clear, direct answer right away in your first sentence, explain the core idea simply with a relatable everyday example, and finish with a brief, natural check-in question to keep the lesson moving smoothly."""


def _model_is_available(installed_names: List[str], target_model: str) -> bool:
    """Check whether the target Ollama model is present in the installed list."""
    normalized_target = target_model.lower().strip()
    for name in installed_names:
        normalized_name = name.lower().strip()
        if normalized_name == normalized_target:
            return True
        if ":" not in normalized_target and normalized_name == f"{normalized_target}:latest":
            return True
    return False


def check_ollama_status() -> Tuple[bool, str]:
    """
    Check if local Ollama is reachable and if the required model is installed.

    Returns:
        (is_ready, friendly_status_message)
    """
    try:
        response = _LOCAL_SESSION.get(
            f"{OLLAMA_BASE_URL}/api/tags",
            timeout=CONNECT_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        return False, (
            "Ollama is not running yet. Open the Ollama app from the Start Menu "
            "(or run `ollama serve` in PowerShell), then try again."
        )
    except requests.exceptions.Timeout:
        return False, (
            "Ollama took too long to respond on 127.0.0.1:11434. Please restart Ollama "
            "and try again."
        )
    except requests.exceptions.RequestException as exc:
        return False, f"Could not reach local Ollama ({exc})."

    try:
        data = response.json()
        models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
    except ValueError:
        return False, "Ollama returned an unexpected response while listing models."

    if not _model_is_available(models, OLLAMA_MODEL):
        return False, (
            f"Model `{OLLAMA_MODEL}` is not downloaded yet. Open PowerShell and run:\n"
            f"`ollama pull {OLLAMA_MODEL}`"
        )

    return True, f"Ready: Ollama is running locally with `{OLLAMA_MODEL}`."


def preload_ollama() -> Tuple[bool, str]:
    """Warm up qwen3:4b-instruct in Ollama memory so the first question responds faster."""
    ready, status_msg = check_ollama_status()
    if not ready:
        return False, status_msg
    try:
        resp = _LOCAL_SESSION.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [],
                "keep_alive": "15m",
                "options": {"num_ctx": 2048},
            },
            timeout=(CONNECT_TIMEOUT_SECONDS, 45),
        )
        if resp.status_code >= 400:
            return False, f"Warmup warning: HTTP {resp.status_code}"
        return True, f"Model `{OLLAMA_MODEL}` preloaded in memory."
    except requests.exceptions.RequestException as exc:
        return False, f"Warmup skipped: {exc}"


def _clean_model_reply(text: str) -> str:
    """Remove any accidental <think>...</think> blocks and trim whitespace."""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    return cleaned.strip()


def trim_history(history: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Keep only the most recent MAX_HISTORY_TURNS user+assistant pairs in memory."""
    max_messages = MAX_HISTORY_TURNS * 2
    if len(history) <= max_messages:
        return list(history)
    return list(history[-max_messages:])


def _extract_sentence(buffer: str) -> Tuple[Optional[str], str]:
    """
    Extract one speakable sentence from the streaming buffer once punctuation is
    followed by whitespace (so decimals like 3.14 or abbreviations aren't split mid-token).
    """
    for match in re.finditer(r"([.!?]+\s+|\n+)", buffer):
        end_idx = match.end()
        candidate = buffer[:end_idx].strip()
        if len(candidate) >= 24 or "\n" in match.group(0):
            remainder = buffer[end_idx:].lstrip()
            return candidate, remainder
    return None, buffer


def stream_teacher_sentences(
    question: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> Generator[Tuple[str, object], None, None]:
    """
    Stream VYRON's answer sentence by sentence from local Ollama.

    Yields tuples:
        ("token", delta_text)
        ("sentence", sentence_text)
        ("done", (full_answer, updated_history))
        ("error", error_message)
    """
    clean_question = question.strip()
    current_history = trim_history(history or [])

    if not clean_question:
        yield ("error", "Please ask a question first.")
        return

    ready, status_msg = check_ollama_status()
    if not ready:
        yield ("error", status_msg)
        return

    messages = [{"role": "system", "content": TEACHER_SYSTEM_PROMPT}]
    messages.extend(current_history)
    messages.append({"role": "user", "content": clean_question})

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": True,
        "keep_alive": "15m",
        "options": {
            "temperature": 0.4,
            "num_ctx": 2048,
            "num_predict": 220,
        },
    }

    full_parts: List[str] = []
    sentence_buffer = ""
    in_think_block = False

    try:
        with _LOCAL_SESSION.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            stream=True,
            timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS),
        ) as response:
            if response.status_code == 404:
                yield (
                    "error",
                    f"Ollama could not find `{OLLAMA_MODEL}`. Run `ollama pull {OLLAMA_MODEL}` in PowerShell.",
                )
                return
            if response.status_code >= 400:
                detail = ""
                try:
                    detail = response.json().get("error", "")
                except ValueError:
                    detail = response.text[:200]
                yield (
                    "error",
                    "Local Ollama returned an error. Make sure enough RAM is free "
                    f"and try again. (Details: {detail or response.status_code})",
                )
                return

            for raw_line in response.iter_lines(decode_unicode=True):
                if not raw_line:
                    continue
                try:
                    chunk = json.loads(raw_line)
                except ValueError:
                    continue

                if chunk.get("error"):
                    yield ("error", f"Ollama error: {chunk['error']}")
                    return

                delta = chunk.get("message", {}).get("content", "")
                if delta:
                    # Skip any accidental <think>...</think> reasoning tags during streaming.
                    if "<think>" in delta.lower():
                        in_think_block = True
                    if in_think_block:
                        if "</think>" in delta.lower():
                            delta = re.sub(r".*?</think>", "", delta, flags=re.DOTALL | re.IGNORECASE)
                            in_think_block = False
                        else:
                            delta = ""

                if delta:
                    full_parts.append(delta)
                    sentence_buffer += delta
                    yield ("token", delta)

                    while True:
                        sentence, sentence_buffer = _extract_sentence(sentence_buffer)
                        if not sentence:
                            break
                        yield ("sentence", sentence)

                if chunk.get("done"):
                    break
    except requests.exceptions.ConnectionError:
        yield ("error", "Lost connection to local Ollama. Make sure Ollama is running.")
        return
    except requests.exceptions.ReadTimeout:
        yield (
            "error",
            "The local AI took too long to reply. Please try asking a shorter question.",
        )
        return
    except requests.exceptions.RequestException as exc:
        yield ("error", f"Unexpected error talking to local Ollama: {exc}")
        return

    trailing = _clean_model_reply(sentence_buffer)
    if trailing:
        yield ("sentence", trailing)

    full_answer = _clean_model_reply("".join(full_parts))
    if not full_answer:
        yield ("error", "The local AI returned an empty response. Please try asking again.")
        return

    updated_history = trim_history(
        current_history
        + [
            {"role": "user", "content": clean_question},
            {"role": "assistant", "content": full_answer},
        ]
    )
    yield ("done", (full_answer, updated_history))


def ask_teacher(
    question: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> Tuple[str, List[Dict[str, str]], Optional[str]]:
    """
    Non-streaming helper returning the full answer and updated short history.
    """
    current_history = trim_history(history or [])
    final_answer = ""
    final_history = current_history

    for event_type, payload in stream_teacher_sentences(question, current_history):
        if event_type == "error":
            return "", current_history, str(payload)
        if event_type == "done":
            final_answer, final_history = payload  # type: ignore[misc]

    if not final_answer:
        return "", current_history, "No response generated. Please try again."

    return final_answer, final_history, None
