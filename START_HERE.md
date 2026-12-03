# VYRON — Personal AI Teacher (Version 1)

Welcome! **VYRON** is your free, beginner-friendly, **local-first virtual AI teacher** for Windows.
She appears on a full-screen dark studio interface: you ask any question with your microphone (or type it), `faster-whisper` transcribes your voice, local Ollama (`qwen3:4b-instruct`) explains the answer clearly, and Windows offline speech speaks it aloud while VYRON's voice aura responds in real time.

---

## Important First-Time Setup Note (Internet & Disk Space)

- **First-time setup requires an internet connection** and **several gigabytes (roughly 4–6 GB) of free disk space** to download Python packages, Ollama, the `qwen3:4b-instruct` language model, and the Whisper `base` speech model.
- **After setup is complete, the app runs locally on your PC (`127.0.0.1`)** with no cloud APIs, no API keys, no user accounts, no analytics, and no database.

---

## Step 1: Install Prerequisites

1. **Install Python 3.11 (64-bit for Windows)**
   - Download Python 3.11 from [python.org](https://www.python.org/downloads/windows/).
   - During installation, **check the box "Add python.exe to PATH"**.
   - Verify in PowerShell:
     ```powershell
     py -3.11 --version
     ```

2. **Install Ollama for Windows**
   - Download and install Ollama from [ollama.com/download/windows](https://ollama.com/download/windows).
   - Once installed, Ollama usually runs in the background (look for the Ollama icon in the Windows system tray).
   - Verify in PowerShell:
     ```powershell
     ollama --version
     ```

---

## Step 2: Set Up the Project in Windows PowerShell

Open **Windows PowerShell**, go to this project folder, create a Python 3.11 virtual environment, and install dependencies:

```powershell
cd "d:\personal ai teacher"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> **If PowerShell blocks `Activate.ps1`**, run this once in PowerShell and try activating again:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

---

## Step 3: Download the Local AI Models

1. **Download the teaching model (`qwen3:4b-instruct`) via Ollama:**
   ```powershell
   ollama pull qwen3:4b-instruct
   ```
   *(If Ollama is not running yet, start it from the Windows Start Menu or run `ollama serve` in a separate PowerShell window first.)*

2. **Whisper `base` model (automatic on first voice question):**
   - The first time you ask a question using the microphone, `faster-whisper` automatically downloads the Whisper `base` model (~145 MB) into your local Hugging Face cache.
   - *(Optional)* You can pre-download it right now so your first voice question is faster:
     ```powershell
     python -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu', compute_type='int8')"
     ```

---

## Step 4: Launch the App

With your virtual environment activated (you should see `(.venv)` in your PowerShell prompt):

```powershell
cd "d:\personal ai teacher"
.\.venv\Scripts\Activate.ps1
python app.py
```

- The app binds **only to `127.0.0.1`** (your own computer, never shared publicly).
- Your web browser should open automatically to `http://127.0.0.1:7860` (or whichever local port PowerShell prints if `7860` is busy).
- **Using VYRON (Hands-Free Live Voice Chat):**
  1. Click **⛶ Full Screen** in the top-right bar (or press **`F11`**) to make VYRON completely full-screen.
  2. Click **Start Voice Chat with VYRON** once to allow microphone access.
  3. Simply speak naturally — VYRON automatically detects when you finish speaking, transcribes your speech, streams her answer sentence-by-sentence, and moves her mouth and eyes naturally while speaking aloud.
  4. When she finishes speaking, she automatically returns to **Listening** for your next follow-up question (up to 4 recent turns are remembered in memory).
  5. Press **`Space`** or click **Stop & Speak** anytime to interrupt her mid-sentence, or open `http://127.0.0.1:7860/studio` if you ever want the typed fallback interface.

---

## Step 5: How to Stop the App

1. Close the browser tab.
2. Click inside the PowerShell window where `python app.py` is running and press **`Ctrl + C`**.
3. Wait a moment for the prompt to return (temporary answer audio files are cleaned up automatically).
4. *(Optional)* To also stop Ollama completely, right-click the Ollama icon in the Windows system tray and choose **Quit Ollama**.

---

## Privacy & Data Handling

- All speech recognition, AI reasoning, and text-to-speech run locally on your machine.
- Microphone recordings are deleted right after transcription.
- Temporary spoken-answer `.wav` files are deleted when you ask the next question, click **Clear Conversation**, or stop the app.
- No database, analytics, accounts, or personal data collection are used.

---

## Troubleshooting

- **"Ollama is not running yet"**
  - Open the Ollama app from the Windows Start Menu, or run `ollama serve` in another PowerShell window, then click **Recheck Ollama** in the app.
- **"Model `qwen3:4b-instruct` is not downloaded yet"**
  - Run `ollama pull qwen3:4b-instruct` in PowerShell and wait for it to finish.
- **Slow first response**
  - On CPU-only laptops, the very first question after starting Ollama can take 15–60 seconds while `qwen3:4b-instruct` loads into RAM. Follow-up questions are usually faster.
- **Microphone not working or empty recording**
  - Check **Windows Settings → Privacy & security → Microphone** and make sure desktop apps and your browser have microphone access.
  - Make sure the correct microphone is selected in **Windows Settings → System → Sound**.
  - You can always use the **typed-question fallback** at any time.
- **No sound / voice output**
  - Check your speaker volume and **Windows Settings → Time & language → Speech** to verify at least one Windows voice (such as *Microsoft Zira* or *Microsoft David*) is installed.

---

## About the Virtual Teacher Avatar (Version 1 vs Cloud Video Avatars)

- **Version 1 (Built-In Real Time):** **VYRON** presents the photorealistic studio portrait ([vyron_portrait.jpg](assets/vyron_portrait.jpg)) in a warm, softly lit studio with closer camera framing, photographic eyelid blinking, tear-free lower-lip/jaw lip-sync, and subtle presenter movement — running 100% locally with zero GPU needed.
- **Full-motion live video avatars (like pre-rendered AI video clips):**
  - Pre-rendered or real-time photorealistic full-body video with free-moving arms and hands (such as generative video models like Veo or commercial avatar APIs) requires datacenter cloud video services (paid/online) or high-VRAM NVIDIA RTX-class GPUs with heavy neural video models, which cannot synthesize full-body video in real time on a CPU-only PC.
