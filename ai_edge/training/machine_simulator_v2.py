
import os
import numpy as np
import pandas as pd

# ==========================================
# MACHINE SIMULATOR V2 - EDGE AI
# ==========================================

FS = 1000
DURATION = 1.0
N_SAMPLES = int(FS * DURATION)

# Conditions d'entrainement
TRAIN_SPEEDS = [15, 20, 25, 30]

# Vitesses reservees exclusivement au test
TEST_SPEEDS = [35, 40]

N_PER_SPEED_TRAIN = 60
N_PER_SPEED_TEST = 60

OUTPUT_DIR = "ai_edge/dataset"
os.makedirs(OUTPUT_DIR, exist_ok=True)

rng = np.random.default_rng(2026)


def generate_signal(label, nominal_speed, load):
    """
    Genere un signal vibratoire synthetique
    pour une machine tournante.
    """

    t = np.arange(N_SAMPLES) / FS

    # Variations de la vitesse
    speed = nominal_speed * rng.uniform(0.985, 1.015)

    # Gain du capteur
    sensor_gain = rng.uniform(0.8, 1.2)

    # Variation de phase
    phase1 = rng.uniform(0, 2 * np.pi)
    phase2 = rng.uniform(0, 2 * np.pi)
    phase3 = rng.uniform(0, 2 * np.pi)

    # Influence moderee de la charge
    load_factor = 0.8 + 0.4 * load

    # Amplitudes variables selon le defaut
    if label == "HEALTHY":
        a1 = rng.uniform(0.08, 0.28)
        a2 = rng.uniform(0.02, 0.12)
        a3 = rng.uniform(0.01, 0.06)

    elif label == "UNBALANCE":
        a1 = rng.uniform(0.35, 0.85)
        a2 = rng.uniform(0.02, 0.16)
        a3 = rng.uniform(0.01, 0.08)

    elif label == "MISALIGNMENT":
        a1 = rng.uniform(0.15, 0.45)
        a2 = rng.uniform(0.25, 0.65)
        a3 = rng.uniform(0.03, 0.20)

    # Signal fondamental et harmoniques
    signal = (
        a1 * np.sin(2 * np.pi * speed * t + phase1)
        + a2 * np.sin(2 * np.pi * 2 * speed * t + phase2)
        + a3 * np.sin(2 * np.pi * 3 * speed * t + phase3)
    )

    signal *= load_factor * sensor_gain

    # Modulation lente de l'amplitude
    modulation_frequency = rng.uniform(0.5, 2.0)
    modulation = 1 + 0.05 * np.sin(
        2 * np.pi * modulation_frequency * t
    )

    signal *= modulation

    # Bruit de mesure variable
    noise_level = rng.uniform(0.04, 0.18)
    noise = rng.normal(0, noise_level, N_SAMPLES)

    # Derive lente du capteur
    drift = rng.uniform(0.005, 0.03) * np.sin(
        2 * np.pi * rng.uniform(0.2, 0.8) * t
    )

    signal = signal + noise + drift

    return signal


def create_dataset(speeds, samples_per_speed, dataset_name):

    rows = []

    labels = [
        "HEALTHY",
        "UNBALANCE",
        "MISALIGNMENT"
    ]

    for label in labels:

        for nominal_speed in speeds:

            for _ in range(samples_per_speed):

                load = rng.uniform(0.3, 1.0)

                signal = generate_signal(
                    label,
                    nominal_speed,
                    load
                )

                row = {
                    "Speed_Hz": nominal_speed,
                    "Load": load,
                    "Label": label
                }

                for j in range(N_SAMPLES):
                    row[f"sample_{j}"] = signal[j]

                rows.append(row)

    df = pd.DataFrame(rows)

    # Melanger les lignes
    df = df.sample(
        frac=1,
        random_state=42
    ).reset_index(drop=True)

    output_file = os.path.join(
        OUTPUT_DIR,
        dataset_name
    )

    df.to_csv(output_file, index=False)

    print("\nDataset :", dataset_name)
    print("Nombre de signaux :", len(df))
    print("Nombre de classes :", df["Label"].nunique())
    print(df["Label"].value_counts())
    print("Vitesses :", sorted(df["Speed_Hz"].unique()))

    return df


if __name__ == "__main__":

    print("================================")
    print(" MACHINE SIMULATOR V2")
    print("================================")

    print("\nGeneration du dataset entrainement...")

    train_df = create_dataset(
        TRAIN_SPEEDS,
        N_PER_SPEED_TRAIN,
        "signals_train_v2.csv"
    )

    print("\nGeneration du dataset test independant...")

    test_df = create_dataset(
        TEST_SPEEDS,
        N_PER_SPEED_TEST,
        "signals_test_v2.csv"
    )

    print("\n================================")
    print(" GENERATION TERMINEE")
    print("================================")

    print("\nDataset entrainement :", len(train_df))
    print("Dataset test :", len(test_df))

    print("\nLes deux fichiers sont dans :", OUTPUT_DIR)
