"""Read the exported multisensor forest without third-party dependencies."""
from pathlib import Path
import re
import struct

HEADER = Path(__file__).resolve().parent / "models/multisensor_model.h"
LABELS = ["HEALTHY", "MISALIGNMENT", "UNBALANCE", "PROCESS_ALERT"]


def load(name):
    text = HEADER.read_text(encoding="ascii")
    offsets = list(map(int, re.search(rf"{name}_offsets\[\]=\{{([^}}]+)\}}", text).group(1).split(",")))
    raw = re.search(rf"{name}_nodes\[\]=\{{(.*?)\n\}};", text, re.S).group(1)
    nodes = [(int(l), int(r), int(f), float(t), [float(v.rstrip("f")) for v in p.split(",")])
             for l, r, f, t, p in re.findall(r"\{(-?\d+),(-?\d+),(-?\d+),([^,]+),\{([^}]+)\}\}", raw)]
    return offsets, nodes


FORESTS = {name: load(name) for name in ("ms_env", "ms_full")}


def predict(features, full=True):
    offsets, nodes = FORESTS["ms_full" if full else "ms_env"]
    x = [struct.unpack("f", struct.pack("f", float(v)))[0] for v in features]
    scores = [0.0] * 4
    for base in offsets:
        i = base
        while nodes[i][2] >= 0:
            l, r, f, t, _ = nodes[i]
            i = base + (l if x[f] <= t else r)
        for k, v in enumerate(nodes[i][4]):
            scores[k] += v / len(offsets)
    return LABELS[max(range(4), key=scores.__getitem__)], scores
