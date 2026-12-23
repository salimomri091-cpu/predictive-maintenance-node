# Serveur de supervision

Pile Docker : Mosquitto (MQTT), Telegraf, InfluxDB 2, Grafana.

| Étape | Commande (depuis `server/`) |
|-------|-----------------------------|
| Créer la configuration | `cp .env.example .env` puis modifier `.env` |
| Démarrer | `docker compose up -d` |
| Vérifier | `docker compose ps` |
| Arrêter | `docker compose down` |

Grafana : http://localhost:3000 — InfluxDB : http://localhost:8086 — MQTT : localhost:1884


Le nom du bucket (`vibration`) est repris dans le tableau de bord : s'il change dans `.env`, il faut aussi le changer dans `grafana/dashboards/`.

## Supervision multisenseur

Le tableau de bord existant est disponible à http://localhost:3000/d/pm-node.
Il propose une source Simulation ou STM32. Les mesures sont enregistrées
dans le bucket existant, avec le tag source. Les données historiques sont conservées.

Avec Docker Desktop démarré, depuis server :

    .\start-supervision.ps1 -Simulation

Cette commande démarre aussi le simulateur et son transfert vers InfluxDB
si les scripts ne tournent pas déjà. Python 3 est requis pour la simulation.

Pour une carte réelle, installer scripts/requirements-serial.txt dans un
environnement Python et lancer depuis la racine :

    python scripts/serial_to_mqtt.py --port COM3

Remplacer COM3 par le port de la carte. Le port MQTT local du projet est 1884
pour éviter un conflit avec le service déjà présent sur 1883. Le transfert
série utilise USART2 à 115200 bauds. Le DHT22 doit répondre et le diagnostic
vibratoire exige une vitesse de rotation valide. La distance réelle reste
indisponible jusqu’à l’ajout du pilote du capteur identifié. Les valeurs
simulées sont disponibles dans la source Simulation.
