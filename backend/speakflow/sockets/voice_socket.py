# voice_socket.py - WebSocket handler for real-time voice coaching sessions

import base64
import json
import threading
import uuid

from websocket import WebSocketConnectionClosedException

from speakflow.prompts import build_instructions
from speakflow.services.mqtt_service import mqtt_service
from speakflow.services.openai_realtime import OpenAIRealtimeClient
from speakflow.services.supabase_service import supabase_service
from speakflow.utils import now_iso, parse_vocabulary


def register_voice_socket(sock):
    @sock.route("/ws/voice")
    def voice_socket(client_ws):
        session_id = str(uuid.uuid4())

        meeting_id = "default"
        user_name = "Guest"
        mode = "coach"
        template = "daily_conversation"
        correction_level = "normal"
        vocabulary = []

        user_transcript_chunks = []
        ai_transcript_chunks = []

        closed = threading.Event()
        send_lock = threading.Lock()

        openai = OpenAIRealtimeClient()

        def safe_client_send(payload):
            with send_lock:
                try:
                    client_ws.send(payload)
                except Exception:
                    closed.set()

        def safe_client_json(payload):
            safe_client_send(json.dumps(payload))

        def configure_openai_session():
            instructions = build_instructions(
                mode=mode,
                template=template,
                correction_level=correction_level,
                user_name=user_name,
                vocabulary=vocabulary,
            )

            openai.configure(instructions)

            mqtt_service.publish(meeting_id, "session_configured", {
                "session_id": session_id,
                "mode": mode,
                "template": template,
                "user_name": user_name,
            })

        try:
            openai.connect()
        except Exception as exc:
            safe_client_json({
                "type": "error",
                "message": f"Could not connect to OpenAI Realtime: {exc}",
            })
            return

        def receive_from_openai():
            while not closed.is_set():
                try:
                    raw = openai.receive()
                    if not raw:
                        break

                    event = json.loads(raw)
                    event_type = event.get("type")
                    
                    print(f"Received OpenAI event: {event_type}")

                    if event_type in ["session.created"]:   
                        safe_client_json({
                            "type": "session-created",
                            "message": "session created, waiting for configuration",
                        })
                    
                    elif event_type == "session.updated":
                        safe_client_json({
                            "type": "ready",
                            "session_id": session_id,
                        })

                    elif event_type == "conversation.item.input_audio_transcription.completed":
                        text = event.get("transcript", "")
                        if text:
                            user_transcript_chunks.append(text)
                            safe_client_json({
                                "type": "user-final",
                                "text": text,
                            })

                    elif event_type in [
                        "response.output_audio_transcript.delta",
                        "response.output_text.delta",
                        "response.audio_transcription.delta",
                        "response.text.delta",
                        
                        ]:
                        
                        delta = event.get("delta", "")
                        if delta:
                            ai_transcript_chunks.append(delta)
                            safe_client_json({
                                "type": "ai-text-delta",
                                "text": delta,
                            })

                            if "Natural English Tip" in delta:
                                mqtt_service.publish(meeting_id, "coach_tip_created", {
                                    "session_id": session_id,
                                    "user_name": user_name,
                                })

                    elif event_type in ["response.output_audio.delta", "response.audio.delta"]:
                        audio_b64 = event.get("delta", "")
                        if audio_b64:
                            safe_client_send(base64.b64decode(audio_b64))

                    elif event_type == "response.done":
                        safe_client_json({"type": "response-done"})

                    elif event_type == "error":
                        safe_client_json({
                            "type": "error",
                            "message": event.get("error", {}),
                        })

                except WebSocketConnectionClosedException:
                    break
                except Exception as exc:
                    print(f"OpenAI receive failed: {exc}")
                    break

            closed.set()

        threading.Thread(target=receive_from_openai, daemon=True).start()
        configure_openai_session()

        mqtt_service.publish(meeting_id, "user_joined", {
            "session_id": session_id,
            "user_name": user_name,
        })

        try:
            while not closed.is_set():
                msg = client_ws.receive()

                if msg is None:
                    break

                if isinstance(msg, str):
                    try:
                        data = json.loads(msg)
                    except json.JSONDecodeError:
                        continue

                    msg_type = data.get("type")

                    if msg_type == "config":
                        meeting_id = data.get("meetingId") or meeting_id
                        user_name = data.get("userName") or user_name
                        mode = data.get("mode") or mode
                        template = data.get("template") or template
                        correction_level = data.get("correctionLevel") or correction_level
                        vocabulary = parse_vocabulary(data.get("vocabulary") or [])

                        configure_openai_session()

                        safe_client_json({
                            "type": "configured",
                            "meetingId": meeting_id,
                            "mode": mode,
                            "template": template,
                            "correctionLevel": correction_level,
                        })

                    elif msg_type == "text_message":
                        text = data.get("text", "")
                        if text:
                            openai.send_text_message(text)

                    elif msg_type == "repeat_better":
                        sentence = data.get("sentence", "")
                        openai.send_text_message(
                            f"Please say this sentence slowly and naturally, then ask me to repeat it: {sentence}"
                        )

                    elif msg_type == "stop":
                        break

                elif isinstance(msg, (bytes, bytearray)):
                    openai.send_audio_bytes(msg)

        except Exception as exc:
            print(f"Browser socket ended: {exc}")

        finally:
            closed.set()
            openai.close()

            record = {
                "id": session_id,
                "meeting_id": meeting_id,
                "user_name": user_name,
                "mode": mode,
                "template": template,
                "correction_level": correction_level,
                "user_transcript": "\n".join(user_transcript_chunks),
                "ai_transcript": "".join(ai_transcript_chunks),
                "created_at": now_iso(),
            }

            supabase_service.save_voice_session(record)

            mqtt_service.publish(meeting_id, "session_saved", record)
            mqtt_service.publish(meeting_id, "user_left", {
                "session_id": session_id,
                "user_name": user_name,
            })