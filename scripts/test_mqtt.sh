#!/bin/bash
# Tests for 4.1 / 4.2. Needs: docker compose up -d, and a .env file.
# Usage: ./scripts/test_mqtt.sh | tee 03_Simulation/preuves/test_mqtt.log
source .env
P=m2i2a/equipe04
C="docker compose exec -T mosquitto"
echo "== TEST 1 (R11): anonymous access must be REFUSED =="
$C mosquitto_pub -h localhost -t $P/edge/capteurs -m '{"test":1}' 2>&1 | tail -1
echo
echo "== TEST 2: Edge -> Fog exchange must WORK =="
$C mosquitto_sub -h localhost -u fog -P "$FOG_PASSWORD" -t "$P/edge/evenements" -C 1 -W 5 &
sleep 1
$C mosquitto_pub -h localhost -u edge -P "$EDGE_PASSWORD" -t $P/edge/evenements -q 1 \
  -m "{\"ts\":$(date +%s%3N),\"event\":\"frappe\"}"
wait
echo
echo "== TEST 3 (R11): Edge sending a door command must be BLOCKED (nothing received) =="
$C mosquitto_sub -h localhost -u fog -P "$FOG_PASSWORD" -t "$P/fog/commande/serrure" -C 1 -W 3 &
sleep 1
$C mosquitto_pub -h localhost -u edge -P "$EDGE_PASSWORD" -t $P/fog/commande/serrure -q 1 -m "ouvrir"
wait || echo "-> nothing received = BLOCKED = OK"
