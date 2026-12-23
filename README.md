# predictive-maintenance-node
## État du projet

- firmware/pm-edge-ai-l476/ contient le projet actuel STM32L476RGTx et sa configuration CubeMX.
- firmware/pm-edge-ai-g474/ conserve la version précédente pour NUCLEO-G474RE.
- ai_edge/ contient les données simulées, l’entraînement et les modèles exportés.
- simulation/ contient le simulateur et ses modèles.
- server/ contient Grafana, InfluxDB, Telegraf et MQTT.

Avec Docker Desktop et Python 3, lancer .\start-supervision.ps1 -Simulation
depuis le dossier server. Grafana est accessible à http://localhost:3000/d/pm-node.

Le modèle multisenseur est entraîné sur des données simulées. La distance
physique nécessite encore le pilote du capteur choisi. Voir
ai_edge/README-multisensor.md et firmware/pm-edge-ai-l476/README.md.
