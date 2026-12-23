
import pandas as pd
import numpy as np
from scipy.stats import kurtosis
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BASE_DIR / "dataset"

def extract_features(signal):
    signal = np.asarray(signal, dtype=float)

    return {
        "RMS": np.sqrt(np.mean(signal ** 2)),
        "Variance": np.var(signal),
        "Peak": np.max(np.abs(signal)),
        "Kurtosis": kurtosis(signal),
        "Dominant_Frequency": np.argmax(
            np.abs(np.fft.rfft(signal))
        ),
        "Energy": np.sum(signal ** 2) / len(signal)
    }

def process_file(input_name, output_name):
    input_path = DATASET_DIR / input_name
    output_path = DATASET_DIR / output_name

    print(f"\nLecture : {input_name}")
    df = pd.read_csv(input_path)

    sample_columns = [
        col for col in df.columns
        if col.startswith("sample_")
    ]

    print(f"Nombre de signaux : {len(df)}")

    features = []

    for _, row in df.iterrows():
        signal = row[sample_columns].to_numpy(dtype=float)
        result = extract_features(signal)

        result["Label"] = row["Label"]
        result["Speed_Hz"] = row["Speed_Hz"]
        result["Load"] = row["Load"]

        features.append(result)

    result_df = pd.DataFrame(features)
    result_df.to_csv(output_path, index=False)

    print(f"Fichier créé : {output_name}")
    print(f"Dimensions : {result_df.shape}")

if __name__ == "__main__":
    print("================================")
    print(" FEATURE EXTRACTION V2")
    print("================================")

    process_file(
        "signals_train_v2.csv",
        "features_train_v2.csv"
    )

    process_file(
        "signals_test_v2.csv",
        "features_test_v2.csv"
    )

    print("\nExtraction terminée !")
