
import os
import numpy as np
import pandas as pd

# Configuration
FS = 1000
DURATION = 1.0
N_SAMPLES = int(FS * DURATION)
N_SIGNALS = 300

OUTPUT_DIR = os.path.join("ai_edge", "dataset")
os.makedirs(OUTPUT_DIR, exist_ok=True)

rng = np.random.default_rng(42)


def generate_signal(label):
    t = np.arange(N_SAMPLES) / FS

    # Bruit de fond
    noise = rng.normal(0, 0.08, N_SAMPLES)

    if label == "HEALTHY":
        signal = (
            0.25 * np.sin(2 * np.pi * 30 * t)
            + noise
        )

    elif label == "UNBALANCE":
        signal = (
            1.0 * np.sin(2 * np.pi * 30 * t)
            + noise
        )

    elif label == "MISALIGNMENT":
        signal = (
            0.7 * np.sin(2 * np.pi * 30 * t)
            + 0.4 * np.sin(2 * np.pi * 60 * t)
            + 0.2 * np.sin(2 * np.pi * 90 * t)
            + noise
        )

    return signal


rows = []

for label in ["HEALTHY", "UNBALANCE", "MISALIGNMENT"]:
    for i in range(N_SIGNALS):
        signal = generate_signal(label)

        row = {
            f"sample_{j}": signal[j]
            for j in range(N_SAMPLES)
        }

        row["label"] = label
        rows.append(row)

dataset = pd.DataFrame(rows)

output_file = os.path.join(
    OUTPUT_DIR,
    "vibration_dataset.csv"
)

dataset.to_csv(output_file, index=False)

print("Dataset genere avec succes !")
print("Nombre de signaux :", len(dataset))
print("Nombre de classes :", dataset["label"].nunique())
print("\nRepartition :")
print(dataset["label"].value_counts())
print("\nFichier :", output_file)
