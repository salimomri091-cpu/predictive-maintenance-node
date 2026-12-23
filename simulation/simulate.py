"""Local simulation of the Random Forest exported for STM32. No hardware required."""
import json
import math
import random
import re
import struct
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import multisensor

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "models/rf_model.h"
LABELS = ["HEALTHY", "MISALIGNMENT", "UNBALANCE"]
FEATURES = ["RMS", "Variance", "Peak", "Kurtosis", "Dominant_Frequency", "Energy", "Frequency_Ratio"]

def load_forest(path):
    text = path.read_text(encoding="ascii")
    offsets = list(map(int, re.search(r"rf_offsets\[\]=\{([^}]+)\}", text).group(1).split(",")))
    raw = re.search(r"rf_nodes\[\]=\{(.*?)\n\};", text, re.S).group(1)
    nodes = []
    for l, r, f, threshold, probs in re.findall(r"\{(-?\d+),(-?\d+),(-?\d+),([^,]+),\{([^}]+)\}\}", raw):
        nodes.append((int(l), int(r), int(f), float(threshold),
                      [float(p.rstrip("f")) for p in probs.split(",")]))
    if not offsets or not nodes or max(offsets) >= len(nodes):
        raise ValueError("Invalid embedded forest")
    return offsets, nodes

OFFSETS, NODES = load_forest(MODEL)

def float32(x):
    return struct.unpack("f", struct.pack("f", x))[0]

def predict(features):
    x = list(map(float32, features))
    sums = [0.0] * 3
    for base in OFFSETS:
        i = base
        while NODES[i][2] >= 0:
            left, right, feature, threshold, _ = NODES[i]
            i = base + (left if x[feature] <= threshold else right)
        for k, p in enumerate(NODES[i][4]):
            sums[k] += p
    probs = [float32(p / len(OFFSETS)) for p in sums]
    return LABELS[max(range(3), key=lambda k: sums[k])], probs

COEFFICIENTS = [2 * math.cos(2 * math.pi * k / 1000) for k in range(501)]

def dominant(signal):
    # Same frequency bins as the STM32 implementation.
    try:
        import numpy as np
        return int(np.argmax(np.abs(np.fft.rfft(signal))))
    except ImportError:
        best, best_k = -1.0, 0
        for k, c in enumerate(COEFFICIENTS):
            s1 = s2 = 0.0
            for v in signal:
                s = v + c * s1 - s2
                s2, s1 = s1, s
            power = s1*s1 + s2*s2 - c*s1*s2
            if power > best:
                best, best_k = power, k
        return best_k

def generate(label, speed, rng):
    # Amplitude and noise ranges from machine_simulator_v2.py.
    ranges = {
        "HEALTHY": [(0.08, .28), (.02, .12), (.01, .06)],
        "UNBALANCE": [(.35, .85), (.02, .16), (.01, .08)],
        "MISALIGNMENT": [(.15, .45), (.25, .65), (.03, .20)],
    }
    f = speed * rng.uniform(.985, 1.015)
    gain = rng.uniform(.8, 1.2) * (.8 + .4 * rng.uniform(.3, 1))
    amps = [rng.uniform(a,b) for a,b in ranges[label]]
    phases = [rng.uniform(0, 2*math.pi) for _ in amps]
    mod, noise = rng.uniform(.5, 2), rng.uniform(.04, .18)
    drift, drift_f = rng.uniform(.005, .03), rng.uniform(.2, .8)
    signal = []
    for i in range(1000):
        t = i / 1000
        v = sum(a * math.sin(2*math.pi*f*(k+1)*t + phases[k]) for k,a in enumerate(amps))
        signal.append(v*gain*(1+.05*math.sin(2*math.pi*mod*t))
                      + rng.gauss(0, noise) + drift*math.sin(2*math.pi*drift_f*t))
    mean = sum(signal)/len(signal)
    signal = [v-mean for v in signal]
    sq = sum(v*v for v in signal)/len(signal)
    dom = dominant(signal)
    features = [math.sqrt(sq), sq, max(map(abs,signal)),
                sum(v**4 for v in signal)/len(signal)/sq**2-3, dom, sq, dom/speed]
    return signal, features

lock = threading.Lock()
settings = {"mode": "auto", "speed": 25, "running": True}
history = deque(maxlen=120)
counts = [[0]*3 for _ in range(3)]
generation = 0

def worker():
    global generation
    rng = random.Random(2026)
    n = 0
    while True:
        with lock:
            config = dict(settings)
            revision = generation
        if config["running"]:
            truth = LABELS[(n//6)%3] if config["mode"] == "auto" else config["mode"]
            signal, features = generate(truth, config["speed"], rng)
            prediction, probs = predict(features)
            # Independent simulated environment scenarios for the multisensor model.
            temperature = round(rng.uniform(19, 39), 1)
            humidity = round(rng.uniform(30, 72), 1)
            distance = round(rng.uniform(20, 120), 1)
            env_case = (n // 3) % 4
            if env_case == 1:
                temperature = round(rng.uniform(55, 75), 1)
            elif env_case == 2:
                humidity = round(rng.uniform(85, 98), 1)
            elif env_case == 3:
                distance = round(rng.uniform(2, 8), 1)
            multi_state, multi_probs = multisensor.predict(features + [temperature, humidity, distance])
            multi = {"temperature_c": temperature, "humidity_pct": humidity,
                     "distance_cm": distance, "state": multi_state,
                     "probabilities": multi_probs}
            record = {"time": time.time(), "truth": truth, "prediction": prediction,
                      "probabilities": probs, "features": dict(zip(FEATURES, features)),
                      "wave": signal[::4], "speed": config["speed"], "multisensor": multi}
            with lock:
                if revision == generation:
                    history.append(record)
                    counts[LABELS.index(truth)][LABELS.index(prediction)] += 1
                    n += 1
        time.sleep(2)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, data, content_type="application/json"):
        if content_type == "application/json":
            data = json.dumps(data, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            return self.reply(200, (ROOT/"index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/state":
            with lock:
                data = {"settings": dict(settings), "history": list(history),
                        "counts": [row[:] for row in counts], "labels": LABELS}
            return self.reply(200, data)
        self.reply(404, {"error": "Not found"})

    def do_POST(self):
        global generation
        if self.path != "/api/control":
            return self.reply(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 1024:
                raise ValueError()
            data = json.loads(self.rfile.read(length))
            mode = data.get("mode")
            speed = data.get("speed")
            running = data.get("running")
            if mode is not None and mode not in ["auto"] + LABELS:
                raise ValueError()
            if speed is not None and speed not in [15, 20, 25, 30, 35, 40]:
                raise ValueError()
            if running is not None and not isinstance(running, bool):
                raise ValueError()
            with lock:
                generation += 1
                for key in settings:
                    if data.get(key) is not None:
                        settings[key] = data[key]
                if data.get("reset") is True:
                    history.clear()
                    for row in counts:
                        row[:] = [0]*3
            self.reply(200, {"ok": True})
        except (ValueError, TypeError, AttributeError):
            self.reply(400, {"error": "Invalid control"})

if __name__ == "__main__":
    threading.Thread(target=worker, daemon=True).start()
    print("Dashboard: http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
