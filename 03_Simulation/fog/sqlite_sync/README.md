# Fog SQLite buffer and sync (task 5.1)

- listens to MQTT (edge/capteurs, edge/evenements, fog/resultats) as user `fog`
- saves everything in a local SQLite buffer (fog_buffer.db)
- every 10 s sends the new rows to the Cloud API (POST /api/mesures and /api/evenements)
- if the Cloud is down the rows stay in the buffer and are sent later

`db.py` is the same file as in `03_Simulation/cloud/api/db.py`. Keep both identical.

Settings come from environment variables (see docker-compose.yml): MQTT_USER, MQTT_PASS,
CLOUD_URL, CLOUD_TOKEN, DB_PATH. No password in the code.

Known limits
- the Edge numbers its events ev-0001, ev-0002... again after every reboot, and the database
  ignores an id it already has: after a reboot, new events can be dropped. Fix in the firmware:
  put the time or a random part in the id.
- if a send succeeds but the answer is lost, the same measures can be saved twice.

## Model deployment (task 6.4)
`model_deploy.py` asks the Cloud API for the latest model (GET /api/modele/latest) and publishes
its description (version, F1, size, date, sha256, download url) as a retained QoS 1 message on
`m2i2a/equipe04/edge/commande/modele`. The Edge reads it when it connects; the dashboard shows it.
The model file itself is served by GET /api/modele/<version>/fichier.
