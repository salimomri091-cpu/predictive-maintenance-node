"""Encode numeric/string fields safely for InfluxDB line protocol."""
import math
import json

STATES = {"HEALTHY": 0, "MISALIGNMENT": 1, "UNBALANCE": 2, "PROCESS_ALERT": 3}


def line(fields, source, timestamp_ms=None):
    if source not in ("simulation", "stm32"):
        raise ValueError("Invalid source")
    values = []
    for key, value in fields.items():
        if not key.replace("_", "").isalnum():
            raise ValueError("Invalid field")
        if isinstance(value, str):
            values.append(key + "=" + json.dumps(value, ensure_ascii=True))
        elif isinstance(value, (int, float)) and math.isfinite(value):
            values.append(key + "=" + repr(float(value)))
    if not values:
        raise ValueError("No fields")
    suffix = "" if timestamp_ms is None else " " + str(int(timestamp_ms))
    return "telemetry,source=" + source + " " + ",".join(values) + suffix
