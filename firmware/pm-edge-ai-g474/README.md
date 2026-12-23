# Edge AI sur NUCLEO-G474RE

Projet STM32CubeIDE avec configuration CubeMX, acquisition ADXL345 par SPI1 et inférence du Random Forest embarqué en mémoire Flash. Le programme fonctionne sans système temps réel.

## Ouvrir le projet

Dans STM32CubeIDE, choisir File > Import > Existing Projects into Workspace et sélectionner ce dossier. Le projet pm-edge-ai-g474 contient le fichier .ioc pour la configuration. Compiler avec Project > Build Project.

## Branchement ADXL345

| ADXL345 | NUCLEO-G474RE |
| --- | --- |
| VCC | 3V3 |
| GND | GND |
| SCL / SCLK | PB3 |
| SDA / MOSI | PB5 |
| SDO / MISO | PB4 |
| CS | PB6 |

Utiliser un module compatible 3,3 V. USART2 utilise PA2/PA3 à 115200 bauds, 8N1. Sur la Nucleo, le port série virtuel ST-LINK peut servir à communiquer avec le PC. Pour un ESP32, croiser TX/RX et partager GND. Vérifier les éventuels conflits avec le port virtuel avant de connecter un autre émetteur.

## Utilisation

Flasher le projet avec le débogueur intégré. Ouvrir un terminal série à 115200 bauds. Envoyer par exemple HZ 25 suivi de Entrée pour une vitesse de rotation mesurée de 25 Hz. Le programme attend une vitesse valide avant de produire un diagnostic. Il publie ensuite des lignes JSON contenant l'état, le score en millièmes, le RMS en mg et la fréquence dominante en Hz.

Le code d'acquisition se trouve dans Core/Src/edge_ai.c. Le modèle exporté se trouve dans Core/Inc/rf_model.h. Les appels de démarrage sont dans les zones USER CODE de main.c.

## Vérifications et limites

La génération CubeMX et la compilation ARM ont été effectuées sur ce PC. Le modèle exporté a été comparé au modèle Python sur 360 signaux simulés sans divergence de classe. Cette comparaison ne valide pas les mesures physiques. Aucun test sur carte n'a été effectué faute de carte détectée. Vérifier le câblage, le débit réel, les unités et la calibration sur des vibrations réelles avant de se fier aux diagnostics. La vitesse doit être fournie par le système de mesure. Le programme utilise l'axe X du capteur.

Le fichier build-check/firmware.bin est produit par build-check.ps1. Le script utilise le compilateur ARM de cette installation de STM32CubeIDE. Le fichier ELF et la carte mémoire sont aussi dans build-check/.
