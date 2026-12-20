#!/bin/bash
source .env
P=m2i2a/equipe04
C="docker compose exec -T mosquitto"

echo "test 1: anonymous"
$C mosquitto_pub -h localhost -t $P/edge/capteurs -m '{"test":1}' 2>&1 | tail -1

echo "test 2: edge -> fog"
$C mosquitto_sub -h localhost -u fog -P "$FOG_PASSWORD" -t $P/edge/evenements -C 1 -W 5 &
sleep 1
$C mosquitto_pub -h localhost -u edge -P "$EDGE_PASSWORD" -t $P/edge/evenements -q 1 -m "{\"ts\":$(date +%s%3N),\"event\":\"frappe\"}"
wait

echo "test 3: edge tries the lock topic"
$C mosquitto_sub -h localhost -u fog -P "$FOG_PASSWORD" -t $P/fog/commande/serrure -C 1 -W 3 &
sleep 1
$C mosquitto_pub -h localhost -u edge -P "$EDGE_PASSWORD" -t $P/fog/commande/serrure -q 1 -m ouvrir
wait
