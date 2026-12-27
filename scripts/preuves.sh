#!/bin/bash
# Proof for 5.1 (database) and 6.4 (model deployment).
# Before: docker compose up -d, and fake data running for about 1 minute
# (simulate_edge.py, then a few events and simulate_fog.py).
source <(sed 's/\r$//' .env)
DIR=03_Simulation/preuves
mkdir -p $DIR/5.1 $DIR/6.4

{
echo "===== PREUVE 5.1 - base de donnees ($(date '+%Y-%m-%d %H:%M:%S')) ====="
echo; echo "== 1. Services"
docker compose ps fog_sync api
echo; echo "== 2. Base locale du Fog (tampon)"
docker compose exec -T fog_sync python - <<'PY'
import sqlite3
c = sqlite3.connect("/data/fog_buffer.db")
q = lambda s: c.execute(s).fetchone()[0]
print("mesures    : total", q("select count(*) from mesures"), "| pas encore envoyees", q("select count(*) from mesures where synced=0"))
print("evenements : total", q("select count(*) from evenements"), "| pas encore envoyes", q("select count(*) from evenements where synced=0"))
print("derniers evenements (ts, type, niveau, source) :")
for r in c.execute("select ts,type,niveau,source from evenements order by ts desc limit 5"): print("  ", r)
PY
echo; echo "== 3. Base du Cloud (apres synchronisation)"
docker compose exec -T api python - <<'PY'
import sqlite3
c = sqlite3.connect("/data/lumiguard.db")
q = lambda s: c.execute(s).fetchone()[0]
print("mesures    : total", q("select count(*) from mesures"))
print("evenements : total", q("select count(*) from evenements"))
print("derniers evenements (ts, type, niveau, source) :")
for r in c.execute("select ts,type,niveau,source from evenements order by ts desc limit 5"): print("  ", r)
PY
echo; echo "== 4. Journal de la synchronisation Fog -> Cloud"
docker compose logs fog_sync --tail 8
echo; echo "== 5. API : derniers evenements"
curl -s -H "X-API-Token: $API_TOKEN" "http://localhost:8000/api/evenements?limit=3"; echo
} 2>&1 | tee $DIR/5.1/preuve_5.1.txt

{
echo "===== PREUVE 6.4 - deploiement du modele ($(date '+%Y-%m-%d %H:%M:%S')) ====="
echo; echo "== 1. Cloud : modele enregistre (API /api/modele/latest)"
curl -s -H "X-API-Token: $API_TOKEN" http://localhost:8000/api/modele/latest; echo
echo; echo "== 2. Fog : message conserve publie sur edge/commande/modele"
docker compose exec -T mosquitto mosquitto_sub -h localhost -u fog -P "$FOG_PASSWORD" -t m2i2a/equipe04/edge/commande/modele -C 1 -W 5
echo; echo "== 3. Journal du service model_deploy"
docker compose logs model_deploy --tail 5
echo; echo "== 4. Fichier du modele telecharge par l'API (debut)"
curl -s -H "X-API-Token: $API_TOKEN" http://localhost:8000/api/modele/v1.0/fichier | head -8
} 2>&1 | tee $DIR/6.4/preuve_6.4.txt
