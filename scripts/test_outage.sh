#!/bin/bash
# Outage proof: cut the Cloud API, then the broker. Run after: docker compose up -d
count() { docker compose exec -T fog_sync python -c "import sqlite3;c=sqlite3.connect('/data/fog_buffer.db');print('events waiting for the Cloud:',c.execute('select count(*) from evenements where synced=0').fetchone()[0])"; }
echo "== 1. Cloud API stopped"; docker compose stop api
docker compose exec -T dashboard python simulate_edge.py frappe
sleep 12; count
echo "== 2. Cloud API restarted"; docker compose start api
sleep 25; count
echo "== 3. Broker stopped 10 s, then restarted"
docker compose stop mosquitto; sleep 10; docker compose start mosquitto; sleep 30
docker compose logs --since 45s mosquitto fog_sync dashboard
