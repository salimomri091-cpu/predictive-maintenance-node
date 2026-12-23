
import os
import numpy as np
import pandas as pd
from scipy.stats import kurtosis

FS = 1000

INPUT_FILE = "ai_edge/dataset/vibration_dataset.csv"
OUTPUT_FILE = "ai_edge/dataset/features_dataset.csv"

dataset = pd.read_csv(INPUT_FILE)

features = []

for _, row in dataset.iterrows():

    signal = row.drop("label").to_numpy(dtype=float)
    label = row["label"]

    rms = np.sqrt(np.mean(signal ** 2))
    variance = np.var(signal)
    peak = np.max(np.abs(signal))
    kurt = kurtosis(signal, fisher=False)

    spectrum = np.abs(np.fft.rfft(signal))
    frequencies = np.fft.rfftfreq(len(signal), 1 / FS)

    dominant_frequency = frequencies[np.argmax(spectrum)]

    energy = np.sum(signal ** 2)

    features.append({
        "RMS": rms,
        "Variance": variance,
        "Peak": peak,
        "Kurtosis": kurt,
        "Dominant_Frequency": dominant_frequency,
        "Energy": energy,
        "Label": label
    })

features_df = pd.DataFrame(features)

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
features_df.to_csv(OUTPUT_FILE, index=False)

print("Extraction terminee !")
print("Nombre de lignes :", len(features_df))
print("\nApercu :")
print(features_df.head())
print("\nRepartition des classes :")
print(features_df["Label"].value_counts())
print("\nFichier genere :", OUTPUT_FILE)
