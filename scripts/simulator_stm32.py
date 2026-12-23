import json
import random
import time
from datetime import datetime

import paho.mqtt.client as mqtt

MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "maintenance/stm32/data"

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Connexion MQTT reussie !")
    else:
        print("Echec connexion MQTT :", reason_code)

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="STM32_Simulator"
)

client.on_connect = on_connect

print("Connexion au broker MQTT...")
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()

try:
    while not client.is_connected():
        time.sleep(0.1)

    while True:
        data = {
            "timestamp": datetime.now().isoformat(),
            "vibration": round(random.uniform(0.1, 2.5), 2),
            "temperature": round(random.uniform(25.0, 45.0), 2),
            "humidity": round(random.uniform(30.0, 70.0), 2)
        }

        payload = json.dumps(data)

        result = client.publish(
            MQTT_TOPIC,
            payload,
            qos=1
        )

        result.wait_for_publish(timeout=5)

        if result.is_published():
            print("Message MQTT publie :", payload)
        else:
            print("Echec de publication MQTT")

        time.sleep(2)

except KeyboardInterrupt:
    print("Arret du simulateur")

finally:
    client.loop_stop()
    client.disconnect()
