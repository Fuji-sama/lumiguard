#!/bin/bash
# Security tests of the local broker. Run from the project root after: docker compose up -d
source <(sed 's/\r$//' .env)
P=m2i2a/equipe04
C=${C-docker compose exec -T mosquitto}
FAIL=0
check() { if echo "$3" | grep -qi -- "$2"; then echo "PASS  $1"; else echo "FAIL  $1 -> $3"; FAIL=1; fi; }
pub() { $C mosquitto_pub -h localhost -V 5 -q 1 "$@" 2>&1; }

check "1 anonymous refused" "not authori" "$(pub -t $P/edge/capteurs -m x)"
check "2 wrong password refused" "not authori\|bad user" "$(pub -u edge -P wrong-$$ -t $P/edge/capteurs -m x)"

$C mosquitto_sub -h localhost -u fog -P "$FOG_PASSWORD" -t $P/edge/evenements -C 1 -W 5 > /tmp/t3 &
sleep 1
pub -u edge -P "$EDGE_PASSWORD" -t $P/edge/evenements -m "{\"ts\":$(date +%s)000,\"type\":\"frappe\",\"id\":\"test-$$\"}"
wait
check "3 edge -> fog delivered" "frappe" "$(cat /tmp/t3)"

check "4 edge cannot open the lock" "not authori" "$(pub -u edge -P "$EDGE_PASSWORD" -t $P/fog/commande/serrure -m ouvrir)"
check "5 dashboard is read-only" "not authori" "$(pub -u dashboard -P "$DASHBOARD_PASSWORD" -t $P/fog/commande/serrure -m ouvrir)"

$C mosquitto_sub -h localhost -u edge -P "$EDGE_PASSWORD" -t $P/fog/commande/serrure -C 1 -W 5 > /tmp/t6 &
sleep 1
pub -u fog -P "$FOG_PASSWORD" -t $P/fog/commande/serrure -m fermer
wait
check "6 fog can command the lock" "fermer" "$(cat /tmp/t6)"
exit $FAIL
