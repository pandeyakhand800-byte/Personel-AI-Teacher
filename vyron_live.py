"""
Full-screen, hands-free Live Voice Call UI for VYRON (Photorealistic Virtual AI Teacher).

Features:
- Pure full-screen executive studio voice-call layout (zero Record/Stop/Ask clutter).
- High-DPI HTML5 Canvas presentation of photorealistic VYRON (/portrait.jpg):
  - Pre-baked bilinear curved-smile mouth sprites (tear-free photographic lip-sync)
  - Photographic upper-eyelid blinking sampled directly from her portrait
  - Natural breathing, attentive listening tilt, thoughtful thinking focus, and subtle head motion
- Warm studio lighting, close camera framing, and subtle presenter movement
- Browser Web Audio VAD (Voice Activity Detection) with 16 kHz mono WAV upload
- Seamless gapless sentence-by-sentence AudioBuffer playback via WebSocket
"""

from __future__ import annotations

VYRON_LIVE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>VYRON — Live Virtual AI Teacher</title>
  <style>
    :root {
      --bg-deep: #030a10;
      --cyan: #38bdf8;
      --indigo: #818cf8;
      --emerald: #34d399;
      --amber: #fbbf24;
      --text: #f8fafc;
      --glass: rgba(6, 13, 24, 0.72);
      --border: rgba(125, 211, 252, 0.24);
    }

    * {
      box-sizing: border-box;
      user-select: none;
    }

    html, body {
      margin: 0;
      padding: 0;
      width: 100vw;
      height: 100vh;
      overflow: hidden;
      background: #030a10;
      color: var(--text);
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    }

    #stage-canvas {
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100vh;
      display: block;
    }

    .hud-top {
      position: fixed;
      top: 18px;
      left: 24px;
      right: 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      z-index: 20;
      pointer-events: none;
    }

    .hud-top > * {
      pointer-events: auto;
    }

    .brand-pill {
      display: inline-flex;
      align-items: center;
      gap: 12px;
      padding: 10px 18px;
      border-radius: 999px;
      background: var(--glass);
      border: 1px solid var(--border);
      backdrop-filter: blur(18px);
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
    }

    .status-dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #64748b;
      box-shadow: 0 0 12px rgba(100, 116, 139, 0.6);
      transition: background 0.25s ease, box-shadow 0.25s ease;
    }

    body[data-state="listening"] .status-dot {
      background: var(--emerald);
      box-shadow: 0 0 14px var(--emerald);
    }

    body[data-state="capturing"] .status-dot {
      background: var(--cyan);
      box-shadow: 0 0 18px var(--cyan);
    }

    body[data-state="thinking"] .status-dot {
      background: var(--amber);
      box-shadow: 0 0 16px var(--amber);
    }

    body[data-state="speaking"] .status-dot {
      background: var(--indigo);
      box-shadow: 0 0 18px var(--indigo);
    }

    .brand-name {
      font-weight: 900;
      letter-spacing: 0.2em;
      font-size: 1rem;
      background: linear-gradient(90deg, #ffffff, #7dd3fc);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }

    .brand-role {
      font-size: 0.72rem;
      font-weight: 600;
      letter-spacing: 0.08em;
      color: #7dd3fc;
      padding: 3px 9px;
      border-radius: 999px;
      background: rgba(56, 189, 248, 0.14);
      border: 1px solid rgba(56, 189, 248, 0.3);
    }

    .state-text {
      font-size: 0.76rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: #cbd5e1;
      text-transform: uppercase;
    }

    .hud-actions {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .icon-btn {
      appearance: none;
      cursor: pointer;
      padding: 9px 14px;
      border-radius: 999px;
      background: var(--glass);
      color: #e2e8f0;
      border: 1px solid var(--border);
      backdrop-filter: blur(16px);
      font-size: 0.82rem;
      font-weight: 600;
      transition: transform 0.15s ease, border-color 0.2s ease, background 0.2s ease;
    }

    .icon-btn:hover {
      transform: translateY(-1px);
      border-color: rgba(56, 189, 248, 0.65);
      background: rgba(10, 22, 42, 0.92);
    }

    #notice-banner {
      position: fixed;
      top: 76px;
      left: 50%;
      transform: translateX(-50%);
      max-width: min(680px, 90vw);
      padding: 11px 18px;
      border-radius: 14px;
      background: rgba(127, 29, 29, 0.88);
      border: 1px solid rgba(251, 113, 133, 0.55);
      color: #ffe4e6;
      font-size: 0.88rem;
      line-height: 1.45;
      backdrop-filter: blur(12px);
      z-index: 30;
      display: none;
      text-align: center;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
    }

    #notice-banner.info {
      background: rgba(8, 18, 34, 0.9);
      border-color: rgba(56, 189, 248, 0.45);
      color: #e0f2fe;
    }

    .hud-bottom {
      position: fixed;
      bottom: 20px;
      left: 50%;
      transform: translateX(-50%);
      width: min(820px, 92vw);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 12px;
      z-index: 20;
      pointer-events: none;
    }

    .subtitle-card {
      width: 100%;
      padding: 12px 22px;
      border-radius: 18px;
      background: rgba(3, 10, 18, 0.72);
      border: 1px solid rgba(125, 211, 252, 0.22);
      backdrop-filter: blur(18px);
      text-align: center;
      transition: opacity 0.25s ease;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.5);
    }

    .subtitle-card.hidden {
      opacity: 0;
      pointer-events: none;
    }

    .you-said {
      font-size: 0.84rem;
      color: #7dd3fc;
      margin-bottom: 4px;
      min-height: 1em;
    }

    .vyron-said {
      font-size: 1.02rem;
      line-height: 1.48;
      color: #f8fafc;
      font-weight: 500;
      user-select: text;
    }

    .call-dock {
      display: flex;
      align-items: center;
      gap: 12px;
      pointer-events: auto;
    }

    #call-btn {
      appearance: none;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 12px;
      padding: 14px 30px;
      border-radius: 999px;
      border: 1px solid rgba(56, 189, 248, 0.55);
      background: linear-gradient(135deg, #0284c7, #4f46e5);
      color: #ffffff;
      font-size: 1rem;
      font-weight: 700;
      letter-spacing: 0.02em;
      box-shadow: 0 12px 36px rgba(56, 189, 248, 0.35);
      transition: transform 0.16s ease, box-shadow 0.2s ease, background 0.25s ease;
    }

    #call-btn:hover {
      transform: translateY(-2px);
      box-shadow: 0 16px 42px rgba(56, 189, 248, 0.48);
    }

    #call-btn.active {
      background: linear-gradient(135deg, rgba(16, 185, 129, 0.28), rgba(8, 17, 32, 0.92));
      border-color: rgba(52, 211, 153, 0.65);
      box-shadow: 0 0 28px rgba(52, 211, 153, 0.28);
    }

    #interrupt-btn {
      appearance: none;
      cursor: pointer;
      padding: 13px 20px;
      border-radius: 999px;
      border: 1px solid rgba(251, 191, 36, 0.55);
      background: rgba(8, 17, 32, 0.88);
      color: #fde68a;
      font-size: 0.9rem;
      font-weight: 700;
      display: none;
      backdrop-filter: blur(12px);
    }

    #interrupt-btn.visible {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .mic-meter {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #e0f2fe;
      transition: transform 0.08s linear, background 0.2s ease;
    }
  </style>
