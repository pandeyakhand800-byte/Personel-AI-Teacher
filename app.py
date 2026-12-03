"""
VYRON - Real-Time Local Virtual AI Teacher (Windows, 127.0.0.1 only)

Architecture:
- `/`          : Full-screen Live Voice Call with VYRON (60fps mouth + hand gestures,
                 browser voice activity detection, sentence-streamed audio replies)
- `/ws/voice`  : Local WebSocket streaming Whisper -> Ollama -> Windows SAPI TTS
- `/studio`    : Gradio fallback interface (mounted via FastAPI)
- `/health`    : Local readiness check for Ollama + Whisper

Privacy & local-first guarantees:
- Bound strictly to 127.0.0.1; no cloud APIs, API keys, accounts, or analytics.
- Microphone audio chunks are deleted immediately after transcription.
- Spoken TTS WAV bytes are streamed directly and cleaned up immediately.
- Short conversation history (last 4 turns) stays in memory for the live session only.
"""

from __future__ import annotations

import asyncio
import base64
from contextlib import asynccontextmanager
import json
import os
import socket
import tempfile
import threading
import webbrowser
from typing import Dict, List, Optional

# Disable Gradio and Hugging Face telemetry before importing gradio.
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
import gradio as gr
import uvicorn

from speech import preload_whisper, transcribe_audio
from teacher import (
    MAX_HISTORY_TURNS,
    ask_teacher,
    check_ollama_status,
    preload_ollama,
    stream_teacher_sentences,
)
from tts import cleanup_audio_file, synthesize_speech, synthesize_speech_bytes
from vyron_live import VYRON_LIVE_HTML

PORTRAIT_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "assets", "vyron_portrait.jpg"
)


