# Edge AI STM32L476RGTx

Projet STM32CubeIDE pour STM32L476RGTx, basé sur le profil NUCLEO-L476RG. Si la carte est un autre circuit utilisant ce microcontrôleur, vérifier le câblage et les connexions de la carte.

## Configuration

Ouvrir pm-edge-ai-l476.ioc dans STM32CubeIDE. Horloge 80 MHz, SPI1 maître mode 3 à 625 kHz, USART2 à 115200 bauds. Le modèle Random Forest est dans Core/Inc/rf_model.h et l'acquisition dans Core/Src/edge_ai.c.

## ADXL345

| Capteur | Broche STM32 |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| SCLK | PB3 |
| MISO / SDO | PB4 |
| MOSI / SDA | PB5 |
| CS | PB6 |

PB3 peut aussi servir au signal SWO du débogueur. Ne pas activer la trace SWO sur cette broche pendant l'utilisation de SPI1.

USART2 utilise PA2 (TX) et PA3 (RX). Dans le terminal série, envoyer HZ 25 suivi de la touche Entrée pour une vitesse mesurée de 25 Hz. Les diagnostics JSON nécessitent une vitesse valide et un capteur connecté.

## Compilation et validation

La compilation ARM a réussi. build-check/firmware.bin et firmware.elf sont disponibles. build-check.ps1 permet de recompiler avec le compilateur de cette installation STM32CubeIDE.

Aucun essai sur carte physique n'a été réalisé. Vérifier le câblage, les mesures et la calibration avec des vibrations réelles avant de se fier aux diagnostics. Le programme fonctionne sans FreeRTOS.

## Température et humidité DHT22

CubeMX réserve PB7 pour DATA. Relier VCC à 3V3 et GND à GND. Ajouter une résistance de 4,7 kΩ entre DATA et 3V3 si le module ne possède pas déjà de résistance de rappel. Le pilote est dans Core/Src/dht22.c. Une mesure est demandée au plus toutes les 2,5 secondes.

Exemple de sortie USART2
```json
{"sensor":"DHT22","temp_c_x10":235,"humidity_pct_x10":482}
```
Les valeurs correspondent à 23,5 °C et 48,2 %. En cas de lecture invalide, un message read_failed est émis. Ces mesures sont indépendantes du modèle de vibration.

## Distance

PB8 et PB9 sont marquées comme réservées dans CubeMX. Elles restent des entrées sans acquisition active. La référence du capteur est nécessaire pour choisir le protocole, les niveaux électriques et les broches définitives. Ne pas connecter un signal 5 V sans vérifier sa compatibilité.

## Modèle et tableau de bord

Le Random Forest utilise les caractéristiques de vibration de l’ADXL345. Les mesures DHT22 sont envoyées séparément sur USART2. Pour les afficher dans Grafana, le programme qui transmet les données à InfluxDB doit aussi traiter les messages DHT22 et diviser les valeurs par 10. La distance sera ajoutée après identification du capteur.

## Modèle multisenseur

Le modèle utilise aussi la température et l’humidité lorsque le DHT22 répond.
La distance est prête au niveau du modèle, mais son pilote reste à ajouter
après identification du capteur. Voir ai_edge/README-multisensor.md à la racine
du dépôt pour les données simulées, l’entraînement et les limites.