</head>
<body data-state="idle">
  <canvas id="stage-canvas"></canvas>

  <div class="hud-top">
    <div class="brand-pill">
      <span class="status-dot"></span>
      <span class="brand-name">VYRON</span>
      <span class="brand-role">AI TEACHER</span>
      <span id="state-text" class="state-text">Ready — Tap Start to Talk</span>
    </div>
    <div class="hud-actions">
      <button id="subtitles-btn" class="icon-btn" type="button">Subtitles: On</button>
      <button id="reset-btn" class="icon-btn" type="button">New Topic</button>
      <button id="fs-btn" class="icon-btn" type="button">⛶ Full Screen</button>
    </div>
  </div>

  <div id="notice-banner"></div>

  <div class="hud-bottom">
    <div id="subtitle-card" class="subtitle-card">
      <div id="you-said" class="you-said"></div>
      <div id="vyron-said" class="vyron-said">
        Hi, I'm VYRON, your personal AI teacher. Tap Start Voice Chat below and speak naturally!
      </div>
    </div>

    <div class="call-dock">
      <button id="call-btn" type="button">
        <span id="mic-meter" class="mic-meter"></span>
        <span id="call-btn-label">Start Voice Chat with VYRON</span>
      </button>
      <button id="interrupt-btn" type="button">Stop &amp; Speak</button>
    </div>
  </div>

  <script>
    (() => {
      const canvas = document.getElementById("stage-canvas");
      const ctx = canvas.getContext("2d");

      const stateTextEl = document.getElementById("state-text");
      const noticeEl = document.getElementById("notice-banner");
      const subtitleCard = document.getElementById("subtitle-card");
      const youSaidEl = document.getElementById("you-said");
      const vyronSaidEl = document.getElementById("vyron-said");
      const callBtn = document.getElementById("call-btn");
      const callBtnLabel = document.getElementById("call-btn-label");
      const micMeter = document.getElementById("mic-meter");
      const interruptBtn = document.getElementById("interrupt-btn");
      const fsBtn = document.getElementById("fs-btn");
      const subtitlesBtn = document.getElementById("subtitles-btn");
      const resetBtn = document.getElementById("reset-btn");

      let appState = "idle"; // idle | listening | capturing | thinking | speaking
      let subtitlesVisible = true;
      let ws = null;
      let callActive = false;

      let audioCtx = null;
      let micStream = null;
      let micProcessor = null;
      let micSilentGain = null;
      let playbackAnalyser = null;
      let freqData = null;

      let audioQueue = [];
      let isPlayingAudio = false;
      let activeBufferSource = null;
      let serverStreamDone = true;

      let isCapturing = false;
      let silenceMs = 0;
      let speechMs = 0;
      let consecutiveSpeechFrames = 0;
      let noiseFloor = 0.012;
      let preRollChunks = [];
      let capturedChunks = [];
      let inputSampleRate = 48000;

      // Facial animation state
      let animMouthVal = 0; // -0.35 (relaxed/thinking) .. 0.0 (smile) .. +1.0 (open)
      let animMouthRound = 0.2; // 0.0 (wide 'ee/ah') .. 0.90 (rounded 'oo/oh')
      let animVoiceAmp = 0;
      let thinkingBlend = 0;
      let blinkTimer = 2.6;
      let blinkValue = 0;
      let headTilt = 0;
      let headBob = 0;
      let focusZoom = 1;

      // 2D Viseme matrix: OPEN_VALS x ROUND_VALS (with wide cheek-to-mouth rounding)
      const OPEN_VALS = [-0.35, 0.0, 0.24, 0.48, 0.74, 1.0];
      const ROUND_VALS = [0.0, 0.45, 0.90];
      let mouthSprites = []; // 2D array [openIdx][roundIdx]
      let mouthBox = null;

      // Pre-baked upward-right thinking eye patches for realistic silent thinking gaze
      let thinkingEyePatches = [];

      // Pre-baked silky smooth eye blink patches (sampled below eyebrow only)
      const BLINK_LEVELS = [0.35, 0.65, 0.90, 1.0];
      let blinkSprites = [];

      const portraitImg = new Image();
      let portraitLoaded = false;
      portraitImg.onload = () => {
        portraitLoaded = true;
        buildMouthSprites();
        buildThinkingEyePatches();
        buildBlinkSprites();
      };
      portraitImg.src = "/portrait.jpg";

      function buildBlinkSprites() {
        const iw = portraitImg.naturalWidth;
        const ih = portraitImg.naturalHeight;
        if (!iw || !ih) return;

        const srcCanvas = document.createElement("canvas");
        srcCanvas.width = iw;
        srcCanvas.height = ih;
        const sctx = srcCanvas.getContext("2d");
        sctx.drawImage(portraitImg, 0, 0);
        const fullData = sctx.getImageData(0, 0, iw, ih).data;

        const specs = [
          { ex: 0.415 * iw, ey: 0.292 * ih, rx: 0.037 * iw, ry: 0.0092 * ih, lidTop: 0.2735 * ih, lidBot: 0.2775 * ih },
          { ex: 0.552 * iw, ey: 0.288 * ih, rx: 0.038 * iw, ry: 0.0092 * ih, lidTop: 0.2695 * ih, lidBot: 0.2735 * ih },
        ];

        blinkSprites = specs.map((sp) => {
          const eyeTop = sp.ey - sp.ry * 1.15;
          const eyeBot = sp.ey + sp.ry * 1.05;
          const x0 = Math.max(0, Math.floor(sp.ex - sp.rx - 3));
          const x1 = Math.min(iw, Math.ceil(sp.ex + sp.rx + 3));
          const y0 = Math.max(0, Math.floor(eyeTop - 2));
          const y1 = Math.min(ih, Math.ceil(eyeBot + 3));
          const bw = x1 - x0;
          const bh = y1 - y0;

          const frames = BLINK_LEVELS.map((blinkAmt) => {
            const dropY = eyeTop + (eyeBot - eyeTop) * blinkAmt;
            const c = document.createElement("canvas");
            c.width = bw;
            c.height = bh;
            const cctx = c.getContext("2d");
            const outImg = cctx.createImageData(bw, bh);
            const out = outImg.data;

            for (let py = 0; py < bh; py++) {
              const absY = y0 + py;
              for (let px = 0; px < bw; px++) {
                const absX = x0 + px;
                const u = (absX - sp.ex) / sp.rx;
                const absU = Math.abs(u);
                const topCurve = eyeTop + sp.ry * 0.48 * (u * u);
                const curLidCurve = dropY - (sp.ry * 0.22 * blinkAmt - sp.ry * 0.48 * (1 - blinkAmt)) * (u * u);

                const inEye = absU < 1.0 && absY >= topCurve && absY <= curLidCurve;
                const lashDist = Math.abs(absY - curLidCurve);
                const inLash = absU < 0.96 && lashDist < 1.8 && absY >= topCurve;

                if (!inEye && !inLash) continue;

                const v = Math.max(0, Math.min(1, (absY - topCurve) / Math.max(1.0, curLidCurve - topCurve)));
                const sampleY = sp.lidTop + v * (sp.lidBot - sp.lidTop);
                const syLo = Math.max(0, Math.min(ih - 1, Math.floor(sampleY)));
                const syHi = Math.max(0, Math.min(ih - 1, syLo + 1));
                const fy = sampleY - syLo;

                // 3-pixel horizontal average for silky smooth eyelid skin
                let r = 0, g = 0, b = 0;
                for (const dx of [-1, 0, 1]) {
                  const sx = Math.max(0, Math.min(iw - 1, absX + dx));
                  const i0 = (syLo * iw + sx) * 4;
                  const i1 = (syHi * iw + sx) * 4;
                  r += fullData[i0] * (1 - fy) + fullData[i1] * fy;
                  g += fullData[i0 + 1] * (1 - fy) + fullData[i1 + 1] * fy;
                  b += fullData[i0 + 2] * (1 - fy) + fullData[i1 + 2] * fy;
                }
                const shade = 1.0 - 0.12 * Math.pow(v, 1.3);
                r = (r / 3) * shade;
                g = (g / 3) * shade;
                b = (b / 3) * shade;

                let lashAlpha = 0;
                if (absU < 0.96 && lashDist < 1.8) {
                  lashAlpha = (1 - lashDist / 1.8) * 0.85;
                  r = r * (1 - lashAlpha) + 22 * lashAlpha;
                  g = g * (1 - lashAlpha) + 16 * lashAlpha;
                  b = b * (1 - lashAlpha) + 18 * lashAlpha;
                }

                const topFade = Math.max(0, Math.min(1, (absY - topCurve) / 3.0));
                const botFade = Math.max(0, Math.min(1, (curLidCurve - absY) / 1.2));
                const cornerFade = Math.max(0, Math.min(1, (1 - absU) / 0.12));
                let alpha = inEye ? topFade * botFade * cornerFade : 0;
                if (inLash) alpha = Math.max(alpha, lashAlpha * cornerFade);

                const oIdx = (py * bw + px) * 4;
                out[oIdx] = r;
                out[oIdx + 1] = g;
                out[oIdx + 2] = b;
                out[oIdx + 3] = Math.round(255 * alpha);
              }
            }

            cctx.putImageData(outImg, 0, 0);
            return c;
          });

          return { frames, nx: x0 / iw, ny: y0 / ih, nw: bw / iw, nh: bh / ih };
        });
      }

      function buildThinkingEyePatches() {
        const iw = portraitImg.naturalWidth;
        const ih = portraitImg.naturalHeight;
        if (!iw || !ih) return;

        const srcCanvas = document.createElement("canvas");
        srcCanvas.width = iw;
        srcCanvas.height = ih;
        const sctx = srcCanvas.getContext("2d");
        sctx.drawImage(portraitImg, 0, 0);

        const gazeDx = 3.5 * (iw / 896);
        const gazeDy = -2.4 * (ih / 1200);
        const specs = [
          { ex: 0.415 * iw, ey: 0.292 * ih, rx: 0.032 * iw, ry: 0.009 * ih },
          { ex: 0.552 * iw, ey: 0.288 * ih, rx: 0.033 * iw, ry: 0.009 * ih },
        ];

        thinkingEyePatches = specs.map((sp) => {
          const x0 = Math.max(0, Math.floor(sp.ex - sp.rx - 2));
          const x1 = Math.min(iw, Math.ceil(sp.ex + sp.rx + 2));
          const y0 = Math.max(0, Math.floor(sp.ey - sp.ry - 2));
          const y1 = Math.min(ih, Math.ceil(sp.ey + sp.ry + 2));
          const bw = x1 - x0;
          const bh = y1 - y0;

          const srcData = sctx.getImageData(x0, y0, bw, bh).data;
          const patchCanvas = document.createElement("canvas");
          patchCanvas.width = bw;
          patchCanvas.height = bh;
          const pctx = patchCanvas.getContext("2d");
          const outImg = pctx.createImageData(bw, bh);
          const out = outImg.data;

          for (let py = 0; py < bh; py++) {
            const absY = y0 + py;
            for (let px = 0; px < bw; px++) {
              const absX = x0 + px;
              const dist = Math.pow((absX - sp.ex) / sp.rx, 2) + Math.pow((absY - sp.ey) / sp.ry, 2);
              const mask = Math.pow(Math.max(0, Math.min(1, 1 - dist)), 1.1);
              const sx = Math.max(0, Math.min(bw - 1, Math.round(px - gazeDx * mask)));
              const sy = Math.max(0, Math.min(bh - 1, Math.round(py - gazeDy * mask)));
              const sIdx = (sy * bw + sx) * 4;
              const dIdx = (py * bw + px) * 4;
              out[dIdx] = srcData[sIdx];
              out[dIdx + 1] = srcData[sIdx + 1];
              out[dIdx + 2] = srcData[sIdx + 2];
              out[dIdx + 3] = Math.round(255 * Math.min(1, mask * 1.4));
            }
          }
          pctx.putImageData(outImg, 0, 0);
          return { canvas: patchCanvas, nx: x0 / iw, ny: y0 / ih, nw: bw / iw, nh: bh / ih };
        });
      }

      function buildMouthSprites() {
        const iw = portraitImg.naturalWidth;
        const ih = portraitImg.naturalHeight;
        if (!iw || !ih) return;

        const cx = 0.488 * iw;
        const halfW = 0.064 * iw;
        const wideHalfW = 0.095 * iw;
        const centerSplitY = 0.405 * ih;
        const cornerLift = 0.014 * ih;
        const chinY = 0.480 * ih;

        const x0 = Math.max(0, Math.floor(cx - wideHalfW - 6));
        const x1 = Math.min(iw, Math.ceil(cx + wideHalfW + 6));
        const y0 = Math.max(0, Math.floor(0.365 * ih));
        const y1 = Math.min(ih, Math.ceil(chinY + 6));
        const bw = x1 - x0;
        const bh = y1 - y0;

        mouthBox = {
          x0,
          y0,
          w: bw,
          h: bh,
          nx: x0 / iw,
          ny: y0 / ih,
          nw: bw / iw,
          nh: bh / ih,
        };

        const srcCanvas = document.createElement("canvas");
        srcCanvas.width = bw;
        srcCanvas.height = bh;
        const sctx = srcCanvas.getContext("2d");
        sctx.drawImage(portraitImg, x0, y0, bw, bh, 0, 0, bw, bh);
        const srcData = sctx.getImageData(0, 0, bw, bh).data;

        mouthSprites = OPEN_VALS.map((openVal) =>
          ROUND_VALS.map((roundVal) => {
            const spCanvas = document.createElement("canvas");
            spCanvas.width = bw;
            spCanvas.height = bh;
            const spCtx = spCanvas.getContext("2d");

            if (Math.abs(openVal) <= 0.01 && roundVal <= 0.01) {
              spCtx.drawImage(srcCanvas, 0, 0);
              return spCanvas;
            }

            const outImg = spCtx.createImageData(bw, bh);
            const out = outImg.data;
            const effectiveRound = openVal < 0 ? roundVal * 0.25 : roundVal;

            for (let py = 0; py < bh; py++) {
              const absY = y0 + py;
              const wy = Math.exp(-Math.pow((absY - 0.402 * ih) / (0.036 * ih), 2));
              for (let px = 0; px < bw; px++) {
                const absX = x0 + px;
                const u = Math.max(-1, Math.min(1, (absX - cx) / halfW));
                const uw = Math.max(-1, Math.min(1, (absX - cx) / wideHalfW));
                const absU = Math.abs(u);
                const hx = 0.5 * (1 + Math.cos(u * Math.PI));
                const localSplit = centerSplitY - cornerLift * (u * u);

                // Smooth wide cheek-to-mouth horizontal rounding (zero corner crease!)
                const wx = Math.pow(0.5 * (1 + Math.cos(uw * Math.PI)), 0.8);
                const srcLocalX = cx + (absX - cx) * (1.0 + 0.22 * effectiveRound * wx * wy) - x0;
                let srcLocalY = py;

                let drop = 0;
                let targetBot = localSplit;
                if (openVal < 0) {
                  const lift = ih * 0.005 * (-openVal) * Math.pow(hx, 1.15);
                  targetBot = localSplit - lift;
                  if (absU < 0.96 && absY >= targetBot && absY <= chinY) {
                    const tLo = Math.max(0, Math.min(1, (absY - targetBot) / Math.max(1.0, chinY - targetBot)));
                    const lipStart = localSplit + 1.5 * (-openVal) * hx;
                    srcLocalY = lipStart + tLo * (chinY - lipStart) - y0;
                  }
                } else {
                  drop = ih * (0.0145 * openVal + 0.002 * effectiveRound) * Math.pow(hx, 1.08);
                  targetBot = localSplit + drop;
                  if (absU < 0.96 && absY >= targetBot && absY <= chinY) {
                    const tLo = Math.max(0, Math.min(1, (absY - targetBot) / Math.max(1.0, chinY - targetBot)));
                    const lipStart = localSplit + 1.2 * hx;
                    srcLocalY = lipStart + tLo * (chinY - lipStart) - y0;
                  }
                }

                const xLo = Math.max(0, Math.min(bw - 1, Math.floor(srcLocalX)));
                const xHi = Math.max(0, Math.min(bw - 1, xLo + 1));
                const fx = srcLocalX - xLo;
                const yLo = Math.max(0, Math.min(bh - 1, Math.floor(srcLocalY)));
                const yHi = Math.max(0, Math.min(bh - 1, yLo + 1));
                const fy = srcLocalY - yLo;

                const i00 = (yLo * bw + xLo) * 4;
                const i10 = (yLo * bw + xHi) * 4;
                const i01 = (yHi * bw + xLo) * 4;
                const i11 = (yHi * bw + xHi) * 4;

                let r = (srcData[i00] * (1 - fx) + srcData[i10] * fx) * (1 - fy) +
                        (srcData[i01] * (1 - fx) + srcData[i11] * fx) * fy;
                let g = (srcData[i00 + 1] * (1 - fx) + srcData[i10 + 1] * fx) * (1 - fy) +
                        (srcData[i01 + 1] * (1 - fx) + srcData[i11 + 1] * fx) * fy;
                let b = (srcData[i00 + 2] * (1 - fx) + srcData[i10 + 2] * fx) * (1 - fy) +
                        (srcData[i01 + 2] * (1 - fx) + srcData[i11 + 2] * fx) * fy;

                if (openVal > 0.04 && drop > 0.7) {
                  const cavTop = localSplit - 2.0 * Math.pow(hx, 0.45);
                  const cavEnd = targetBot + 2.5 * hx;
                  if (absY >= cavTop && absY < cavEnd && absU < 0.92) {
                    const vCav = Math.max(0, Math.min(1, (absY - cavTop) / Math.max(1.0, cavEnd - cavTop)));
                    const botFade = Math.min(1, (1 - vCav) / 0.22);
                    const cavAlpha = Math.pow(botFade, 0.72) * Math.min(1, hx * 1.25) * 0.94;
                    r = r * (1 - cavAlpha) + 28 * cavAlpha;
                    g = g * (1 - cavAlpha) + 10 * cavAlpha;
                    b = b * (1 - cavAlpha) + 13 * cavAlpha;

                    // Lower teeth attached inside lower lip rim, moving down 1:1 with lower lip
                    const teethBot = targetBot + 3.0 * hx;
                    const teethH = Math.min(drop * 0.58 + 2.4, 9.5 * (ih / 1200));
                    const teethTop = teethBot - teethH;
                    const teethSpan = 0.66 - 0.10 * effectiveRound;
                    if (absY >= teethTop && absY < teethBot && absU < teethSpan) {
                      const edgeFade = Math.max(0, 1 - Math.pow(absU / teethSpan, 2.3));
                      const toothV = Math.max(0, Math.min(1, (absY - teethTop) / Math.max(1.0, teethH)));
                      const vertProf = Math.min(1, toothV / 0.24) * Math.min(1, (1 - toothV) / 0.34);
                      const grooves = 0.93 + 0.07 * Math.cos(u * 21.0);
                      const shade = (0.76 + 0.24 * edgeFade) * grooves * (0.90 + 0.10 * toothV);
                      const tAlpha = edgeFade * Math.pow(vertProf, 0.6) * 0.94;
                      r = r * (1 - tAlpha) + 224 * shade * tAlpha;
                      g = g * (1 - tAlpha) + 215 * shade * tAlpha;
                      b = b * (1 - tAlpha) + 206 * shade * tAlpha;
                    }
                  }
                }

                const outIdx = (py * bw + px) * 4;
                out[outIdx] = r;
                out[outIdx + 1] = g;
                out[outIdx + 2] = b;
                out[outIdx + 3] = 255;
              }
            }

            spCtx.putImageData(outImg, 0, 0);
            return spCanvas;
          })
        );
      }

      function showNotice(msg, isInfo = false) {
        if (!msg) {
          noticeEl.style.display = "none";
          return;
        }
        noticeEl.textContent = msg;
        noticeEl.className = isInfo ? "info" : "";
        noticeEl.style.display = "block";
      }

      function setAppState(nextState, labelText) {
        appState = nextState;
        document.body.setAttribute("data-state", nextState);
        if (labelText) stateTextEl.textContent = labelText;
        if (nextState === "speaking" || nextState === "thinking") {
          interruptBtn.classList.add("visible");
        } else {
          interruptBtn.classList.remove("visible");
        }
      }

      fsBtn.addEventListener("click", () => {
        if (!document.fullscreenElement) {
          document.documentElement.requestFullscreen?.().catch(() => {});
        } else {
          document.exitFullscreen?.().catch(() => {});
        }
      });

      document.addEventListener("fullscreenchange", () => {
        fsBtn.textContent = document.fullscreenElement ? "✕ Exit Full Screen" : "⛶ Full Screen";
      });

      subtitlesBtn.addEventListener("click", () => {
        subtitlesVisible = !subtitlesVisible;
        subtitlesBtn.textContent = subtitlesVisible ? "Subtitles: On" : "Subtitles: Off";
        subtitleCard.classList.toggle("hidden", !subtitlesVisible);
      });

      resetBtn.addEventListener("click", () => {
        stopPlaybackOnly();
        youSaidEl.textContent = "";
        vyronSaidEl.textContent = "Fresh start! Ask me anything whenever you're ready.";
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "reset" }));
        }
      });

      interruptBtn.addEventListener("click", () => interruptVyron());

      window.addEventListener("keydown", (e) => {
        if (e.code === "Space" && callActive && (appState === "speaking" || appState === "thinking")) {
          e.preventDefault();
          interruptVyron();
        }
      });

      function stopPlaybackOnly() {
        audioQueue = [];
        serverStreamDone = true;
        if (activeBufferSource) {
          try { activeBufferSource.stop(); } catch (_) {}
          activeBufferSource = null;
        }
        isPlayingAudio = false;
        animVoiceAmp = 0;
      }

      function interruptVyron() {
        stopPlaybackOnly();
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "interrupt" }));
        }
        if (callActive) {
          setAppState("listening", "Listening — Speak anytime...");
        } else {
          setAppState("idle", "Ready — Tap Start to Talk");
        }
      }

      function encodeWav16k(chunks, srcRate) {
        let totalLen = 0;
        for (const c of chunks) totalLen += c.length;
        const merged = new Float32Array(totalLen);
        let offset = 0;
        for (const c of chunks) {
          merged.set(c, offset);
          offset += c.length;
        }

        const targetRate = 16000;
        let samples;
        if (srcRate === targetRate) {
          samples = merged;
        } else {
          const ratio = srcRate / targetRate;
          const outLen = Math.max(1, Math.floor(merged.length / ratio));
          samples = new Float32Array(outLen);
          for (let i = 0; i < outLen; i++) {
            const start = Math.floor(i * ratio);
            const end = Math.min(merged.length, Math.floor((i + 1) * ratio));
            let sum = 0;
            let cnt = 0;
            for (let j = start; j < end; j++) {
              sum += merged[j];
              cnt++;
            }
            samples[i] = cnt > 0 ? sum / cnt : merged[start] || 0;
          }
        }

        const buffer = new ArrayBuffer(44 + samples.length * 2);
        const view = new DataView(buffer);
        function writeStr(pos, str) {
          for (let i = 0; i < str.length; i++) view.setUint8(pos + i, str.charCodeAt(i));
        }
        writeStr(0, "RIFF");
        view.setUint32(4, 36 + samples.length * 2, true);
        writeStr(8, "WAVE");
        writeStr(12, "fmt ");
        view.setUint32(16, 16, true);
        view.setUint16(20, 1, true);
        view.setUint16(22, 1, true);
        view.setUint32(24, targetRate, true);
        view.setUint32(28, targetRate * 2, true);
        view.setUint16(32, 2, true);
        view.setUint16(34, 16, true);
        writeStr(36, "data");
        view.setUint32(40, samples.length * 2, true);

        let idx = 44;
        for (let i = 0; i < samples.length; i++) {
          const s = Math.max(-1, Math.min(1, samples[i]));
          view.setInt16(idx, s < 0 ? s * 0x8000 : s * 0x7fff, true);
          idx += 2;
        }
        return buffer;
      }

      async function enqueueWavBase64(b64) {
        if (!audioCtx) return;
        const bin = atob(b64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        try {
          if (audioCtx.state === "suspended") await audioCtx.resume();
          const audioBuffer = await audioCtx.decodeAudioData(bytes.buffer.slice(0));
          audioQueue.push(audioBuffer);
          playNextInQueue();
        } catch (err) {
          console.error("Audio decode error:", err);
        }
      }

      function playNextInQueue() {
        if (isPlayingAudio) return;
        if (audioQueue.length === 0) {
          if (serverStreamDone) {
            if (callActive) {
              setAppState("listening", "Listening — Speak anytime...");
            } else {
              setAppState("idle", "Ready — Tap Start to Talk");
            }
          }
          return;
        }

        const nextBuf = audioQueue.shift();
        const src = audioCtx.createBufferSource();
        src.buffer = nextBuf;
        src.connect(playbackAnalyser);
        activeBufferSource = src;
        isPlayingAudio = true;
        setAppState("speaking", "Speaking — VYRON is explaining");

        src.onended = () => {
          if (activeBufferSource === src) activeBufferSource = null;
          isPlayingAudio = false;
          playNextInQueue();
        };
        src.start();
      }

      function connectWebSocket() {
        return new Promise((resolve, reject) => {
          const proto = location.protocol === "https:" ? "wss:" : "ws:";
          ws = new WebSocket(`${proto}//${location.host}/ws/voice`);
          ws.binaryType = "arraybuffer";

          ws.onopen = () => {
            showNotice("");
            resolve();
          };
          ws.onerror = () => reject(new Error("Could not connect to local VYRON server."));
          ws.onclose = () => {
            if (callActive) {
              showNotice("Connection to local VYRON server closed. Check PowerShell and tap Start again.");
              endVoiceCall();
            }
          };

          ws.onmessage = (event) => {
            const msg = JSON.parse(event.data);
            if (msg.type === "status") {
              if (msg.state === "thinking") {
                setAppState("thinking", msg.text || "Thinking...");
              } else if (msg.state === "ready") {
                showNotice(msg.notice || "", true);
              }
            } else if (msg.type === "transcript") {
              youSaidEl.textContent = `You: "${msg.text}"`;
              vyronSaidEl.textContent = "VYRON is thinking...";
              serverStreamDone = false;
            } else if (msg.type === "token") {
              if (
                vyronSaidEl.textContent === "VYRON is answering..." ||
                vyronSaidEl.textContent === "VYRON is thinking..."
              ) {
                vyronSaidEl.textContent = "";
              }
              vyronSaidEl.textContent += msg.text;
            } else if (msg.type === "audio") {
              enqueueWavBase64(msg.wav_b64);
            } else if (msg.type === "done") {
              serverStreamDone = true;
              if (msg.clear_you) youSaidEl.textContent = "";
              if (msg.full_text) vyronSaidEl.textContent = msg.full_text;
              if (!isPlayingAudio && audioQueue.length === 0 && callActive) {
                setAppState("listening", "Listening — Speak anytime...");
              }
            } else if (msg.type === "error") {
              serverStreamDone = true;
              showNotice(msg.message, false);
              if (callActive && !isPlayingAudio) {
                setAppState("listening", "Listening — Speak anytime...");
              }
            }
          };
        });
      }

      async function startVoiceCall() {
        try {
          showNotice("Connecting microphone and warming up VYRON...", true);
          const Ctx = window.AudioContext || window.webkitAudioContext;
          if (!audioCtx) audioCtx = new Ctx();
          if (audioCtx.state === "suspended") await audioCtx.resume();

          if (!playbackAnalyser) {
            playbackAnalyser = audioCtx.createAnalyser();
            playbackAnalyser.fftSize = 128;
            playbackAnalyser.smoothingTimeConstant = 0.56;
            playbackAnalyser.connect(audioCtx.destination);
            freqData = new Uint8Array(playbackAnalyser.frequencyBinCount);
          }

          await connectWebSocket();

          micStream = await navigator.mediaDevices.getUserMedia({
            audio: {
              echoCancellation: true,
              noiseSuppression: true,
              autoGainControl: true,
            },
          });

          inputSampleRate = audioCtx.sampleRate;
          const micSource = audioCtx.createMediaStreamSource(micStream);
          micProcessor = audioCtx.createScriptProcessor(2048, 1, 1);
          micSilentGain = audioCtx.createGain();
          micSilentGain.gain.value = 0;

          const frameMs = (2048 / inputSampleRate) * 1000;
          const maxPreRollFrames = Math.ceil(400 / frameMs);

          micProcessor.onaudioprocess = (ev) => {
            if (!callActive) return;
            const input = ev.inputBuffer.getChannelData(0);

            if (appState === "speaking" || appState === "thinking" || isPlayingAudio || !serverStreamDone) {
              isCapturing = false;
              consecutiveSpeechFrames = 0;
              silenceMs = 0;
              speechMs = 0;
              capturedChunks = [];
              preRollChunks = [];
              micMeter.style.transform = "scale(1)";
              return;
            }

            let sumSq = 0;
            for (let i = 0; i < input.length; i++) sumSq += input[i] * input[i];
            const rms = Math.sqrt(sumSq / input.length);
            micMeter.style.transform = `scale(${Math.min(1.9, 1 + rms * 16).toFixed(2)})`;

            const threshold = Math.max(0.018, noiseFloor * 2.4);
            const copy = new Float32Array(input);

            if (!isCapturing) {
              noiseFloor = noiseFloor * 0.96 + Math.min(0.04, rms) * 0.04;
              preRollChunks.push(copy);
              if (preRollChunks.length > maxPreRollFrames) preRollChunks.shift();

              if (rms > threshold) {
                consecutiveSpeechFrames++;
                if (consecutiveSpeechFrames >= 2) {
                  isCapturing = true;
                  capturedChunks = [...preRollChunks];
                  preRollChunks = [];
                  speechMs = frameMs * 2;
                  silenceMs = 0;
                  setAppState("capturing", "Hearing you...");
                }
              } else {
                consecutiveSpeechFrames = 0;
              }
            } else {
              capturedChunks.push(copy);
              if (rms > threshold * 0.85) {
                speechMs += frameMs;
                silenceMs = 0;
              } else {
                silenceMs += frameMs;
              }

              if (silenceMs >= 800 || speechMs + silenceMs >= 14000) {
                const chunksToSend = capturedChunks;
                const totalSpeech = speechMs;
                isCapturing = false;
                consecutiveSpeechFrames = 0;
                silenceMs = 0;
                speechMs = 0;
                capturedChunks = [];

                if (totalSpeech >= 380 && ws && ws.readyState === WebSocket.OPEN) {
                  const wavBuf = encodeWav16k(chunksToSend, inputSampleRate);
                  serverStreamDone = false;
                  youSaidEl.textContent = "Processing your question...";
                  vyronSaidEl.textContent = "VYRON is thinking...";
                  setAppState("thinking", "Thinking about your question...");
                  ws.send(wavBuf);
                } else {
                  setAppState("listening", "Listening — Speak anytime...");
                }
              }
            }
          };

          micSource.connect(micProcessor);
          micProcessor.connect(micSilentGain);
          micSilentGain.connect(audioCtx.destination);

          callActive = true;
          callBtn.classList.add("active");
          callBtnLabel.textContent = "Live Voice Active (Tap to End)";
          showNotice("");
          setAppState("listening", "Listening — Speak anytime...");
        } catch (err) {
          console.error(err);
          showNotice(
            "Microphone could not start. Check Windows microphone permission for your browser " +
            `and make sure python app.py is running. (${err.message})`
          );
          endVoiceCall();
        }
      }

      function endVoiceCall() {
        callActive = false;
        isCapturing = false;
        stopPlaybackOnly();

        if (micProcessor) {
          try { micProcessor.disconnect(); } catch (_) {}
          micProcessor = null;
        }
        if (micSilentGain) {
          try { micSilentGain.disconnect(); } catch (_) {}
          micSilentGain = null;
        }
        if (micStream) {
          micStream.getTracks().forEach((t) => t.stop());
          micStream = null;
        }
        if (ws) {
          try { ws.close(); } catch (_) {}
          ws = null;
        }

        callBtn.classList.remove("active");
        callBtnLabel.textContent = "Start Voice Chat with VYRON";
        micMeter.style.transform = "scale(1)";
        setAppState("idle", "Ready — Tap Start to Talk");
      }

      callBtn.addEventListener("click", () => {
        if (callActive) {
          endVoiceCall();
        } else {
          startVoiceCall();
        }
      });

      function resizeCanvas() {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.round(window.innerWidth * dpr);
        canvas.height = Math.round(window.innerHeight * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
      window.addEventListener("resize", resizeCanvas);
      resizeCanvas();

      function lerp(a, b, t) {
        return a + (b - a) * t;
      }

      function drawPhotographicEyeBlink(px, py, pw, ph, blinkAmt) {
        if (blinkAmt <= 0.12 || blinkSprites.length === 0) return;
        let bestIdx = 0;
        let bestDist = 999;
        for (let i = 0; i < BLINK_LEVELS.length; i++) {
          const d = Math.abs(BLINK_LEVELS[i] - blinkAmt);
          if (d < bestDist) {
            bestDist = d;
            bestIdx = i;
          }
        }
        for (const sp of blinkSprites) {
          ctx.drawImage(
            sp.frames[bestIdx],
            px + sp.nx * pw,
            py + sp.ny * ph,
            sp.nw * pw,
            sp.nh * ph
          );
        }
      }

      function drawBakedMouth(px, py, pw, ph, openVal, roundVal) {
        if (!mouthBox || mouthSprites.length === 0) return;
        let oi = 1;
        let od = 999;
        for (let i = 0; i < OPEN_VALS.length; i++) {
          const d = Math.abs(OPEN_VALS[i] - openVal);
          if (d < od) {
            od = d;
            oi = i;
          }
        }
        let ri = 0;
        let rd = 999;
        for (let j = 0; j < ROUND_VALS.length; j++) {
          const d = Math.abs(ROUND_VALS[j] - roundVal);
          if (d < rd) {
            rd = d;
            ri = j;
          }
        }
        if (Math.abs(OPEN_VALS[oi]) <= 0.01 && ROUND_VALS[ri] <= 0.01) return;
        const sprite = mouthSprites[oi][ri];
        ctx.drawImage(
          sprite,
          px + mouthBox.nx * pw,
          py + mouthBox.ny * ph,
          mouthBox.nw * pw,
          mouthBox.nh * ph
        );
      }

      function drawThinkingEyeGaze(px, py, pw, ph, blend) {
        if (blend <= 0.03 || thinkingEyePatches.length === 0) return;
        ctx.save();
        ctx.globalAlpha = blend;
        for (const p of thinkingEyePatches) {
          ctx.drawImage(p.canvas, px + p.nx * pw, py + p.ny * ph, p.nw * pw, p.nh * ph);
        }
        ctx.restore();
      }

      function drawDigitalClassroom(w, h, t, voiceAmp) {
        // A soft, warm studio backdrop keeps the portrait looking like a person on camera.
        const wallGrad = ctx.createLinearGradient(0, 0, w, h);
        wallGrad.addColorStop(0, "#182027");
        wallGrad.addColorStop(0.48, "#11171d");
        wallGrad.addColorStop(1, "#090d12");
        ctx.fillStyle = wallGrad;
        ctx.fillRect(0, 0, w, h);

        const keyLight = ctx.createRadialGradient(w * 0.52, h * 0.30, 0, w * 0.52, h * 0.30, h * 0.9);
        keyLight.addColorStop(0, "rgba(205, 174, 139, 0.13)");
        keyLight.addColorStop(0.42, "rgba(114, 133, 149, 0.06)");
        keyLight.addColorStop(1, "rgba(4, 7, 10, 0)");
        ctx.fillStyle = keyLight;
        ctx.fillRect(0, 0, w, h);

        // Keep a quiet edge vignette for depth; avoid floating graphics over the face.
        const vignette = ctx.createRadialGradient(w * 0.5, h * 0.42, h * 0.12, w * 0.5, h * 0.42, Math.max(w, h) * 0.72);
        vignette.addColorStop(0, "rgba(0, 0, 0, 0)");
        vignette.addColorStop(1, "rgba(0, 0, 0, 0.42)");
        ctx.fillStyle = vignette;
        ctx.fillRect(0, 0, w, h);

      }

      let lastTime = performance.now();

      function renderFrame(now) {
        const dt = Math.min(0.05, (now - lastTime) / 1000);
        lastTime = now;
        const t = now / 1000;

        // 1. Live audio amplitude & 2D viseme (open + rounding from spectral balance)
        let targetMouthVal = 0;
        let targetMouthRound = 0.20;
        let targetVoice = 0;

        if (isPlayingAudio && playbackAnalyser && freqData) {
          playbackAnalyser.getByteFrequencyData(freqData);
          let low = 0, mid = 0, high = 0;
          for (let i = 1; i < 6; i++) low += freqData[i];
          for (let i = 6; i < 18; i++) mid += freqData[i];
          for (let i = 18; i < 34; i++) high += freqData[i];
          low /= 5 * 255;
          mid /= 12 * 255;
          high /= 16 * 255;

          const energy = Math.min(1, (low * 0.85 + mid * 1.45 + high * 0.7) * 1.5);
          targetVoice = energy;
          // Higher low-frequency ratio -> rounded 'oo/oh' viseme; brighter high-freq -> open 'ee/ah'
          const balance = (low + 0.02) / (low + high + 0.05);
          targetMouthRound = Math.max(0.05, Math.min(0.90, (balance - 0.35) * 1.8));
          if (energy < 0.09) {
            targetMouthVal = -0.35;
          } else {
            targetMouthVal = Math.min(1.0, Math.pow(energy, 0.82) * 1.15);
          }
        } else if (appState === "thinking") {
          targetMouthVal = -0.35;
          targetMouthRound = 0.10;
        }

        animVoiceAmp = lerp(animVoiceAmp, targetVoice, Math.min(1, dt * 16));
        animMouthVal = lerp(animMouthVal, targetMouthVal, Math.min(1, dt * 22));
        animMouthRound = lerp(animMouthRound, targetMouthRound, Math.min(1, dt * 14));
        thinkingBlend = lerp(thinkingBlend, appState === "thinking" ? 1.0 : 0.0, Math.min(1, dt * 4.5));

        // 2. Natural blinking (slightly slower reflective blinks while thinking)
        blinkTimer -= dt;
        if (blinkTimer <= 0) {
          blinkTimer = appState === "thinking" ? 1.6 + Math.random() * 2.2 : 2.4 + Math.random() * 3.4;
          blinkValue = 1;
        }
        blinkValue = Math.max(0, blinkValue - dt * (appState === "thinking" ? 5.5 : 8.0));
        const blinkAmt = Math.sin(blinkValue * Math.PI);

        // 3. Natural executive presenter posture & unmistakable thinking behavior
        let targetTilt = Math.sin(t * 0.38) * 0.002;
        let targetBob = Math.sin(t * 0.8) * 0.7;
        let targetZoom = 1.0;

        if (appState === "listening" || appState === "capturing") {
          targetTilt = 0.006 + Math.sin(t * 0.55) * 0.002;
          targetBob = Math.sin(t * 0.9) * 0.8;
          targetZoom = 1.004;
        } else if (appState === "thinking") {
          // Noticeable contemplative head tilt & gentle thinking sway
          targetTilt = -0.014 + Math.sin(t * 0.6) * 0.003;
          targetBob = -1.0 + Math.sin(t * 0.8) * 0.8;
          targetZoom = 1.008;
        } else if (appState === "speaking") {
          targetTilt = Math.sin(t * 0.65) * 0.004 + animVoiceAmp * 0.002;
          targetBob = Math.sin(t * 1.0) * (0.8 + animVoiceAmp * 0.9);
          targetZoom = 1.004 + animVoiceAmp * 0.003;
        }

        headTilt = lerp(headTilt, targetTilt, Math.min(1, dt * 4.2));
        headBob = lerp(headBob, targetBob, Math.min(1, dt * 4.5));
        focusZoom = lerp(focusZoom, targetZoom, Math.min(1, dt * 3.2));

        // 4. Warm studio backdrop
        const w = window.innerWidth;
        const h = window.innerHeight;
        drawDigitalClassroom(w, h, t, animVoiceAmp);

        const cx = w * 0.5;
        const cy = h * 0.40;
        const auraR = Math.min(w, h) * 0.62;
        const bgSpot = ctx.createRadialGradient(cx, cy, 24, cx, cy, auraR);
        bgSpot.addColorStop(0, "rgba(188, 158, 128, 0.045)");
        bgSpot.addColorStop(0.55, "rgba(113, 128, 141, 0.025)");
        bgSpot.addColorStop(1, "rgba(3, 10, 16, 0)");
        ctx.fillStyle = bgSpot;
        ctx.fillRect(0, 0, w, h);

        // 5. Render Photorealistic VYRON Portrait + Blink + Tear-Free Lip-Sync
        if (portraitLoaded) {
          const aspect = portraitImg.naturalWidth / portraitImg.naturalHeight;
          // A closer webcam-style crop makes the teacher the clear focal point.
          const ph = h * 1.22;
          const pw = ph * aspect;
          const px = (w - pw) * 0.5;
          const py = h - ph + headBob;

          ctx.save();
          ctx.translate(cx, h * 0.90);
          ctx.rotate(headTilt);
          ctx.scale(
            focusZoom * (1 + Math.sin(t * 0.55) * 0.0008),
            focusZoom * (1 + Math.sin(t * 0.55) * 0.001)
          );
          ctx.translate(-cx, -h * 0.90);

          ctx.drawImage(portraitImg, px, py, pw, ph);
          drawThinkingEyeGaze(px, py, pw, ph, thinkingBlend);
          drawPhotographicEyeBlink(px, py, pw, ph, blinkAmt);
          drawBakedMouth(px, py, pw, ph, animMouthVal, animMouthRound);

          // Blend the portrait softly into the studio background.
          const edgeMaskTop = ctx.createLinearGradient(0, py, 0, py + ph * 0.08);
          edgeMaskTop.addColorStop(0, "rgba(17, 23, 29, 0.72)");
          edgeMaskTop.addColorStop(1, "rgba(17, 23, 29, 0)");
          ctx.fillStyle = edgeMaskTop;
          ctx.fillRect(px - 6, py - 6, pw + 12, ph * 0.09);

          const edgeMaskL = ctx.createLinearGradient(px, 0, px + pw * 0.22, 0);
          edgeMaskL.addColorStop(0, "rgba(17, 23, 29, 0.72)");
          edgeMaskL.addColorStop(1, "rgba(17, 23, 29, 0)");
          ctx.fillStyle = edgeMaskL;
          ctx.fillRect(px - 6, py - 6, pw * 0.23, ph + 12);

          const edgeMaskR = ctx.createLinearGradient(px + pw, 0, px + pw * 0.78, 0);
          edgeMaskR.addColorStop(0, "rgba(17, 23, 29, 0.72)");
          edgeMaskR.addColorStop(1, "rgba(17, 23, 29, 0)");
          ctx.fillStyle = edgeMaskR;
          ctx.fillRect(px + pw * 0.77, py - 6, pw * 0.24, ph + 12);

          ctx.restore();
        }

        // Leave the portrait area free of floating effects for a camera-like look.

        // Subtle live voice spectrum bars centered cleanly above subtitle dock
        if (appState === "speaking" && freqData) {
          const barCount = 24;
          const barW = 4;
          const gap = 5;
          const totalW = barCount * (barW + gap) - gap;
          const bx0 = (w - totalW) * 0.5;
          const by = h - 188;
          ctx.save();
          for (let i = 0; i < barCount; i++) {
            const distFromCenter = Math.abs(i - (barCount - 1) * 0.5) / (barCount * 0.5);
            const binIdx = 2 + Math.floor(distFromCenter * 22);
            const val = (freqData[binIdx] || 0) / 255;
            const bh = 4 + val * 26 * (1 - distFromCenter * 0.45);
            ctx.fillStyle = `rgba(125, 211, 252, ${0.35 + val * 0.55})`;
            ctx.beginPath();
            ctx.roundRect(bx0 + i * (barW + gap), by - bh * 0.5, barW, bh, 2);
            ctx.fill();
          }
          ctx.restore();
        }

        // Bottom gradient fade for crisp subtitle legibility
        const bottomFade = ctx.createLinearGradient(0, h * 0.72, 0, h);
        bottomFade.addColorStop(0, "rgba(3, 10, 16, 0)");
        bottomFade.addColorStop(1, "rgba(3, 10, 16, 0.90)");
        ctx.fillStyle = bottomFade;
        ctx.fillRect(0, h * 0.72, w, h * 0.28);

        requestAnimationFrame(renderFrame);
      }

      requestAnimationFrame(renderFrame);
    })();
  </script>
</body>
</html>
"""
