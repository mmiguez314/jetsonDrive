import asyncio
import html
import json
import math
import os
from collections import defaultdict
from contextlib import suppress

from fastapi import FastAPI
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

try:
    import zmq
    import zmq.asyncio
except Exception:  # pragma: no cover - fallback when pyzmq is not installed.
    zmq = None


DEFAULT_WS_URL = os.environ.get("AGAR_WS_URL", "ws://192.168.0.55:8081/ws")
DEFAULT_CAM_WS_URL = os.environ.get("AGAR_CAM_WS_URL", "__AUTO__")
ZMQ_ENDPOINT = os.environ.get("AGAR_ZMQ_ENDPOINT", "tcp://127.0.0.1:5556")
ZMQ_TOPIC = os.environ.get("AGAR_ZMQ_TOPIC", "SENSOR")
try:
    CAMERA_FIDUCIAL_ID = int(os.environ.get("AGAR_CAMERA_TAG_ID", "1810"))
except ValueError:
    CAMERA_FIDUCIAL_ID = 1810

app = FastAPI(
    title="DriveAgarFiducial",
    description="Panel para mover Agar y visualizar la cámara filtrada por fiducial.",
)


HTML_TEMPLATE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>DriveAgar Fiducial · Control + Cámara</title>
  <style>
    :root {
      --ink: #0d1117;
      --panel: #111827;
      --accent: #1ec8c8;
      --accent-2: #ff9a62;
      --muted: #9fb0c9;
      --text: #e8edf5;
      --border: rgba(255, 255, 255, 0.1);
      --bg: radial-gradient(1200px 700px at 18% 0%, rgba(30,200,200,0.18), transparent),
            radial-gradient(900px 500px at 90% 10%, rgba(255,154,98,0.14), transparent),
            #05070f;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Space Grotesk", "Fira Sans", "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
    }
    header {
      padding: 20px;
      border-bottom: 1px solid var(--border);
      background: rgba(8,11,20,0.7);
      backdrop-filter: blur(12px);
      position: sticky;
      top: 0;
      z-index: 10;
    }
    h1 { margin: 0; font-size: 22px; letter-spacing: -0.3px; }
    .sub { margin-top: 6px; color: var(--muted); font-size: 13px; }
    main {
      padding: 18px;
      max-width: 1200px;
      margin: 0 auto 28px;
    }
    .layout {
      display: grid;
      grid-template-columns: 1fr;
      gap: 16px;
    }
    .column {
      display: grid;
      gap: 16px;
      align-content: start;
    }
    @media (min-width: 980px) {
      .layout {
        grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr);
      }
    }
    .panel {
      background: linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0.01));
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 16px;
      box-shadow: 0 12px 35px rgba(0,0,0,0.35);
    }
    .panel h2 { margin: 0 0 8px 0; font-size: 16px; }
    .panel p { margin: 0 0 12px 0; color: var(--muted); font-size: 13px; line-height: 1.4; }
    label { font-size: 13px; color: var(--muted); }
    input, select {
      background: #0c1220;
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 10px;
      padding: 10px 12px;
      width: 100%;
      outline: none;
      font-size: 14px;
    }
    input:focus, select:focus { border-color: rgba(30,200,200,0.5); }
    button {
      border: 1px solid var(--border);
      background: rgba(30,200,200,0.12);
      color: var(--text);
      border-radius: 10px;
      padding: 10px 12px;
      cursor: pointer;
      font-weight: 600;
      letter-spacing: 0.1px;
      transition: transform 0.05s ease, border-color 0.15s ease, background 0.15s ease;
    }
    button:hover { border-color: rgba(30,200,200,0.45); background: rgba(30,200,200,0.18); }
    button:active { transform: translateY(1px); }
    button.alt { background: rgba(255,154,98,0.12); border-color: rgba(255,154,98,0.4); }
    button.alt:hover { background: rgba(255,154,98,0.18); border-color: rgba(255,154,98,0.6); }
    .grid {
      display: grid;
      grid-template-columns: 1fr;
      gap: 14px;
    }
    @media (min-width: 900px) {
      .grid.two { grid-template-columns: 1.1fr 1fr; }
    }
    .row { display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); align-items: end; }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; }
    .chip {
      border: 1px solid var(--border);
      background: rgba(255,255,255,0.04);
      padding: 8px 10px;
      border-radius: 10px;
      font-size: 13px;
      color: var(--muted);
      display: inline-flex; align-items: center; gap: 6px;
    }
    .radio-group { display: flex; gap: 12px; flex-wrap: wrap; }
    .radio { display: inline-flex; align-items: center; gap: 8px; padding: 8px 10px; border-radius: 12px; border: 1px solid var(--border); background: rgba(255,255,255,0.03); cursor: pointer; }
    .radio input { width: 16px; height: 16px; margin: 0; }
    .preset-buttons { display: flex; flex-wrap: wrap; gap: 10px; }
    .pill { display: inline-flex; align-items: center; gap: 8px; border: 1px solid var(--border); border-radius: 999px; padding: 8px 12px; font-size: 13px; color: var(--muted); }
    .dot { width: 12px; height: 12px; border-radius: 999px; background: #c05621; box-shadow: 0 0 0 6px rgba(192,86,33,0.08); }
    .dot.ok { background: #2bd891; box-shadow: 0 0 0 6px rgba(43,216,145,0.12); }
    .log {
      background: #050812;
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 12px;
      max-height: 320px;
      overflow: auto;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
      font-size: 12px;
      line-height: 1.4;
    }
    .log-entry { padding: 10px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.04); background: rgba(255,255,255,0.02); margin-bottom: 8px; }
    .log-entry.send { border-color: rgba(30,200,200,0.3); background: rgba(30,200,200,0.05); }
    .log-entry.recv { border-color: rgba(255,154,98,0.3); background: rgba(255,154,98,0.05); }
    .log-entry .meta { display: flex; justify-content: space-between; gap: 10px; margin-bottom: 6px; font-size: 11px; color: var(--muted); }
    .log-entry pre { margin: 0; white-space: pre-wrap; word-break: break-word; }
    .badge { display: inline-flex; align-items: center; gap: 6px; padding: 6px 10px; border-radius: 10px; background: rgba(255,255,255,0.08); font-size: 12px; }
    .metrics {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
      gap: 10px;
    }
    .metric {
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 12px;
      background: rgba(255,255,255,0.03);
    }
    .metric .label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.4px; }
    .metric .value { font-size: 16px; margin-top: 4px; }
    .stats-table {
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 12px;
      background: rgba(255,255,255,0.02);
    }
    .stats-row {
      display: grid;
      grid-template-columns: 1fr repeat(4, minmax(70px, 1fr));
      gap: 8px;
      padding: 6px 0;
      border-bottom: 1px solid rgba(255,255,255,0.05);
      font-size: 12px;
    }
    .stats-row:last-child { border-bottom: none; }
    .stats-head {
      text-transform: uppercase;
      color: var(--muted);
      font-size: 11px;
      letter-spacing: 0.3px;
    }
    .stats-label { font-weight: 600; }
    .screen-nav {
      margin-top: 12px;
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
    }
    .screen-nav button {
      background: rgba(255,255,255,0.06);
      border-color: rgba(255,255,255,0.2);
    }
    .screen-nav button.active-screen {
      background: rgba(30,200,200,0.25);
      border-color: rgba(30,200,200,0.55);
    }
    .hidden-screen { display: none !important; }
    .layout.single-screen { grid-template-columns: 1fr !important; }
  </style>
