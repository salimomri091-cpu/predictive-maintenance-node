
import os
import joblib
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    ConfusionMatrixDisplay
)

# Chemins
DATASET_FILE = "ai_edge/dataset/features_dataset.csv"
MODEL_DIR = "ai_edge/models"

os.makedirs(MODEL_DIR, exist_ok=True)

# 1. Charger les données
df = pd.read_csv(DATASET_FILE)

X = df.drop(columns=["Label"])
y = df["Label"]

# 2. Séparer les données : 80% entraînement, 20% test
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.50,
    random_state=42,
    stratify=y
)

print("Nombre de données d'entrainement :", len(X_train))
print("Nombre de données de test :", len(X_test))

# 3. Créer le modèle
model = RandomForestClassifier(
    n_estimators=50,
    max_depth=5,
    random_state=42,
    class_weight="balanced"
)

# 4. Entraîner
print("\nEntrainement du modele...")
model.fit(X_train, y_train)

# 5. Prédictions
y_pred = model.predict(X_test)

# 6. Évaluation
accuracy = accuracy_score(y_test, y_pred)

print("\n========== RESULTATS ==========")
print("Accuracy :", round(accuracy * 100, 2), "%")

print("\nRapport de classification :")
print(classification_report(y_test, y_pred))

# 7. Importance des caractéristiques
importance = pd.DataFrame({
    "Feature": X.columns,
    "Importance": model.feature_importances_
}).sort_values(by="Importance", ascending=False)

print("\nImportance des caracteristiques :")
print(importance.to_string(index=False))

# 8. Sauvegarder le modèle
model_path = os.path.join(MODEL_DIR, "random_forest_model.pkl")
joblib.dump(model, model_path)

print("\nModele sauvegarde :", model_path)

# 9. Matrice de confusion
ConfusionMatrixDisplay.from_predictions(
    y_test,
    y_pred,
    cmap="Blues"
)

plt.title("Matrice de confusion - Edge AI")
plt.tight_layout()
plt.savefig(os.path.join(MODEL_DIR, "confusion_matrix.png"))
plt.show()

# 10. Importance des caractéristiques
importance.plot(
    x="Feature",
    y="Importance",
    kind="bar",
    legend=False,
    title="Importance des caracteristiques"
)

plt.ylabel("Importance")
plt.tight_layout()
plt.savefig(os.path.join(MODEL_DIR, "feature_importance.png"))
plt.show()

print("\nEntrainement termine !")
