// frontend/app.js

const startBtn = document.getElementById('startBtn');
const stopBtn = document.getElementById('stopBtn');
const repeatBtn = document.getElementById('repeatBtn');
const clearBtn = document.getElementById('clearBtn');
const connectionDot = document.getElementById('connectionDot');
const connectionStatus = document.getElementById('connectionStatus');
const audioStatus = document.getElementById('audioStatus');
const aiText = document.getElementById('aiText');
const userTranscript = document.getElementById('userTranscript');

let ws;
let mediaStream;
let audioCtx;
let micSource;
let processor;
let nextPlayTime = 0;
let lastTip = '';
let aiSpeaking = false;

function setStatus(text, live = false) {
  connectionStatus.textContent = text;
  connectionDot.classList.toggle('live', live);
}

function appendAI(text) {
  aiText.textContent += text;
  aiText.scrollTop = aiText.scrollHeight;
  const match = aiText.textContent.match(/💡 Natural English Tip:[\s\S]*$/);
  if (match) lastTip = match[0].trim();
  repeatBtn.disabled = !lastTip;
}

function appendUser(text) {
  const div = document.createElement('div');
  div.className = 'message';
  div.textContent = text;
  userTranscript.appendChild(div);
  userTranscript.scrollTop = userTranscript.scrollHeight;
}

function floatTo16BitPCM(float32Array) {
  const buffer = new ArrayBuffer(float32Array.length * 2);
  const view = new DataView(buffer);
  let offset = 0;
  for (let i = 0; i < float32Array.length; i++, offset += 2) {
    let s = Math.max(-1, Math.min(1, float32Array[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buffer;
}

function playPCM16(arrayBuffer) {
  if (!audioCtx) return;
  const int16 = new Int16Array(arrayBuffer);
  const float32 = new Float32Array(int16.length);
  for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768;

  const audioBuffer = audioCtx.createBuffer(1, float32.length, 24000);
  audioBuffer.copyToChannel(float32, 0);

  const source = audioCtx.createBufferSource();
  source.buffer = audioBuffer;
  source.connect(audioCtx.destination);

  const now = audioCtx.currentTime;
  if (nextPlayTime < now) nextPlayTime = now + 0.03;
  source.start(nextPlayTime);
  nextPlayTime += audioBuffer.duration;
  audioStatus.textContent = 'Playing AI voice';
  source.onended = () => { audioStatus.textContent = 'Audio idle'; };
}

async function startSession() {
  if (ws && ws.readyState === WebSocket.OPEN) return;

  aiText.textContent = '';
  setStatus('Connecting...', false);

  const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
  const wsUrl = `${protocol}://localhost:8000/ws/voice`;
  ws = new WebSocket(wsUrl);
  ws.binaryType = 'arraybuffer';

  ws.onopen = () => {
    setStatus('Connected to backend. Waiting for AI...', true);
    startBtn.disabled = true;
    stopBtn.disabled = false;

    const vocabulary = document.getElementById('vocabulary').value
      .split(',')
      .map(v => v.trim())
      .filter(Boolean);

    ws.send(JSON.stringify({
      type: 'config',
      meetingId: document.getElementById('meetingId').value || 'demo-room',
      userName: document.getElementById('userName').value || 'Guest',
      mode: document.getElementById('mode').value,
      vocabulary
    }));

    // DO NOT start microphone here
  };

  ws.onmessage = async (event) => {
    if (typeof event.data === 'string') {
      const data = JSON.parse(event.data);

      if (data.type === 'ready' || data.type === 'configured') {
        setStatus('AI ready', true);
        
        if (!mediaStream) {
          await startMicrophone();
        }
        return;
      }

      if (data.type === 'ai-text-delta') appendAI(data.text);
      if (data.type === 'user-final') appendUser(data.text);
      if (data.type === 'error') appendAI(`\n[Error] ${JSON.stringify(data.message)}\n`);
      if (data.type === 'status') appendAI(`\n[Status] ${data.message}\n`);
    } else {
      playPCM16(event.data);
    }
  };

async function startMicrophone() {
  audioCtx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 24000 });
  await audioCtx.resume();

  mediaStream = await navigator.mediaDevices.getUserMedia({
    audio: {
      channelCount: 1,
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true
    }
  });

  micSource = audioCtx.createMediaStreamSource(mediaStream);
  processor = audioCtx.createScriptProcessor(2048, 1, 1);
  processor.onaudioprocess = (event) => {
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    const input = event.inputBuffer.getChannelData(0);
    ws.send(floatTo16BitPCM(input));
  };

  micSource.connect(processor);
  processor.connect(audioCtx.destination);
  audioStatus.textContent = 'Microphone live';
}

function stopSession(sendStop = true) {
  if (sendStop && ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ type: 'stop' }));
    ws.close();
  }
  if (processor) processor.disconnect();
  if (micSource) micSource.disconnect();
  if (mediaStream) mediaStream.getTracks().forEach(t => t.stop());
  processor = null;
  micSource = null;
  mediaStream = null;
  startBtn.disabled = false;
  stopBtn.disabled = true;
  setStatus('Disconnected', false);
  audioStatus.textContent = 'Audio idle';
}

function sendText(text) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ type: 'text_message', text }));
  }
}

startBtn.addEventListener('click', startSession);
stopBtn.addEventListener('click', () => stopSession(true));
clearBtn.addEventListener('click', () => { aiText.textContent = ''; userTranscript.innerHTML = ''; lastTip = ''; repeatBtn.disabled = true; });
repeatBtn.addEventListener('click', () => {
  if (lastTip) sendText(`Please help me practice this corrected sentence. Say it slowly, then ask me to repeat it: ${lastTip}`);
});
