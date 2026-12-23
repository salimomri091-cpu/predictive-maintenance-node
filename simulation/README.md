# Simulation multisenseur

Le simulateur utilise les arbres Random Forest exportés dans models/.
Il produit des vibrations, une température, une humidité et une distance simulées.
Le tableau de bord Grafana sépare les sources Simulation et STM32.

## Démarrage

Avec Python 3 et Docker Desktop disponibles, copier server/.env.example vers
server/.env et renseigner les paramètres locaux. Ne jamais publier server/.env.

Depuis le dossier server :

    .\start-supervision.ps1 -Simulation

Grafana se trouve à http://localhost:3000/d/pm-node.
Le simulateur seul est accessible à http://127.0.0.1:8765 après lancement de
simulation/start.ps1. Le transfert vers InfluxDB est assuré par
simulation/grafana_bridge.py.

Les données sont synthétiques. Elles servent à démontrer le fonctionnement
du tableau de bord. La distance physique dépend du capteur choisi.