def _pick_open_port(host: str = "127.0.0.1", preferred: int = 7860) -> int:
    """Find an available local port starting at 7860."""
    for port in range(preferred, preferred + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((host, port))
                return port
            except OSError:
                continue
    return preferred


def _warmup_models_in_background() -> None:
    """Preload Whisper 'base' and Ollama qwen3:4b-instruct so first voice reply is fast."""
    threading.Thread(target=preload_whisper, daemon=True).start()
    threading.Thread(target=preload_ollama, daemon=True).start()


def build_gradio_fallback() -> gr.Blocks:
    """Minimal Gradio interface mounted at /studio as an optional fallback."""
    theme = gr.themes.Base(
        primary_hue="sky",
        neutral_hue="slate",
        font=["Segoe UI", "system-ui", "sans-serif"],
        font_mono=["Consolas", "monospace"],
    )

    with gr.Blocks(
        title="VYRON — Text & Studio Fallback",
        theme=theme,
        analytics_enabled=False,
        delete_cache=(60, 300),
    ) as demo:
        history_state = gr.State([])
        last_tts_state = gr.State(None)

        gr.Markdown(
            "# VYRON — Studio Fallback\n"
            "For full-screen hands-free voice chat, open [http://127.0.0.1:7860/](/) directly."
        )
        question_box = gr.Textbox(label="Ask VYRON", placeholder="Type a question...")
        ask_btn = gr.Button("Ask VYRON", variant="primary")
        answer_md = gr.Markdown()
        audio_out = gr.Audio(label="Spoken Answer", type="filepath", autoplay=True)
        status_out = gr.Textbox(label="Status", interactive=False)

        def _answer(q: str, hist: List[Dict[str, str]], last_wav: Optional[str]):
            ans, new_hist, err = ask_teacher(q, hist)
            if err:
                return q, "", None, err, new_hist, last_wav
            cleanup_audio_file(last_wav)
            wav_path, warn = synthesize_speech(ans)
            return "", ans, wav_path, warn or "Ready", new_hist, wav_path

        ask_btn.click(
            fn=_answer,
            inputs=[question_box, history_state, last_tts_state],
            outputs=[question_box, answer_md, audio_out, status_out, history_state, last_tts_state],
        )

    return demo


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    _warmup_models_in_background()
    yield


def create_app(mount_gradio: bool = True) -> FastAPI:
    """Create the local FastAPI + WebSocket app (with Gradio mounted at /studio)."""
    app = FastAPI(title="VYRON — Live Virtual AI Teacher", lifespan=_lifespan)

    @app.get("/", response_class=HTMLResponse)
    async def index() -> HTMLResponse:
        return HTMLResponse(VYRON_LIVE_HTML)

    @app.get("/portrait.jpg")
    async def portrait_image() -> FileResponse:
        return FileResponse(PORTRAIT_FILE, media_type="image/jpeg")

    @app.get("/health")
    async def health() -> JSONResponse:
        ready, msg = check_ollama_status()
        return JSONResponse({"ollama_ready": ready, "message": msg})

    @app.websocket("/ws/voice")
    async def voice_ws(websocket: WebSocket) -> None:
        await websocket.accept()
        history: List[Dict[str, str]] = []
        active_task: Optional[asyncio.Task] = None
        cancel_event = threading.Event()

        ready, status_msg = await asyncio.to_thread(check_ollama_status)
        if not ready:
            await websocket.send_json({"type": "error", "message": status_msg})

        async def _send_json_safe(payload: dict) -> None:
            try:
                await websocket.send_json(payload)
            except Exception:
                pass

        def _send_from_thread(loop: asyncio.AbstractEventLoop, payload: dict, wait: bool = True) -> None:
            try:
                fut = asyncio.run_coroutine_threadsafe(_send_json_safe(payload), loop)
                if wait:
                    fut.result(timeout=5)
            except Exception:
                pass

        def _run_voice_turn(
            wav_bytes: bytes,
            current_history: List[Dict[str, str]],
            stop_flag: threading.Event,
            loop: asyncio.AbstractEventLoop,
        ) -> List[Dict[str, str]]:
            """Transcribe WAV bytes, stream Ollama sentences, and emit TTS WAV chunks."""
            fd, tmp_wav = tempfile.mkstemp(prefix="vyron_mic_", suffix=".wav")
            try:
                with os.fdopen(fd, "wb") as handle:
                    handle.write(wav_bytes)
                transcript, speech_err = transcribe_audio(tmp_wav, pre_trimmed=True)
            finally:
                cleanup_audio_file(tmp_wav)

            if stop_flag.is_set():
                return current_history

            if speech_err or not transcript:
                # If mic audio was just unclear/quiet noise, respond naturally in character.
                if "couldn't catch clear speech" in (speech_err or "").lower() or "empty or too short" in (speech_err or "").lower():
                    clarify_text = "Sorry, I didn't quite catch that clearly. Could you say that again?"
                    wav_out, _ = synthesize_speech_bytes(clarify_text)
                    if wav_out and not stop_flag.is_set():
                        b64_audio = base64.b64encode(wav_out).decode("ascii")
                        _send_from_thread(loop, {"type": "audio", "wav_b64": b64_audio})
                    _send_from_thread(
                        loop,
                        {"type": "done", "full_text": clarify_text, "clear_you": True},
                    )
                else:
                    _send_from_thread(
                        loop,
                        {
                            "type": "error",
                            "message": speech_err or "I couldn't hear clear speech. Please try again.",
                        },
                    )
                return current_history

            _send_from_thread(loop, {"type": "transcript", "text": transcript})

            updated_history = current_history
            full_answer = ""

            for event_type, payload in stream_teacher_sentences(transcript, current_history):
                if stop_flag.is_set():
                    break

                if event_type == "error":
                    _send_from_thread(loop, {"type": "error", "message": str(payload)})
                    return current_history

                if event_type == "token":
                    _send_from_thread(
                        loop,
                        {"type": "token", "text": str(payload)},
                        wait=False,
                    )

                elif event_type == "sentence":
                    sentence_text = str(payload)
                    wav_out, tts_warn = synthesize_speech_bytes(sentence_text)
                    if stop_flag.is_set():
                        break
                    if wav_out:
                        b64_audio = base64.b64encode(wav_out).decode("ascii")
                        _send_from_thread(loop, {"type": "audio", "wav_b64": b64_audio})
                    elif tts_warn:
                        _send_from_thread(
                            loop,
                            {"type": "status", "state": "ready", "notice": tts_warn},
                            wait=False,
                        )

                elif event_type == "done":
                    full_answer, updated_history = payload  # type: ignore[misc]

            if not stop_flag.is_set():
                _send_from_thread(loop, {"type": "done", "full_text": full_answer})

            return updated_history

        async def _handle_utterance(wav_bytes: bytes) -> None:
            nonlocal history
            loop = asyncio.get_running_loop()
            history = await asyncio.to_thread(
                _run_voice_turn,
                wav_bytes,
                history,
                cancel_event,
                loop,
            )

        try:
            while True:
                incoming = await websocket.receive()
                if incoming.get("type") == "websocket.disconnect":
                    break

                if "bytes" in incoming and incoming["bytes"]:
                    wav_data = incoming["bytes"]
                    if active_task and not active_task.done():
                        cancel_event.set()
                        try:
                            await active_task
                        except Exception:
                            pass
                    cancel_event = threading.Event()
                    active_task = asyncio.create_task(_handle_utterance(wav_data))

                elif "text" in incoming and incoming["text"]:
                    try:
                        cmd = json.loads(incoming["text"])
                    except ValueError:
                        continue
                    msg_type = cmd.get("type")
                    if msg_type == "interrupt":
                        cancel_event.set()
                    elif msg_type == "reset":
                        cancel_event.set()
                        history = []
        except WebSocketDisconnect:
            cancel_event.set()
        finally:
            cancel_event.set()

    if mount_gradio:
        gr.mount_gradio_app(app, build_gradio_fallback(), path="/studio")

    return app


if __name__ == "__main__":
    chosen_port = _pick_open_port("127.0.0.1", 7860)
    local_url = f"http://127.0.0.1:{chosen_port}/"
    print(f"VYRON is starting locally at: {local_url}")
    print("Keep this PowerShell window open. Press Ctrl+C to stop VYRON.")

    def _open_browser_soon() -> None:
        threading.Event().wait(1.4)
        webbrowser.open(local_url)

    threading.Thread(target=_open_browser_soon, daemon=True).start()

    uvicorn.run(
        create_app(mount_gradio=True),
        host="127.0.0.1",
        port=chosen_port,
        log_level="warning",
    )
