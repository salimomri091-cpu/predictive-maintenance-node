"""Forward simulated multisensor predictions to the existing InfluxDB bucket."""
import json
import time
from pathlib import Path
from urllib import request, parse

ROOT = Path(__file__).resolve().parent.parent
from telemetry_fields import line, STATES


def config():
    env = {}
    for text in (ROOT / "server/.env").read_text(encoding="utf-8-sig").splitlines():
        if "=" in text and not text.lstrip().startswith("#"):
            k, v = text.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def write(record, env):
    f, m = record["features"], record["multisensor"]
    probs = m["probabilities"]
    fields = {"state": m["state"], "state_code": STATES[m["state"]], "model_scope": "all",
              "rms_x": f["RMS"], "f_dom_x": f["Dominant_Frequency"],
              "kurtosis": f["Kurtosis"], "energy": f["Energy"], "peak": f["Peak"],
              "frequency_ratio": f["Frequency_Ratio"], "speed_hz": record["speed"],
              "score": 100*max(probs), "prob_healthy": 100*probs[0],
              "prob_misalignment": 100*probs[1], "prob_unbalance": 100*probs[2],
              "prob_process_alert": 100*probs[3],
              **{k: m[k] for k in ("temperature_c", "humidity_pct", "distance_cm")}}
    url = "http://127.0.0.1:8086/api/v2/write?" + parse.urlencode(
        {"org": env["INFLUX_ORG"], "bucket": env["INFLUX_BUCKET"], "precision": "ms"})
    body = line(fields, "simulation", int(record["time"]*1000))
    req = request.Request(url, data=body.encode(), method="POST",
                          headers={"Authorization": "Token "+env["INFLUX_TOKEN"],
                                   "Content-Type": "text/plain; charset=utf-8"})
    with request.urlopen(req, timeout=5) as response:
        response.read()


def main():
    env = config()
    last = None
    while True:
        try:
            with request.urlopen("http://127.0.0.1:8765/api/state", timeout=4) as response:
                state = json.load(response)
            if state["history"]:
                record = state["history"][-1]
                if record["time"] != last:
                    write(record, env)
                    last = record["time"]
        except (OSError, ValueError, KeyError) as exc:
            print("Bridge:", type(exc).__name__, str(exc)[:160], flush=True)
        time.sleep(1)


if __name__ == "__main__":
    main()
