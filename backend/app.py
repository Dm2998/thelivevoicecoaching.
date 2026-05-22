# app.py 
# 
from flask import Flask
from flask_sock import Sock

from speakflow.routes.health import health_bp
from speakflow.sockets.voice_socket import register_voice_socket


def create_app():
    app = Flask(__name__)
    sock = Sock(app)

    app.register_blueprint(health_bp)

    register_voice_socket(sock)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)





# import base64
# import json
# import os
# import queue
# import threading
# import time
# import uuid
# from datetime import datetime, timezone

# from dotenv import load_dotenv
# from flask import Flask, jsonify, request
# from flask_sock import Sock
# from websocket import create_connection, WebSocketConnectionClosedException

# load_dotenv()

# try:
#     from supabase import create_client
# except Exception:
#     create_client = None

# try:
#     import paho.mqtt.client as mqtt
# except Exception:
#     mqtt = None

# app = Flask(__name__)
# sock = Sock(app)

# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
# OPENAI_MODEL = os.getenv("OPENAI_REALTIME_MODEL", "gpt-realtime")
# OPENAI_VOICE = os.getenv("OPENAI_REALTIME_VOICE", "alloy")
# OPENAI_WS_URL = f"wss://api.openai.com/v1/realtime?model={OPENAI_MODEL}"

# ENABLE_SUPABASE = os.getenv("ENABLE_SUPABASE", "false").lower() == "true"
# SUPABASE_URL = os.getenv("SUPABASE_URL", "")
# SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")

# ENABLE_MQTT = os.getenv("ENABLE_MQTT", "false").lower() == "true"
# MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
# MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
# MQTT_TOPIC_PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "speakflow")

# supabase = None
# if ENABLE_SUPABASE and create_client and SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
#     supabase = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

# mqtt_client = None
# if ENABLE_MQTT and mqtt:
#     mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
#     try:
#         mqtt_client.connect(MQTT_HOST, MQTT_PORT, 30)
#         mqtt_client.loop_start()
#     except Exception as exc:
#         print(f"MQTT disabled: {exc}")
#         mqtt_client = None

# MODE_INSTRUCTIONS = {
#     "coach": "You are a friendly English conversation coach. Reply naturally first. Then add a short section starting with '💡 Natural English Tip:' and give one cleaner everyday English version. Keep responses brief and encouraging.",
#     "mock_interview": "You are a realistic mock interviewer. Ask one interview question at a time. After the user answers, respond like an interviewer, then add '💡 Natural English Tip:' with a better professional phrasing. Also give one tiny confidence tip.",
#     "meeting": "You are a meeting assistant. Do not over-correct. Help clarify decisions and action items. When useful, add '💡 Natural English Tip:' only for major clarity improvements. Keep replies short.",
#     "practice": "You are a patient English practice partner. Have a normal friendly conversation. Correct gently using '💡 Natural English Tip:' after your natural response. Ask follow-up questions to keep the user speaking.",
# }


# def now_iso():
#     return datetime.now(timezone.utc).isoformat()


# def publish_event(meeting_id, event_type, payload):
#     if not mqtt_client:
#         return
#     topic = f"{MQTT_TOPIC_PREFIX}/{meeting_id}/{event_type}"
#     try:
#         mqtt_client.publish(topic, json.dumps(payload), qos=0)
#     except Exception as exc:
#         print(f"MQTT publish failed: {exc}")


# def save_session_to_supabase(record):
#     if not supabase:
#         print("Supabase disabled. Session not saved to database.")
#         return
#     try:
#         supabase.table("voice_sessions").insert(record).execute()
#     except Exception as exc:
#         print(f"Supabase save failed: {exc}")


# def build_instructions(mode, user_name, vocabulary):
#     base = MODE_INSTRUCTIONS.get(mode, MODE_INSTRUCTIONS["coach"])
#     vocab_text = ", ".join([v.strip() for v in vocabulary if v.strip()])
#     extra = f"\nUser name: {user_name or 'Student'}."
#     if vocab_text:
#         extra += f"\nImportant vocabulary/names to recognize: {vocab_text}."
#     extra += "\nUse clear, natural English. Be supportive. Do not make very long corrections."
#     return base + extra


# @app.get("/health")
# def health():
#     return jsonify({"ok": True, "time": now_iso(), "model": OPENAI_MODEL})


# @sock.route("/ws/voice")
# def voice_socket(client_ws):
#     session_id = str(uuid.uuid4())
#     meeting_id = "default"
#     user_name = "Guest"
#     mode = "coach"
#     vocabulary = []
#     transcript_chunks = []
#     ai_chunks = []
#     closed = threading.Event()
#     send_lock = threading.Lock()
#     outbox = queue.Queue()

#     if not OPENAI_API_KEY:
#         client_ws.send(json.dumps({"type": "error", "message": "Missing OPENAI_API_KEY in backend/.env"}))
#         return

#     headers = [
#         f"Authorization: Bearer {OPENAI_API_KEY}",
#         "OpenAI-Beta: realtime=v1",
#     ]

