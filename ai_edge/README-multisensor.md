# Modèles Edge AI multisenseurs

## Données

Les fichiers multisensor_train.csv et multisensor_test.csv sont générés par
training/train_multisensor.py. Les signaux de vibration viennent des fichiers
signals_train_v2.csv et signals_test_v2.csv, avec des vitesses distinctes
entre entraînement et test. Température, humidité et distance sont simulées
avec une graine fixe. Aucune mesure réelle de ces trois grandeurs n'est disponible.

Les classes HEALTHY, MISALIGNMENT et UNBALANCE correspondent aux vibrations.
PROCESS_ALERT est une classe de démonstration créée en modifiant une grandeur
à la fois, y compris sur des vibrations défectueuses. Les plages simulées
pour cette alerte sont 55–75 °C, 85–98 % HR et 2–8 cm. Les valeurs normales
simulées sont 19–39 °C, 30–72 % HR et 20–120 cm. Ces plages ne constituent
pas des seuils validés pour ta machine. Une distance faible n'indique un
défaut que si la géométrie de ton installation lui donne ce sens.

## Entraîner et vérifier

Depuis la racine du projet, avec Python 3.12 et les dépendances de
ai_edge/training/requirements-multisensor.txt :

    python ai_edge/training/train_multisensor.py
    python ai_edge/training/verify_multisensor.py

Le script régénère les CSV, les deux modèles joblib, le rapport JSON et
l'en-tête C du projet L476. Le rapport se trouve dans
ai_edge/models/multisensor_report.json. La vérification compare les arbres
exportés aux probabilités scikit-learn sur les données de test.

## Sur STM32L476

Core/Src/edge_ai.c utilise les sept caractéristiques de vibration, puis
la température en °C, l'humidité relative en % et éventuellement la distance
en cm. Le modèle ms_env est utilisé avec un DHT22 valide. Le modèle ms_full
est utilisé si une distance valide est aussi disponible. Sans DHT22 valide,
le modèle de vibration précédent reste disponible. Le champ model_scope
indique le modèle utilisé. Le diagnostic exige une vitesse de rotation
valide, envoyée par exemple avec HZ 25 sur USART2.

Aucun pilote de distance n'est installé. Une fois la référence et le protocole
connus, lire le capteur dans la boucle principale et appeler
EdgeAI_SetDistanceCm avec une mesure valide. Passer 0 pour l'invalider.
Les données datant de plus de 10 secondes sont ignorées. PB8/PB9 restent
réservées dans CubeMX en attendant le choix du capteur.

Les scores sont issus de données simulées. Pour valider la machine réelle,
collecter des mesures synchronisées avec des états connus, adapter les unités
et les plages, réentraîner sur des sessions distinctes et évaluer sur des
sessions réservées au test. PROCESS_ALERT peut masquer le type de défaut
vibratoire dans la sortie unique du modèle.
