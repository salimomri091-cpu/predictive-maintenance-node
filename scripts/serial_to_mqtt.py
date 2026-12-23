"""Read STM32 USART JSON and publish normalized telemetry to the local MQTT broker."""
import argparse
import json
import math
import time
from telemetry_fields import STATES


class Normalizer:
    def __init__(self):
        self.cache = {}

    def accept(self, record, now):
        if not isinstance(record, dict):
            return None
        sensor = record.get("sensor")
        if sensor == "DHT22":
            if "temp_c_x10" in record and "humidity_pct_x10" in record:
                t, h = float(record["temp_c_x10"])/10, float(record["humidity_pct_x10"])/10
                if -40 <= t <= 80 and 0 <= h <= 100:
                    self.cache["env"] = (now, {"temperature_c": t, "humidity_pct": h})
                    return {"source": "stm32", "temperature_c": t, "humidity_pct": h}
            self.cache.pop("env", None)
            return None
        if sensor == "DISTANCE":
            try:
                d = (float(record["distance_cm_x10"])/10 if "distance_cm_x10" in record else float(record["distance_cm"]))
                if math.isfinite(d) and d > 0:
                    self.cache["distance"] = (now, {"distance_cm": d})
                    return {"source": "stm32", "distance_cm": d}
            except (KeyError, ValueError, TypeError):
                pass
            self.cache.pop("distance", None)
            return None
        state = record.get("state")
        if state not in STATES:
            return None
        out = {"source": "stm32", "state": state, "state_code": STATES[state],
               "model_scope": str(record.get("model_scope", "vibration"))}
        for src, dest, scale in (("rms_mg", "rms_x", .001), ("dominant_hz", "f_dom_x", 1),
                                 ("score_permille", "score", .1)):
            if src in record:
                v = float(record[src]) * scale
                if math.isfinite(v):
                    out[dest] = v
        return out


def main():
    import serial
    import paho.mqtt.client as mqtt
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", required=True, help="Port série, par exemple COM3")
    parser.add_argument("--broker", default="127.0.0.1")
    parser.add_argument("--mqtt-port", type=int, default=1884)
    parser.add_argument("--baud", type=int, default=115200)
    args = parser.parse_args()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pm-stm32-serial")
    client.connect(args.broker, args.mqtt_port, 60)
    client.loop_start()
    normalizer = Normalizer()
    try:
        with serial.Serial(args.port, args.baud, timeout=1) as port:
            while True:
                raw = port.readline()
                try:
                    record = json.loads(raw.decode("utf-8"))
                    payload = normalizer.accept(record, time.monotonic())
                    if payload:
                        client.publish("maintenance/stm32/data", json.dumps(payload), qos=1)
                except (ValueError, TypeError, UnicodeError):
                    continue
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