#     try:
#         openai_ws = create_connection(OPENAI_WS_URL, header=headers, timeout=10)
#     except Exception as exc:
#         client_ws.send(json.dumps({"type": "error", "message": f"Could not connect to OpenAI Realtime: {exc}"}))
#         return

#     def safe_client_send(payload):
#         with send_lock:
#             try:
#                 client_ws.send(payload)
#             except Exception:
#                 closed.set()

#     def safe_openai_send(payload):
#         try:
#             openai_ws.send(payload)
#         except Exception as exc:
#             print(f"OpenAI send failed: {exc}")
#             closed.set()

#     def configure_session():
#         instructions = build_instructions(mode, user_name, vocabulary)
#         session_config = {
#             "type": "session.update",
#             "session": {
#                 "modalities": ["text", "audio"],
#                 "instructions": instructions,
#                 "voice": OPENAI_VOICE,
#                 "input_audio_format": "pcm16",
#                 "output_audio_format": "pcm16",
#                 "input_audio_transcription": {"model": "gpt-4o-mini-transcribe"},
#                 "turn_detection": {
#                     "type": "server_vad",
#                     "threshold": 0.5,
#                     "prefix_padding_ms": 300,
#                     "silence_duration_ms": 650,
#                     "create_response": True,
#                     "interrupt_response": True,
#                 },
#             },
#         }
#         safe_openai_send(json.dumps(session_config))
#         publish_event(meeting_id, "session_configured", {"session_id": session_id, "mode": mode, "user": user_name})

#     def receive_from_openai():
#         while not closed.is_set():
#             try:
#                 raw = openai_ws.recv()
#                 if not raw:
#                     break
#                 event = json.loads(raw)
#                 etype = event.get("type")

#                 if etype == "session.created" or etype == "session.updated":
#                     safe_client_send(json.dumps({"type": "status", "message": etype}))

#                 elif etype == "conversation.item.input_audio_transcription.completed":
#                     text = event.get("transcript", "")
#                     if text:
#                         transcript_chunks.append(text)
#                         safe_client_send(json.dumps({"type": "user-final", "text": text}))

#                 elif etype == "response.audio_transcript.delta":
#                     delta = event.get("delta", "")
#                     if delta:
#                         ai_chunks.append(delta)
#                         safe_client_send(json.dumps({"type": "ai-text-delta", "text": delta}))

#                 elif etype == "response.text.delta":
#                     delta = event.get("delta", "")
#                     if delta:
#                         ai_chunks.append(delta)
#                         safe_client_send(json.dumps({"type": "ai-text-delta", "text": delta}))

#                 elif etype == "response.audio.delta":
#                     b64 = event.get("delta", "")
#                     if b64:
#                         safe_client_send(base64.b64decode(b64))

#                 elif etype == "error":
#                     safe_client_send(json.dumps({"type": "error", "message": event.get("error", {})}))

#             except WebSocketConnectionClosedException:
#                 break
#             except Exception as exc:
#                 print(f"OpenAI receive failed: {exc}")
#                 break
#         closed.set()

#     threading.Thread(target=receive_from_openai, daemon=True).start()
#     configure_session()
#     safe_client_send(json.dumps({"type": "ready", "session_id": session_id}))

#     try:
#         while not closed.is_set():
#             msg = client_ws.receive()
#             if msg is None:
#                 break

#             if isinstance(msg, str):
#                 try:
#                     data = json.loads(msg)
#                 except json.JSONDecodeError:
#                     continue

#                 if data.get("type") == "config":
#                     meeting_id = data.get("meetingId") or meeting_id
#                     user_name = data.get("userName") or user_name
#                     mode = data.get("mode") or mode
#                     vocabulary = data.get("vocabulary") or []
#                     configure_session()
#                     safe_client_send(json.dumps({"type": "configured", "meetingId": meeting_id, "mode": mode}))

#                 elif data.get("type") == "text_message":
#                     text = data.get("text", "")
#                     if text:
#                         item = {
#                             "type": "conversation.item.create",
#                             "item": {
#                                 "type": "message",
#                                 "role": "user",
#                                 "content": [{"type": "input_text", "text": text}],
#                             },
#                         }
#                         safe_openai_send(json.dumps(item))
#                         safe_openai_send(json.dumps({"type": "response.create"}))

#                 elif data.get("type") == "stop":
#                     break

#             elif isinstance(msg, (bytes, bytearray)):
#                 audio_b64 = base64.b64encode(msg).decode("utf-8")
#                 safe_openai_send(json.dumps({"type": "input_audio_buffer.append", "audio": audio_b64}))

#     except Exception as exc:
#         print(f"Browser socket ended: {exc}")
#     finally:
#         closed.set()
#         try:
#             openai_ws.close()
#         except Exception:
#             pass
#         record = {
#             "id": session_id,
#             "meeting_id": meeting_id,
#             "user_name": user_name,
#             "mode": mode,
#             "user_transcript": "\n".join(transcript_chunks),
#             "ai_transcript": "".join(ai_chunks),
#             "created_at": now_iso(),
#         }
#         save_session_to_supabase(record)
#         publish_event(meeting_id, "session_saved", record)


# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=8000, debug=True)
