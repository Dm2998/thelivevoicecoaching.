# # /backend/speakflow/services/openai_realtime.py

import base64
import json

from websocket import create_connection

from speakflow.config import (
    OPENAI_API_KEY,
    OPENAI_WS_URL,
    OPENAI_VOICE,
)


class OpenAIRealtimeClient:
    def __init__(self):
        self.ws = None

    def connect(self):
        if not OPENAI_API_KEY:
            raise RuntimeError("Missing OPENAI_API_KEY in backend/.env")

        headers = [
            f"Authorization: Bearer {OPENAI_API_KEY}",
        ]

        self.ws = create_connection(
            OPENAI_WS_URL,
            header=headers,
            timeout=10,
        )

    def configure(self, instructions):
        session_config = {
            "type": "session.update",
            "session": {
                "type": "realtime",
                "model": "gpt-realtime",
                "output_modalities": ["audio"],
                "instructions": instructions,
                "audio": {
                    "output": {
                        "voice": OPENAI_VOICE or "alloy"
                    }
                }
            },
        }

        self.send_json(session_config)

    def send_json(self, payload):
        if self.ws:
            self.ws.send(json.dumps(payload))

    def send_audio_bytes(self, audio_bytes):
        if not self.ws:
            return

        audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
        self.send_json({
            "type": "input_audio_buffer.append",
            "audio": audio_b64,
        })

    def send_text_message(self, text):
        if not self.ws:
            return

        self.send_json({
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": text,
                    }
                ],
            },
        })

        self.send_json({"type": "response.create"})

    def receive(self):
        if self.ws:
            return self.ws.recv()
        return None

    def close(self):
        try:
            if self.ws:
                self.ws.close()
        except Exception:
            pass



# import base64
# import json

# from websocket import create_connection

# from speakflow.config import (
#     OPENAI_API_KEY,
#     OPENAI_WS_URL,
#     OPENAI_VOICE,
# )


# class OpenAIRealtimeClient:
#     def __init__(self):
#         self.ws = None

#     def connect(self):
#         if not OPENAI_API_KEY:
#             raise RuntimeError("Missing OPENAI_API_KEY in backend/.env")

#         headers = [
#             f"Authorization: Bearer {OPENAI_API_KEY}",
#         ]

#         self.ws = create_connection(
#             OPENAI_WS_URL,
#             header=headers,
#             timeout=10,
#         )

#     def configure(self, instructions):
#         session_config = {
#             "type": "session.update",
#             "session": {
#                 "type": "realtime",
#                 "model": "gpt-realtime",
#                 "output_modalities": ["audio"],
#                 "instructions": instructions,
#                 "audio": {
#                     "input": {
#                         "format": {
#                             "type": "audio/pcm",
#                             "rate": 24000,
#                         },
#                         "turn_detection": {
#                             "type": "server_vad",
#                             "threshold": 0.5,
#                             "prefix_padding_ms": 300,
#                             "silence_duration_ms": 650,
#                             "create_response": True,
#                             "interrupt_response": True,
#                         },
#                     },
#                     "output": {
#                         "format": {
#                             "type": "audio/pcm",
#                             "rate": 24000,
#                         },
#                         "voice": OPENAI_VOICE,
#                     },
#                 },
#             },
#         }

#         self.send_json(session_config)

#     def send_json(self, payload):
#         self.ws.send(json.dumps(payload))

#     def send_audio_bytes(self, audio_bytes):
#         audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
#         self.send_json({
#             "type": "input_audio_buffer.append",
#             "audio": audio_b64,
#         })

#     def send_text_message(self, text):
#         self.send_json({
#             "type": "conversation.item.create",
#             "item": {
#                 "type": "message",
#                 "role": "user",
#                 "content": [
#                     {
#                         "type": "input_text",
#                         "text": text,
#                     }
#                 ],
#             },
#         })

#         self.send_json({"type": "response.create"})

#     def receive(self):
#         return self.ws.recv()

#     def close(self):
#         try:
#             self.ws.close()
#         except Exception:
#             pass