# Tableau de bord (task 5.2)

Streamlit, reads MQTT as user `dashboard` (read only). http://localhost:8501

Pages
- main page: layers (Edge/Fog/Cloud), alerts, sensors, door decisions, AI model (to connect)
- Supervision IA: compares sensors with their average and writes a message when something is off
- Ma journee: demo with fake data (emails, tasks, appointments)

Fake data (the Edge is not built yet)
- sensors: `docker compose exec dashboard python simulate_edge.py`
- gas peak: stop it, then `docker compose exec dashboard python simulate_edge.py pic`
- one event: `docker compose exec dashboard python simulate_edge.py gaz`
  (frappe, sonnette, gaz, incendie, effraction)
- door decision: `docker compose exec dashboard python simulate_fog.py reconnu Sara`
  (reconnu, ouvert, inconnu, refuse)

Message format expected from the Fog on `fog/resultats` (to agree with the Fog code):
`{"ts": 1731657600123, "decision": "reconnu", "nom": "Sara"}`

Assistant page (3_Assistant)
- text bar, quick question buttons, and a microphone (Whisper, runs on the Fog)
- the first voice question downloads the Whisper model (needs internet once, saved in a volume)
- WHISPER_MODEL in docker-compose.yml: base (default), small is better for Arabic but slower
- answers come from the live data (gas, temperature, door, alerts); e-mails, tasks and
  appointments are fake demo data

Lamps by room
- the Edge sends the lamp states inside the sensor message (edge/capteurs), field "lampes":
  `"lampes": {"cuisine": 1, "salle_de_bain": 0, "chambre1": 1, "chambre2": 0, "hall": 1}`
- fake change: `docker compose exec dashboard python simulate_edge.py lampe chambre1 off`
  (rooms: cuisine, salle_de_bain, chambre1, chambre2, hall; on / off)

To-do list and weather (Assistant page)
- the assistant can add, finish and delete tasks (todo.py, saved in /data/todo.json in the dashboard volume)
- weather comes from Open-Meteo (free, no key) only when the question is about the weather;
  place set with METEO_LAT / METEO_LON / METEO_LIEU (default Tizi Ouzou); needs internet
- microphone: the mic icon inside the text bar (Whisper, on the Fog)