</head>
<body>
  <header>
    <h1>DriveAgar Fiducial · Control + Cámara filtrada</h1>
    <div class="sub">Panel con dos pantallas: control de ruedas y vista dedicada de fiduciales.</div>
    <div class="screen-nav">
      <button id="controlScreenBtn" class="active-screen" type="button">Pantalla control</button>
      <button id="fiducialScreenBtn" type="button">Pantalla fiduciales</button>
    </div>
  </header>
  <main>
    <div class="layout single-screen" id="mainLayout">
      <div class="column" id="motorColumn">
        <section class="panel">
          <h2>Conexión WebSocket (motores)</h2>
          <p>Introduce la URL de WebSocket del gateway (ej: ws://IP:PUERTO/ws) y conecta. El visor inferior irá mostrando cada mensaje enviado y recibido.</p>
          <div class="grid two">
            <div>
              <label for="wsUrl">URL del WebSocket</label>
              <input id="wsUrl" type="text" value="__DEFAULT_WS__" />
            </div>
            <div class="row">
              <button id="connectBtn">Conectar</button>
              <button class="alt" id="disconnectBtn">Desconectar</button>
            </div>
          </div>
          <div class="chips" style="margin-top: 12px;">
            <div class="pill"><span id="statusDot" class="dot"></span> <span id="statusLabel">Desconectado</span></div>
            <div class="pill">Último mensaje: <span id="lastTs">—</span></div>
          </div>
        </section>

        <section class="panel">
          <h2>Movimiento de ruedas</h2>
          <p>Selecciona qué ruedas mover y usa los presets de pasos. Los valores positivos avanzan; los negativos retroceden. Se envía el endpoint <code>/wheels/move</code> del WebSocket.</p>
          <div class="grid two">
            <div class="row">
              <div>
                <label for="speed">Velocidad (opcional)</label>
                <input id="speed" type="number" value="50000" min="0" step="1" />
              </div>
              <div>
                <label for="customSteps">Pasos personalizados (+/-)</label>
                <input id="customSteps" type="number" placeholder="Ej: 250 o -250" />
              </div>
              <button id="sendCustom">Enviar pasos personalizados</button>
            </div>
            <div>
              <label>Destino</label>
              <div class="radio-group" id="targetGroup">
                <label class="radio"><input type="radio" name="target" value="both" checked /> Ambas ruedas</label>
                <label class="radio"><input type="radio" name="target" value="left" /> Solo izquierda</label>
                <label class="radio"><input type="radio" name="target" value="right" /> Solo derecha</label>
              </div>
            </div>
          </div>
          <div style="margin-top: 14px;">
            <div class="chips" style="margin-bottom: 10px;"><span class="badge">Presets rápidos</span><span class="sub" style="margin:0;">Haz clic para enviar al instante.</span></div>
            <div class="preset-buttons" id="presetButtons"></div>
          </div>
          <div style="margin-top: 16px;">
            <div class="chips" style="margin-bottom: 10px;"><span class="badge">Giros en sitio</span><span class="sub" style="margin:0;">Ruedas en sentidos opuestos.</span></div>
            <div class="row">
              <div>
                <label>Giro izquierda</label>
                <div class="preset-buttons" id="turnLeftButtons"></div>
              </div>
              <div>
                <label>Giro derecha</label>
                <div class="preset-buttons" id="turnRightButtons"></div>
              </div>
            </div>
          </div>
        </section>

        <section class="panel">
          <h2>Visor de mensajes (motores)</h2>
          <div style="display:flex; gap:10px; margin-bottom:10px; flex-wrap: wrap;">
            <button class="alt" id="clearLog">Limpiar visor</button>
            <button id="downloadMotorLog">Descargar log (motores)</button>
          </div>
          <div class="chips" style="margin:0 0 10px 0;">
            <div class="pill">Total mensajes guardados: <span id="motorCount">0</span></div>
          </div>
          <div class="log" id="log"></div>
        </section>
      </div>

      <div class="column hidden-screen" id="fiducialColumn">
        <section class="panel">
          <h2>Fiducial en cámara</h2>
          <p>Pantalla dedicada de fiduciales. La visualización se mantiene estable y solo se refresca cada 3 segundos para facilitar la lectura.</p>
          <div class="grid">
            <div>
              <label for="fiducialId">Fiducial ID</label>
              <input id="fiducialId" type="number" min="0" step="1" value="__FID__" />
            </div>
            <div class="row">
              <div>
                <label for="camSource">Fuente</label>
                <select id="camSource" disabled>
                  <option value="fiducial" selected>Fiducial (camera/position)</option>
                </select>
              </div>
              <div>
                <label for="camWorld">World name</label>
                <input id="camWorld" type="text" value="world_mcp_1" disabled />
              </div>
            </div>
            <div>
              <label for="camWsUrl">URL websocket cámaras (proxy)</label>
              <input id="camWsUrl" type="text" value="__DEFAULT_CAM_WS__" readonly />
            </div>
            <div class="row">
              <button id="camConnectBtn">Conectar cámaras</button>
              <button class="alt" id="camDisconnectBtn">Desconectar cámaras</button>
            </div>
          </div>
          <div class="chips" style="margin:12px 0 10px 0;">
            <div class="pill"><span id="camStatusDot" class="dot"></span> <span id="camStatusLabel">Desconectado</span></div>
            <div class="pill">Último mensaje: <span id="camLastTs">—</span></div>
            <div class="pill">Total mensajes: <span id="camCount">0</span></div>
            <div class="pill">Refresco visible: 3s</div>
          </div>
          <div class="chips" style="margin: 0 0 10px 0;">
            <div class="chip">Fuente activa: <span id="camSourceLabel">fiducial</span></div>
            <div class="chip">World: <span id="camWorldLabel">world_mcp_1</span></div>
          </div>
          <div class="metrics" style="margin-bottom: 14px;">
            <div class="metric"><div class="label">X</div><div class="value" id="camX">—</div></div>
            <div class="metric"><div class="label">Y</div><div class="value" id="camY">—</div></div>
            <div class="metric"><div class="label">Z</div><div class="value" id="camZ">—</div></div>
            <div class="metric"><div class="label">Rx</div><div class="value" id="camRx">—</div></div>
            <div class="metric"><div class="label">Ry</div><div class="value" id="camRy">—</div></div>
            <div class="metric"><div class="label">Rz</div><div class="value" id="camRz">—</div></div>
          </div>
          <div class="stats-table" style="margin-bottom: 14px;">
            <div class="stats-row stats-head">
              <div>Indicador</div>
              <div>Δ</div>
              <div>Máx</div>
              <div>Mín</div>
              <div>Media</div>
            </div>
            <div class="stats-row">
              <div class="stats-label">X</div>
              <div id="statXDelta">—</div>
              <div id="statXMax">—</div>
              <div id="statXMin">—</div>
              <div id="statXMean">—</div>
            </div>
            <div class="stats-row">
              <div class="stats-label">Y</div>
              <div id="statYDelta">—</div>
              <div id="statYMax">—</div>
              <div id="statYMin">—</div>
              <div id="statYMean">—</div>
            </div>
            <div class="stats-row">
              <div class="stats-label">Z</div>
              <div id="statZDelta">—</div>
              <div id="statZMax">—</div>
              <div id="statZMin">—</div>
              <div id="statZMean">—</div>
            </div>
            <div class="stats-row">
              <div class="stats-label">Rx</div>
              <div id="statRxDelta">—</div>
              <div id="statRxMax">—</div>
              <div id="statRxMin">—</div>
              <div id="statRxMean">—</div>
            </div>
            <div class="stats-row">
              <div class="stats-label">Ry</div>
              <div id="statRyDelta">—</div>
              <div id="statRyMax">—</div>
              <div id="statRyMin">—</div>
              <div id="statRyMean">—</div>
            </div>
            <div class="stats-row">
              <div class="stats-label">Rz</div>
              <div id="statRzDelta">—</div>
              <div id="statRzMax">—</div>
              <div id="statRzMin">—</div>
              <div id="statRzMean">—</div>
            </div>
          </div>
          <div class="chips" style="margin: 0 0 14px 0;">
            <div class="chip">Muestras 5s: <span id="statSampleCount">0</span></div>
            <div class="chip">Tag IDs 5s: <span id="statTagIds">—</span></div>
          </div>
          <div style="display:flex; gap:10px; margin-bottom:10px; flex-wrap: wrap;">
            <button id="downloadCamLog">Descargar log (cámaras)</button>
            <button id="pauseCamBtn">Pausar 5s</button>
            <button class="alt" id="clearCamLog">Limpiar visor</button>
          </div>
          <div class="log" id="camLog"></div>
        </section>
      </div>
    </div>
  </main>

  <script>
    const PRESETS = [-10000, -1000, -100, -10, 10, 100, 1000, 10000];
    const TURN_PRESETS = [10, 100, 1000, 5000];
    const wsUrlInput = document.getElementById("wsUrl");
    const statusDot = document.getElementById("statusDot");
    const statusLabel = document.getElementById("statusLabel");
    const lastTs = document.getElementById("lastTs");
    const logBox = document.getElementById("log");
    const presetButtons = document.getElementById("presetButtons");
    const speedInput = document.getElementById("speed");
    const customStepsInput = document.getElementById("customSteps");
    const targetGroup = document.getElementById("targetGroup");
    const mainLayout = document.getElementById("mainLayout");
    const motorColumn = document.getElementById("motorColumn");
    const fiducialColumn = document.getElementById("fiducialColumn");
    const controlScreenBtn = document.getElementById("controlScreenBtn");
    const fiducialScreenBtn = document.getElementById("fiducialScreenBtn");
    // Cámaras
    const fidInput = document.getElementById("fiducialId");
    const camWsUrlInput = document.getElementById("camWsUrl");
    const camStatusDot = document.getElementById("camStatusDot");
    const camStatusLabel = document.getElementById("camStatusLabel");
    const camLastTs = document.getElementById("camLastTs");
    const camLog = document.getElementById("camLog");
    const camSourceSelect = document.getElementById("camSource");
    const camWorldInput = document.getElementById("camWorld");
    const camSourceLabel = document.getElementById("camSourceLabel");
    const camWorldLabel = document.getElementById("camWorldLabel");
    const pauseCamBtn = document.getElementById("pauseCamBtn");
    const motorCount = document.getElementById("motorCount");
    const camCount = document.getElementById("camCount");
    const camX = document.getElementById("camX");
    const camY = document.getElementById("camY");
    const camZ = document.getElementById("camZ");
    const camRx = document.getElementById("camRx");
    const camRy = document.getElementById("camRy");
    const camRz = document.getElementById("camRz");
    const statXDelta = document.getElementById("statXDelta");
    const statXMax = document.getElementById("statXMax");
    const statXMin = document.getElementById("statXMin");
    const statXMean = document.getElementById("statXMean");
    const statYDelta = document.getElementById("statYDelta");
    const statYMax = document.getElementById("statYMax");
    const statYMin = document.getElementById("statYMin");
    const statYMean = document.getElementById("statYMean");
    const statZDelta = document.getElementById("statZDelta");
    const statZMax = document.getElementById("statZMax");
    const statZMin = document.getElementById("statZMin");
    const statZMean = document.getElementById("statZMean");
    const statRxDelta = document.getElementById("statRxDelta");
    const statRxMax = document.getElementById("statRxMax");
    const statRxMin = document.getElementById("statRxMin");
    const statRxMean = document.getElementById("statRxMean");
    const statRyDelta = document.getElementById("statRyDelta");
    const statRyMax = document.getElementById("statRyMax");
    const statRyMin = document.getElementById("statRyMin");
    const statRyMean = document.getElementById("statRyMean");
    const statRzDelta = document.getElementById("statRzDelta");
    const statRzMax = document.getElementById("statRzMax");
    const statRzMin = document.getElementById("statRzMin");
    const statRzMean = document.getElementById("statRzMean");
    const statSampleCount = document.getElementById("statSampleCount");
    const statTagIds = document.getElementById("statTagIds");

    let socket = null;
    let camSocket = null;
    const motorLogData = [];
    const camLogData = [];
    const camUrlTemplate = camWsUrlInput.value;
    let pauseUntil = 0;
    let pauseTimer = null;
    let latestPose = null;
    let pendingPose = null;
    let latestCamTs = "—";
    let latestCamCount = 0;
    let lastStatsUpdate = 0;
    const FIDUCIAL_REFRESH_MS = 3000;
    const CAM_STATS_WINDOW_MS = 5000;
    const camSamples = [];

    function nowIso() { return new Date().toISOString(); }

    function setStatus(text, ok) {
      statusLabel.textContent = text;
      statusDot.className = ok ? "dot ok" : "dot";
    }

    function escapeHtml(str) {
      return str.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    }

    function addLog(kind, payload) {
      const entry = document.createElement("div");
      entry.className = `log-entry ${kind}`;
      const ts = nowIso();
      const label = kind === "send" ? "ENVIADO" : "RECIBIDO";
      const data = typeof payload === "string" ? payload : JSON.stringify(payload, null, 2);
      entry.innerHTML = `
        <div class="meta"><span class="badge">${label}</span><span>${ts}</span></div>
        <pre>${escapeHtml(data)}</pre>
      `;
      logBox.appendChild(entry);
      logBox.scrollTop = logBox.scrollHeight;
      lastTs.textContent = ts;
      motorLogData.push({ ts, kind, payload });
      motorCount.textContent = motorLogData.length;
    }

    function selectedTarget() {
      const checked = targetGroup.querySelector("input[name='target']:checked");
      return checked ? checked.value : "both";
    }

    function buildPresetButtons() {
      PRESETS.forEach((value) => {
        const btn = document.createElement("button");
        btn.textContent = value > 0 ? `+${value}` : `${value}`;
        btn.addEventListener("click", () => sendMove(value));
        presetButtons.appendChild(btn);
      });
    }

    function buildTurnButtons() {
      const leftWrap = document.getElementById("turnLeftButtons");
      const rightWrap = document.getElementById("turnRightButtons");
      TURN_PRESETS.forEach((value) => {
        const lBtn = document.createElement("button");
        lBtn.textContent = `↺ ${value}`;
        lBtn.addEventListener("click", () => sendTurn("left", value));
        leftWrap.appendChild(lBtn);

        const rBtn = document.createElement("button");
        rBtn.textContent = `↻ ${value}`;
        rBtn.addEventListener("click", () => sendTurn("right", value));
        rightWrap.appendChild(rBtn);
      });
    }

    function setActiveScreen(screen) {
      const showFiducials = screen === "fiduciales";
      motorColumn.classList.toggle("hidden-screen", showFiducials);
      fiducialColumn.classList.toggle("hidden-screen", !showFiducials);
      mainLayout.classList.add("single-screen");
      controlScreenBtn.classList.toggle("active-screen", !showFiducials);
      fiducialScreenBtn.classList.toggle("active-screen", showFiducials);
    }

    function connectWs() {
      const url = wsUrlInput.value.trim();
      if (!url) {
        alert("Introduce una URL de WebSocket");
        return;
      }
      if (socket) {
        socket.close();
      }
      socket = new WebSocket(url);
      socket.onopen = () => {
        setStatus("Conectado", true);
        addLog("recv", { event: "open", url });
      };
      socket.onclose = (ev) => {
        setStatus("Desconectado", false);
        addLog("recv", { event: "close", code: ev.code, reason: ev.reason, wasClean: ev.wasClean });
      };
      socket.onerror = (ev) => {
        setStatus("Error de conexión", false);
        addLog("recv", { event: "error", message: ev?.message, type: ev?.type });
        console.error("WebSocket error", ev);
      };
      socket.onmessage = (ev) => {
        let content = ev.data;
        try { content = JSON.parse(ev.data); } catch (_) {}
        addLog("recv", content);
      };
    }

    function disconnectWs() {
      if (socket) {
        socket.close();
        socket = null;
      }
      setStatus("Desconectado", false);
    }

    function sendMove(steps) {
      if (!socket || socket.readyState !== WebSocket.OPEN) {
        alert("WebSocket no está conectado");
        return;
      }
      const target = selectedTarget();
      const speed = Number(speedInput.value);
      const payload = { endpoint: "/wheels/move", parameters: {} };
      if (target === "both") {
        payload.parameters.steps_left_wheel = steps;
        payload.parameters.steps_right_wheel = steps;
      } else if (target === "left") {
        payload.parameters.steps_left_wheel = steps;
      } else {
        payload.parameters.steps_right_wheel = steps;
      }
      if (Number.isFinite(speed) && speed > 0) {
        payload.parameters.speed = speed;
      }
      addLog("send", payload);
      socket.send(JSON.stringify(payload));
    }

    function sendTurn(direction, steps) {
      if (!socket || socket.readyState !== WebSocket.OPEN) {
        alert("WebSocket no está conectado");
        return;
      }
      const speed = Number(speedInput.value);
      const payload = { endpoint: "/wheels/move", parameters: {} };
      if (direction === "left") {
        payload.parameters.steps_left_wheel = -steps;
        payload.parameters.steps_right_wheel = steps;
      } else {
        payload.parameters.steps_left_wheel = steps;
        payload.parameters.steps_right_wheel = -steps;
      }
      if (Number.isFinite(speed) && speed > 0) {
        payload.parameters.speed = speed;
      }
      addLog("send", payload);
      socket.send(JSON.stringify(payload));
    }

    // ============= Cámaras =============
    function setCamStatus(text, ok) {
      camStatusLabel.textContent = text;
      camStatusDot.className = ok ? "dot ok" : "dot";
    }

    function buildCamWsUrl(fid) {
      const trimmed = camUrlTemplate.trim();
      if (!trimmed || trimmed === "__AUTO__") {
        const wsScheme = location.protocol === "https:" ? "wss" : "ws";
        return `${wsScheme}://${location.host}/ws/cameras/${fid}`;
      }
      if (trimmed.includes("{fid}")) {
        return trimmed.replace("{fid}", fid);
      }
      if (trimmed.endsWith("/ws/cameras")) {
        return `${trimmed}/${fid}`;
      }
      if (trimmed.match(/\\/ws\\/cameras\\/\\d+$/)) {
        return trimmed.replace(/\\/ws\\/cameras\\/\\d+$/, `/ws/cameras/${fid}`);
      }
      return trimmed;
    }

    function updateCamWsUrl() {
      const fid = Number(fidInput.value) || 0;
      camWsUrlInput.value = buildCamWsUrl(fid);
    }

    function updateSourceUI() {
      camSourceSelect.value = "fiducial";
      camWorldInput.disabled = true;
      camSourceLabel.textContent = "fiducial";
      camWorldLabel.textContent = camWorldInput.value.trim() || "—";
    }

    function addCamLog(kind, payload) {
      const entry = document.createElement("div");
      entry.className = `log-entry ${kind}`;
      const ts = nowIso();
      const label = kind === "send" ? "ENVIADO" : "RECIBIDO";
      const data = typeof payload === "string" ? payload : JSON.stringify(payload, null, 2);
      entry.innerHTML = `
        <div class="meta"><span class="badge">${label}</span><span>${ts}</span></div>
        <pre>${escapeHtml(data)}</pre>
      `;
      camLog.appendChild(entry);
      camLog.scrollTop = camLog.scrollHeight;
      latestCamTs = ts;
      camLogData.push({ ts, kind, payload });
      latestCamCount = camLogData.length;
    }

    function addCamPoseLog(pose, rawPayload) {
      const entry = document.createElement("div");
      entry.className = "log-entry recv";
      const ts = nowIso();
      entry.innerHTML = `
        <div class="meta"><span class="badge">POSE</span><span>${ts}</span></div>
        <pre>X=${formatNum(pose.x)} Y=${formatNum(pose.y)} Z=${formatNum(pose.z)} Rx=${formatNum(pose.rx)} Ry=${formatNum(pose.ry)} Rz=${formatNum(pose.rz)}</pre>
      `;
      camLog.appendChild(entry);
      camLog.scrollTop = camLog.scrollHeight;
      latestCamTs = ts;
      camLogData.push({ ts, kind: "pose", payload: rawPayload });
      latestCamCount = camLogData.length;
    }

    function formatNum(value) {
      if (typeof value !== "number" || Number.isNaN(value)) return "—";
      return value.toFixed(3);
    }

    function updateCamMetrics(data) {
      camX.textContent = formatNum(data.x);
      camY.textContent = formatNum(data.y);
      camZ.textContent = formatNum(data.z);
      camRx.textContent = formatNum(data.rx);
      camRy.textContent = formatNum(data.ry);
      camRz.textContent = formatNum(data.rz);
    }

    function isCamPaused() {
      return Date.now() < pauseUntil;
    }

    function refreshCamDisplay(force = false) {
      if (isCamPaused() && !force) return;
      if (pendingPose) {
        latestPose = pendingPose;
        pendingPose = null;
      }
      camLastTs.textContent = latestCamTs;
      camCount.textContent = String(latestCamCount);
      if (latestPose) updateCamMetrics(latestPose);
      updateStats(force);
    }

    function addCamSample(pose) {
      if (!pose) return;
      const fid = Number(fidInput.value);
      if (Number.isFinite(fid) && pose.tagId !== null && pose.tagId !== fid) {
        return;
      }
      const now = Date.now();
      camSamples.push({ ts: now, pose });
      const cutoff = now - CAM_STATS_WINDOW_MS;
      while (camSamples.length && camSamples[0].ts < cutoff) {
        camSamples.shift();
      }
    }

    function resetStatsDisplay() {
      const targets = [
        statXDelta, statXMax, statXMin, statXMean,
        statYDelta, statYMax, statYMin, statYMean,
        statZDelta, statZMax, statZMin, statZMean,
        statRxDelta, statRxMax, statRxMin, statRxMean,
        statRyDelta, statRyMax, statRyMin, statRyMean,
        statRzDelta, statRzMax, statRzMin, statRzMean,
      ];
      targets.forEach((el) => { if (el) el.textContent = "—"; });
      if (statSampleCount) statSampleCount.textContent = "0";
      if (statTagIds) statTagIds.textContent = "—";
    }

    function updateStats(force = false) {
      if (isCamPaused() && !force) return;
      const now = Date.now();
      if (!force && now - lastStatsUpdate < FIDUCIAL_REFRESH_MS) return;
      lastStatsUpdate = now;
      const cutoff = now - CAM_STATS_WINDOW_MS;
      const fid = Number(fidInput.value);
      const recent = camSamples.filter((s) => s.ts >= cutoff && (!Number.isFinite(fid) || s.pose?.tagId === null || s.pose?.tagId === fid));
      if (statSampleCount) statSampleCount.textContent = String(recent.length);
      if (statTagIds) {
        const tags = Array.from(new Set(recent.map((s) => s.pose?.tagId).filter((v) => v !== null)));
        statTagIds.textContent = tags.length ? tags.join(", ") : "—";
      }
      const keys = [
        { key: "x", delta: statXDelta, max: statXMax, min: statXMin, mean: statXMean },
        { key: "y", delta: statYDelta, max: statYMax, min: statYMin, mean: statYMean },
        { key: "z", delta: statZDelta, max: statZMax, min: statZMin, mean: statZMean },
        { key: "rx", delta: statRxDelta, max: statRxMax, min: statRxMin, mean: statRxMean },
        { key: "ry", delta: statRyDelta, max: statRyMax, min: statRyMin, mean: statRyMean },
        { key: "rz", delta: statRzDelta, max: statRzMax, min: statRzMin, mean: statRzMean },
      ];
      if (!recent.length) {
        resetStatsDisplay();
        return;
      }
      keys.forEach((cfg) => {
        const values = recent.map((s) => s.pose?.[cfg.key]).filter((v) => Number.isFinite(v));
        if (!values.length) {
          cfg.delta.textContent = "—";
          cfg.max.textContent = "—";
          cfg.min.textContent = "—";
          cfg.mean.textContent = "—";
          return;
        }
        const maxVal = Math.max(...values);
        const minVal = Math.min(...values);
        const meanVal = values.reduce((sum, v) => sum + v, 0) / values.length;
        cfg.delta.textContent = formatNum(maxVal - minVal);
        cfg.max.textContent = formatNum(maxVal);
        cfg.min.textContent = formatNum(minVal);
        cfg.mean.textContent = formatNum(meanVal);
      });
    }

    function pauseCamDisplay() {
      pauseUntil = Date.now() + 5000;
      pauseCamBtn.textContent = "Pausado 5s";
      pauseCamBtn.disabled = true;
      if (pauseTimer) {
        clearTimeout(pauseTimer);
      }
      pauseTimer = setTimeout(() => {
        pauseUntil = 0;
        pauseCamBtn.textContent = "Pausar 5s";
        pauseCamBtn.disabled = false;
        refreshCamDisplay(true);
      }, 5000);
    }

    function extractTagId(msg) {
      if (!msg || typeof msg !== "object") return null;
      if (typeof msg.tag_id === "number") return msg.tag_id;
      if (typeof msg.fiducial_id === "number") return msg.fiducial_id;
      if (typeof msg.id === "number") return msg.id;
      if (msg.fiducial && typeof msg.fiducial === "object" && typeof msg.fiducial.id === "number") {
        return msg.fiducial.id;
      }
      return null;
    }

    function extractPose(msg, fiducialId) {
      if (!msg || typeof msg !== "object") return null;
      if (Array.isArray(msg)) {
        for (const item of msg) {
          const pose = extractPose(item, fiducialId);
          if (pose) return pose;
        }
        return null;
      }
      const payload = msg.payload && typeof msg.payload === "object" ? msg.payload : msg;
      const tagId = extractTagId(payload);
      const topic = typeof payload.topic === "string"
        ? payload.topic
        : (typeof msg.topic === "string" ? msg.topic : null);
      const hasFid = payload.fiducial && typeof payload.fiducial === "object";
      const topicOk = typeof topic === "string" && topic.startsWith("camera/position/");
      if (!hasFid && !topicOk) {
        return null;
      }
      const topicMatches = typeof topic === "string" && topic.endsWith(`/${fiducialId}`);
      if (Number.isFinite(fiducialId)) {
        if (tagId === null && !topicMatches) {
          return null;
        }
        if (tagId !== null && tagId !== fiducialId) {
          return null;
        }
      }
      const fid = payload.fiducial && typeof payload.fiducial === "object" ? payload.fiducial : payload;
      const pos = Array.isArray(fid.position) ? fid.position : null;
      const rot = Array.isArray(fid.rotation) ? fid.rotation : null;
      if (!pos || !rot) return null;
      const values = [pos[0], pos[1], pos[2], rot[0], rot[1], rot[2]].map(Number);
      if (values.some((v) => !Number.isFinite(v))) return null;
      return {
        x: values[0],
        y: values[1],
        z: values[2],
        rx: values[3],
        ry: values[4],
        rz: values[5],
        distance: fid.distance,
        tagId: tagId,
      };
    }

    function connectCamWs() {
      const url = camWsUrlInput.value.trim();
      if (!url) {
        alert("No hay URL para cámaras");
        return;
      }
      if (camSocket) camSocket.close();
      camSocket = new WebSocket(url);
      camSocket.onopen = () => { setCamStatus("Conectado", true); addCamLog("recv", { event: "open", url }); };
      camSocket.onclose = (ev) => { setCamStatus("Desconectado", false); addCamLog("recv", { event: "close", code: ev.code, reason: ev.reason, wasClean: ev.wasClean }); };
      camSocket.onerror = (ev) => { setCamStatus("Error de conexión", false); addCamLog("recv", { event: "error", message: ev?.message, type: ev?.type }); console.error("WS cámaras error", ev); };
      camSocket.onmessage = (ev) => {
        let content = ev.data;
        try { content = JSON.parse(ev.data); } catch (_) {}
        const fid = Number(fidInput.value);
        const pose = extractPose(content, fid);
        if (pose) {
          pendingPose = pose;
          addCamSample(pose);
          addCamPoseLog(pose, content);
        }
      };
    }

    function disconnectCamWs() {
      if (camSocket) { camSocket.close(); camSocket = null; }
      setCamStatus("Desconectado", false);
    }

    function resetCamLog() {
      camLog.innerHTML = "";
      camLogData.length = 0;
      latestCamCount = 0;
      latestCamTs = "—";
      latestPose = null;
      pendingPose = null;
      lastStatsUpdate = 0;
      camSamples.length = 0;
      camCount.textContent = "0";
      camLastTs.textContent = "—";
      camX.textContent = "—";
      camY.textContent = "—";
      camZ.textContent = "—";
      camRx.textContent = "—";
      camRy.textContent = "—";
      camRz.textContent = "—";
      resetStatsDisplay();
    }

    document.getElementById("connectBtn").addEventListener("click", connectWs);
    document.getElementById("disconnectBtn").addEventListener("click", disconnectWs);
    document.getElementById("clearLog").addEventListener("click", () => { logBox.innerHTML = ""; });
    document.getElementById("downloadMotorLog").addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(motorLogData, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `agar_motores_log_${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
    });
    document.getElementById("sendCustom").addEventListener("click", () => {
      const steps = Number(customStepsInput.value);
      if (!Number.isFinite(steps)) {
        alert("Introduce un número de pasos válido (positivo o negativo)");
        return;
      }
      sendMove(steps);
    });
    document.getElementById("camConnectBtn").addEventListener("click", connectCamWs);
    document.getElementById("camDisconnectBtn").addEventListener("click", disconnectCamWs);
    document.getElementById("downloadCamLog").addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(camLogData, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `agar_camaras_log_${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
    });
    pauseCamBtn.addEventListener("click", pauseCamDisplay);
    document.getElementById("clearCamLog").addEventListener("click", resetCamLog);
    controlScreenBtn.addEventListener("click", () => setActiveScreen("control"));
    fiducialScreenBtn.addEventListener("click", () => setActiveScreen("fiduciales"));
    fidInput.addEventListener("change", () => {
      updateCamWsUrl();
      updateSourceUI();
      resetCamLog();
      connectCamWs();
    });
    camSourceSelect.addEventListener("change", updateSourceUI);
    camWorldInput.addEventListener("change", updateSourceUI);

    buildPresetButtons();
    buildTurnButtons();
    setStatus("Desconectado", false);
    setCamStatus("Desconectado", false);
    updateCamWsUrl();
    updateSourceUI();
    setActiveScreen(new URLSearchParams(window.location.search).get("screen") === "fiduciales" ? "fiduciales" : "control");
    refreshCamDisplay(true);
    connectWs();
    connectCamWs();
    setInterval(() => refreshCamDisplay(), FIDUCIAL_REFRESH_MS);
  </script>
</body>
</html>
"""


def _parse_ws_payload(raw: str) -> dict | list | None:
    try:
        msg = json.loads(raw)
    except Exception:
        return None
    if isinstance(msg, str):
        try:
            msg = json.loads(msg)
        except Exception:
            return None
    if not isinstance(msg, (dict, list)):
        return None
    return msg


def _extract_tag_id(msg: dict) -> int | None:
    for key in ("tag_id", "fiducial_id", "marker_id", "id"):
        if key in msg:
            try:
                return int(msg[key])
            except Exception:
                continue
    fiducial = msg.get("fiducial")
    if isinstance(fiducial, dict):
        return _extract_tag_id(fiducial)
    return None


def _coerce_xyz(value) -> list[float] | None:
    if isinstance(value, (list, tuple)) and len(value) >= 3:
        try:
            xyz = [float(value[0]), float(value[1]), float(value[2])]
        except Exception:
            return None
        if all(math.isfinite(v) for v in xyz):
            return xyz
        return None
    if isinstance(value, dict):
        for keys in (("x", "y", "z"), ("X", "Y", "Z")):
            if all(k in value for k in keys):
                try:
                    xyz = [float(value[keys[0]]), float(value[keys[1]]), float(value[keys[2]])]
                except Exception:
                    return None
                if all(math.isfinite(v) for v in xyz):
                    return xyz
    return None


def _coerce_quaternion(value) -> list[float] | None:
    if isinstance(value, (list, tuple)) and len(value) >= 4:
        try:
            quat = [float(value[0]), float(value[1]), float(value[2]), float(value[3])]
        except Exception:
            return None
        if all(math.isfinite(v) for v in quat):
            return quat
        return None
    if isinstance(value, dict):
        if all(k in value for k in ("x", "y", "z", "w")):
            try:
                quat = [float(value["x"]), float(value["y"]), float(value["z"]), float(value["w"])]
            except Exception:
                return None
            if all(math.isfinite(v) for v in quat):
                return quat
        if all(k in value for k in ("qx", "qy", "qz", "qw")):
            try:
                quat = [float(value["qx"]), float(value["qy"]), float(value["qz"]), float(value["qw"])]
            except Exception:
                return None
            if all(math.isfinite(v) for v in quat):
                return quat
    return None


def _quat_to_euler_xyz(quat: list[float]) -> list[float]:
    x, y, z, w = quat
    t0 = 2.0 * (w * x + y * z)
    t1 = 1.0 - 2.0 * (x * x + y * y)
    roll = math.atan2(t0, t1)
    t2 = 2.0 * (w * y - z * x)
    t2 = max(-1.0, min(1.0, t2))
    pitch = math.asin(t2)
    t3 = 2.0 * (w * z + x * y)
    t4 = 1.0 - 2.0 * (y * y + z * z)
    yaw = math.atan2(t3, t4)
    return [roll, pitch, yaw]


def _build_camera_tag_message(tag_msg: dict) -> dict | None:
    tag_id = _extract_tag_id(tag_msg)
    if tag_id is None:
        return None
    fiducial = tag_msg.get("fiducial") if isinstance(tag_msg.get("fiducial"), dict) else None
    pos = _coerce_xyz(fiducial.get("position")) if fiducial is not None else None
    rot = _coerce_xyz(fiducial.get("rotation")) if fiducial is not None else None
    if pos is None:
        pos = _coerce_xyz(tag_msg.get("position")) or _coerce_xyz(tag_msg.get("pos"))
    if rot is None:
        rot = _coerce_xyz(tag_msg.get("rotation")) or _coerce_xyz(tag_msg.get("rot"))
    if rot is None:
        quat = (
            _coerce_quaternion(tag_msg.get("rot_quat"))
            or _coerce_quaternion(tag_msg.get("rotation_quat"))
            or _coerce_quaternion(tag_msg.get("quat"))
        )
        if quat is not None:
            rot = _quat_to_euler_xyz(quat)
    if pos is None or rot is None:
        return None
    distance = tag_msg.get("distance")
    if not isinstance(distance, (int, float)):
        distance = math.sqrt(pos[0] ** 2 + pos[1] ** 2 + pos[2] ** 2)
    topic = tag_msg.get("topic")
    if not isinstance(topic, str) or not topic.startswith("camera/position/"):
        topic = f"camera/position/{tag_id}"
    return {
        "topic": topic,
        "sensor_type": "TAG",
        "tag_id": tag_id,
        "fiducial_id": tag_id,
        "fiducial": {
            "id": tag_id,
            "position": pos,
            "rotation": rot,
            "distance": float(distance),
        },
        "source": "zmq",
        "raw": tag_msg,
    }


class SensorHub:
    def __init__(self) -> None:
        self.latest_imu: dict | None = None
        self.latest_odom: dict | None = None
        self.latest_tags: dict[int, dict] = {}
        self.latest_camera_tags: dict[int, dict] = {}
        self.clients: set[WebSocket] = set()
        self.camera_clients: dict[int, set[WebSocket]] = defaultdict(set)
        self.task: asyncio.Task | None = None
        self.error: str | None = None

    def snapshot(self) -> dict:
        return {
            "imu": self.latest_imu,
            "odom": self.latest_odom,
            "tags": self.latest_tags,
            "endpoint": ZMQ_ENDPOINT,
            "topic": ZMQ_TOPIC,
            "error": self.error,
        }

    def camera_snapshot(self, fiducial_id: int) -> dict | None:
        return self.latest_camera_tags.get(fiducial_id)

    async def run(self) -> None:
        if zmq is None:
            self.error = "pyzmq no disponible. Instala dependencias de ZeroMQ (pip install pyzmq)."
            return
        ctx = zmq.asyncio.Context.instance()
        while True:
            sub = ctx.socket(zmq.SUB)
            sub.setsockopt(zmq.RCVHWM, 20000)
            sub.connect(str(ZMQ_ENDPOINT))
            sub.setsockopt_string(zmq.SUBSCRIBE, str(ZMQ_TOPIC))
            self.error = None
            try:
                while True:
                    topic, payload_text = await self._recv_payload(sub)
                    if not payload_text:
                        continue
                    parsed = _parse_ws_payload(payload_text)
                    if parsed is None:
                        continue
                    for msg in self._iter_sensor_messages(parsed, topic):
                        await self._process_sensor_message(msg)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.error = str(exc)
                await asyncio.sleep(1.0)
            finally:
                sub.close(0)

    @staticmethod
    async def _recv_payload(sub) -> tuple[str | None, str | None]:
        parts = await sub.recv_multipart()
        if not parts:
            return None, None
        if len(parts) == 1:
            text = parts[0].decode("utf-8", errors="ignore").strip()
            if not text:
                return None, None
            if " " in text:
                maybe_topic, payload_text = text.split(" ", 1)
                if maybe_topic.startswith(ZMQ_TOPIC):
                    return maybe_topic, payload_text.strip()
            return None, text
        topic = parts[0].decode("utf-8", errors="ignore").strip() or None
        payload_text = parts[-1].decode("utf-8", errors="ignore").strip()
        return topic, payload_text or None

    @staticmethod
    def _iter_sensor_messages(parsed: dict | list, topic: str | None):
        if isinstance(parsed, dict):
            msg = dict(parsed)
            if topic and not isinstance(msg.get("topic"), str):
                msg["topic"] = topic
            yield msg
            return
        for item in parsed:
            if not isinstance(item, dict):
                continue
            msg = dict(item)
            if topic and not isinstance(msg.get("topic"), str):
                msg["topic"] = topic
            yield msg

    async def _process_sensor_message(self, msg: dict) -> None:
        payload = msg.get("payload") if isinstance(msg.get("payload"), dict) else msg
        sensor_msg = dict(payload)
        sensor_type = sensor_msg.get("sensor_type")
        if not isinstance(sensor_type, str):
            sensor_type = msg.get("sensor_type")
        if not isinstance(sensor_type, str):
            return
        sensor_type = sensor_type.upper()
        if sensor_type not in {"IMU", "ODOM", "TAG"}:
            return
        sensor_msg["sensor_type"] = sensor_type
        topic = msg.get("topic")
        if isinstance(topic, str) and "topic" not in sensor_msg:
            sensor_msg["topic"] = topic
        await self._broadcast_sensors(sensor_msg)
        if sensor_type == "IMU":
            self.latest_imu = sensor_msg
            return
        if sensor_type == "ODOM":
            self.latest_odom = sensor_msg
            return
        tag_id = _extract_tag_id(sensor_msg)
        if tag_id is None:
            return
        self.latest_tags[tag_id] = sensor_msg
        camera_msg = _build_camera_tag_message(sensor_msg)
        if camera_msg is None:
            return
        self.latest_camera_tags[tag_id] = camera_msg
        await self._broadcast_camera(tag_id, camera_msg)

    async def _broadcast_sensors(self, msg: dict) -> None:
        dead_clients = []
        for ws in list(self.clients):
            try:
                await ws.send_json(msg)
            except Exception:
                dead_clients.append(ws)
        for ws in dead_clients:
            self.clients.discard(ws)

    async def _broadcast_camera(self, fiducial_id: int, msg: dict) -> None:
        clients = self.camera_clients.get(fiducial_id)
        if not clients:
            return
        dead_clients = []
        for ws in list(clients):
            try:
                await ws.send_json(msg)
            except Exception:
                dead_clients.append(ws)
        for ws in dead_clients:
            clients.discard(ws)
        if not clients:
            self.camera_clients.pop(fiducial_id, None)


sensor_hub = SensorHub()


@app.on_event("startup")
async def _startup() -> None:
    if sensor_hub.task is None:
        sensor_hub.task = asyncio.create_task(sensor_hub.run())


@app.on_event("shutdown")
async def _shutdown() -> None:
    if sensor_hub.task is None:
        return
    sensor_hub.task.cancel()
    with suppress(asyncio.CancelledError):
        await sensor_hub.task
    sensor_hub.task = None


@app.get("/api/sensors/latest")
async def sensors_latest():
    return sensor_hub.snapshot()


@app.websocket("/ws/sensors")
async def ws_sensors(websocket: WebSocket):
    await websocket.accept()
    sensor_hub.clients.add(websocket)
    await websocket.send_json(sensor_hub.snapshot())
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        sensor_hub.clients.discard(websocket)


async def _proxy_camera(websocket: WebSocket, fiducial_id: int) -> None:
    sensor_hub.camera_clients[fiducial_id].add(websocket)
    snapshot = sensor_hub.camera_snapshot(fiducial_id)
    if snapshot is not None:
        await websocket.send_json(snapshot)
    elif sensor_hub.error:
        await websocket.send_json({"event": "error", "message": sensor_hub.error})
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        clients = sensor_hub.camera_clients.get(fiducial_id)
        if clients is not None:
            clients.discard(websocket)
            if not clients:
                sensor_hub.camera_clients.pop(fiducial_id, None)


@app.websocket("/ws/cameras")
async def cameras_proxy(websocket: WebSocket):
    await websocket.accept()
    await _proxy_camera(websocket, CAMERA_FIDUCIAL_ID)


@app.websocket("/ws/cameras/{fiducial_id}")
async def cameras_proxy_fid(websocket: WebSocket, fiducial_id: int):
    await websocket.accept()
    await _proxy_camera(websocket, fiducial_id)


@app.get("/", response_class=HTMLResponse)
async def index():
    html_out = (HTML_TEMPLATE
                .replace("__DEFAULT_WS__", html.escape(DEFAULT_WS_URL))
                .replace("__DEFAULT_CAM_WS__", html.escape(DEFAULT_CAM_WS_URL))
                .replace("__FID__", str(CAMERA_FIDUCIAL_ID)))
    return HTMLResponse(html_out)


def _run() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Run DriveAgarFiducial FastAPI server.")
    parser.add_argument("--host", default=os.environ.get("AGAR_HTTP_HOST", "0.0.0.0"), help="Bind host")
    parser.add_argument("--port", type=int, default=int(os.environ.get("AGAR_HTTP_PORT", "8091")), help="Bind port")
    args = parser.parse_args()

    import uvicorn

    uvicorn.run(app, host=str(args.host), port=int(args.port))


if __name__ == "__main__":
    _run()
