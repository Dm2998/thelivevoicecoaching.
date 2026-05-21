
import json

from speakflow.config import (
    ENABLE_MQTT,
    MQTT_HOST,
    MQTT_PORT,
    MQTT_TOPIC_PREFIX,
    MQTT_USERNAME,
    MQTT_PASSWORD,
)

try:
    import paho.mqtt.client as mqtt
except Exception:
    mqtt = None


class MQTTService:
    def __init__(self):
        self.client = None

        if ENABLE_MQTT and mqtt:
            try:
                self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

                if MQTT_USERNAME and MQTT_PASSWORD:
                    self.client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

                self.client.tls_set()
                self.client.connect(MQTT_HOST, MQTT_PORT, 30)
                self.client.loop_start()
                print("MQTT enabled")
            except Exception as exc:
                self.client = None
                print(f"MQTT disabled: {exc}")

    def publish(self, meeting_id, event_type, payload):
        if not self.client:
            return

        topic = f"{MQTT_TOPIC_PREFIX}/{meeting_id}/{event_type}"

        try:
            self.client.publish(topic, json.dumps(payload), qos=0)
        except Exception as exc:
            print(f"MQTT publish failed: {exc}")


mqtt_service = MQTTService()
