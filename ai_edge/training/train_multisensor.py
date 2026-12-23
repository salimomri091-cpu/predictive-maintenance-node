"""Train reproducible multi-sensor forests using synthetic vibration and environment data.

The original signal files define disjoint train/test speed groups. Environmental
values are simulated, with explicit demonstration thresholds, and are not measurements.
"""
from pathlib import Path
import csv
import json
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset"
MODELS = ROOT / "models"
HEADER = ROOT.parent / "firmware" / "pm-edge-ai-l476" / "Core" / "Inc" / "multisensor_model.h"
FEATURES = ["rms_g", "variance_g2", "peak_g", "excess_kurtosis",
            "dominant_hz", "energy_g2", "frequency_ratio",
            "temperature_c", "humidity_pct", "distance_cm"]
LABELS = ["HEALTHY", "MISALIGNMENT", "UNBALANCE", "PROCESS_ALERT"]


def vibration_features(row, cols):
    signal = np.array([float(row[c]) for c in cols], dtype=np.float64)
    signal -= signal.mean()
    sq = np.mean(signal ** 2)
    if sq <= 1e-12:
        raise ValueError("Signal nul")
    dominant = int(np.argmax(np.abs(np.fft.rfft(signal))))
    speed = float(row["Speed_Hz"])
    return [float(np.sqrt(sq)), float(sq), float(np.max(np.abs(signal))),
            float(np.mean(signal ** 4) / sq ** 2 - 3), dominant,
            float(sq), dominant / speed]


def make_data(source, seed):
    rng = np.random.default_rng(seed)
    records = []
    with source.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = sorted((c for c in reader.fieldnames if c.startswith("sample_")),
                      key=lambda c: int(c.split("_")[1]))
        for row in reader:
            vib = vibration_features(row, cols)
            label = row["Label"]
            if label not in LABELS[:3]:
                raise ValueError(label)
            # Normal environment overlaps across vibration fault classes.
            env = [round(float(rng.uniform(19, 39)), 1),
                   round(float(rng.uniform(30, 72)), 1),
                   round(float(rng.uniform(20, 120)), 1)]
            records.append(dict(zip(FEATURES, vib + env), label=label,
                                scenario="normal_environment"))
            if label in LABELS[:3]:
                # One fault per example. These are demonstration thresholds.
                for fault in ("temperature", "humidity", "distance"):
                    abnormal = env.copy()
                    if fault == "temperature":
                        abnormal[0] = round(float(rng.uniform(55, 75)), 1)
                    elif fault == "humidity":
                        abnormal[1] = round(float(rng.uniform(85, 98)), 1)
                    else:
                        abnormal[2] = round(float(rng.uniform(2, 8)), 1)
                    records.append(dict(zip(FEATURES, vib + abnormal),
                                        label="PROCESS_ALERT", scenario=fault))
    return records


def save_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FEATURES + ["label", "scenario"])
        writer.writeheader()
        writer.writerows(records)


def export_model(name, model, n_features):
    trees = [est.tree_ for est in model.estimators_]
    offsets, nodes = [], []
    class_order = [list(model.classes_).index(c) for c in LABELS]
    for tree in trees:
        offsets.append(len(nodes))
        if tree.node_count >= 32767:
            raise ValueError("Arbre trop grand")
        for i in range(tree.node_count):
            left, right = int(tree.children_left[i]), int(tree.children_right[i])
            if left < 0:
                values = tree.value[i][0].astype(float)
                probs = values / values.sum()
                ps = [float(probs[k]) for k in class_order]
                nodes.append("{-1,-1,-1,0,{" + ",".join(f"{v:.9e}f" for v in ps) + "}}")
            else:
                nodes.append("{" + f"{left},{right},{int(tree.feature[i])},"
                             + f"{tree.threshold[i]:.17e},{{0,0,0,0}}" + "}")
    out = [f"static const uint32_t {name}_offsets[]={{" + ",".join(map(str, offsets)) + "};",
           f"static const MSNode {name}_nodes[]={{", ",\n".join(nodes), "};"]
    out.append(f"""
static int {name}_predict(const float x[{n_features}], float p[4]) {{
    return ms_eval(x, p, {name}_offsets, {name}_nodes,
                   sizeof({name}_offsets)/sizeof({name}_offsets[0]));
}}""")
    return "\n".join(out)


def main():
    MODELS.mkdir(exist_ok=True)
    train = make_data(DATA / "signals_train_v2.csv", 2026)
    test = make_data(DATA / "signals_test_v2.csv", 2027)
    save_csv(DATA / "multisensor_train.csv", train)
    save_csv(DATA / "multisensor_test.csv", test)
    headers = []
    report = {"data": "synthetic; held-out speeds in test", "models": {}}
    for name, count in (("ms_env", 9), ("ms_full", 10)):
        def select(rows):
            return [r for r in rows if count == 10 or r["scenario"] != "distance"]
        tr, te = select(train), select(test)
        def xy(rows):
            return (np.array([[r[c] for c in FEATURES[:count]] for r in rows], dtype=np.float32),
                    np.array([r["label"] for r in rows]))
        x, y = xy(tr)
        xt, yt = xy(te)
        model = RandomForestClassifier(n_estimators=32, max_depth=5, min_samples_leaf=4,
                                       class_weight="balanced", random_state=42, n_jobs=1)
        model.fit(x, y)
        pred = model.predict(xt)
        report["models"][name] = {
            "features": FEATURES[:count], "train_rows": len(tr), "test_rows": len(te),
            "accuracy": float(np.mean(pred == yt)),
            "confusion_matrix": confusion_matrix(yt, pred, labels=LABELS).tolist(),
            "classification": classification_report(yt, pred, labels=LABELS, output_dict=True, zero_division=0),
            "importance": dict(zip(FEATURES[:count], map(float, model.feature_importances_)))}
        joblib.dump(model, MODELS / f"{name}.joblib")
        headers.append(export_model(name, model, count))
        print(name, "test accuracy", report["models"][name]["accuracy"], "rows", len(tr), len(te))
    prefix = """/* Generated by train_multisensor.py. Do not edit. */
#ifndef MULTISENSOR_MODEL_H
#define MULTISENSOR_MODEL_H
#include <stdint.h>
#include <stddef.h>
typedef struct { int16_t l, r; int8_t f; double threshold; float p[4]; } MSNode;
static int ms_eval(const float *x, float p[4], const uint32_t *offsets,
                   const MSNode *nodes, size_t count) {
    double s[4]={0};
    for (size_t t=0;t<count;t++) {
        const MSNode *base=nodes+offsets[t], *n=base;
        while(n->f>=0) n=base+((double)x[n->f]<=n->threshold?n->l:n->r);
        for (int k=0;k<4;k++) s[k]+=n->p[k];
    }
    int best=0;
    for(int k=0;k<4;k++) { p[k]=(float)(s[k]/count); if(s[k]>s[best]) best=k; }
    return best;
}
"""
    exported = prefix + "\n".join(headers) + "\n#endif\n"
    HEADER.write_text(exported, encoding="ascii")
    simulation_header = ROOT.parent / "simulation/models/multisensor_model.h"
    simulation_header.parent.mkdir(parents=True, exist_ok=True)
    simulation_header.write_text(exported, encoding="ascii")
    (MODELS / "multisensor_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
