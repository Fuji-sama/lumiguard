# LumiGuard

Une maison connectee et un assistant pour les personnes sourdes :
voir, sentir et comprendre ce que l'on n'entend pas.

Master 2 IA Appliquee - Systemes Embarques et IoT - UMBB 2026-2027  
Equipe 04 - Enseignant : Dr. Djerbi

## Equipe
| Membre | Role |
|---|---|
| GAHLOUZ Mohammed Djamel Eddine (chef de projet) | Architecture, firmware, infrastructure |
| AZZABI Mohamed Abdelhadi | Outils, communication, IA |
| BENRABAH Elyamine | Exigences, securite, livrables |

## Architecture
Edge (ESP32 / Wokwi) -> Fog (Docker : Mosquitto, Node-RED, visage, voix) -> Cloud (FastAPI, SQLite, entrainement).
Schema : `02_Architecture/figures/`

## Demarrage rapide
```bash
cp .env.example .env        # puis remplir les valeurs
docker compose up -d
```
Projet Wokwi (Edge) : `03_Simulation/edge/`

## Structure
| Dossier | Contenu |
|---|---|
| 01_Documents | Jalons, Gantt, rapport, etat de l'art, dossier startup |
| 02_Architecture | Schemas, topics MQTT, API REST |
| 03_Simulation | Edge, Fog, Cloud, signes, preuves |
| 04_Donnees | Generation et jeux de donnees |
| 05_IA | Entrainement, quantification, export C |
| 06_Mesures | Etude comparative S1 / S2 / S3 |

## Etat d'avancement
- [x] J1 - Fiche projet
- [ ] J2 - Architecture et premier prototype
- [ ] J3 - Pipeline IA et MQTT
- [ ] Remise finale (3 janvier 2027)

## Limites
Prototype pedagogique, entierement simule. Ne remplace pas un detecteur de gaz
ou de fumee certifie, ni une serrure homologuee.
