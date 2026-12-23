"""Check the generated C forest representation against scikit-learn on held-out data."""
from pathlib import Path
import csv
import re
import joblib
import numpy as np
from train_multisensor import ROOT, DATA, MODELS, HEADER, FEATURES, LABELS


def check(name, count):
    text = HEADER.read_text(encoding="ascii")
    offsets = list(map(int, re.search(rf"{name}_offsets\[\]=\{{([^}}]+)\}}", text).group(1).split(",")))
    body = re.search(rf"{name}_nodes\[\]=\{{(.*?)\n\}};", text, re.S).group(1)
    nodes = []
    for left, right, feature, threshold, probs in re.findall(
            r"\{(-?\d+),(-?\d+),(-?\d+),([^,]+),\{([^}]+)\}\}", body):
        nodes.append((int(left), int(right), int(feature), float(threshold),
                      np.array([float(v.rstrip("f")) for v in probs.split(",")], dtype=np.float32)))
    with (DATA / "multisensor_test.csv").open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if count == 10 or r["scenario"] != "distance"]
    x = np.array([[float(r[c]) for c in FEATURES[:count]] for r in rows], dtype=np.float32)
    result = []
    for row in x:
        total = np.zeros(4, dtype=np.float64)
        for base in offsets:
            n = nodes[base]
            while n[2] >= 0:
                n = nodes[base + (n[0] if float(row[n[2]]) <= n[3] else n[1])]
            total += n[4]
        result.append(total / len(offsets))
    model = joblib.load(MODELS / f"{name}.joblib")
    expected = model.predict_proba(x)[:, [list(model.classes_).index(c) for c in LABELS]]
    actual = np.array(result)
    assert np.allclose(actual, expected, atol=2e-6), name
    assert np.array_equal(actual.argmax(axis=1), expected.argmax(axis=1)), name
    print(name, "export verified on", len(x), "rows")


if __name__ == "__main__":
    check("ms_env", 9)
    check("ms_full", 10)
