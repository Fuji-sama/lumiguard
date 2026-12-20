# 4.1 / 4.2 notes

- cp .env.example .env (fill passwords)
- ./scripts/setup_passwd.sh
- docker compose up -d
- ./scripts/test_mqtt.sh > 03_Simulation/preuves/test_mqtt.log
- docker compose logs mosquitto > 03_Simulation/preuves/broker.log
- API: curl -H "X-API-Token: TOKEN" http://localhost:8000/api/modele/latest
  (404 = no model yet, 401 = wrong token)
- screenshots go in this folder
