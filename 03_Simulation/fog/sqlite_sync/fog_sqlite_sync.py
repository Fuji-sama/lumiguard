import json
import os
import time
from pathlib import Path

import paho.mqtt.client as mqtt
import requests

from db import (
    get_unsynced_evenements,
    get_unsynced_mesures,
    init_db,
    insert_evenement,
    insert_mesure,
    mark_evenements_synced,
    mark_mesures_synced,
    purge_old_mesures,
)

PREFIX = "m2i2a/equipe04"
DB_PATH = Path(os.getenv("DB_PATH", "fog_buffer.db"))
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "fog04")
MQTT_PASS = os.getenv("MQTT_PASS", "")
CLOUD_URL = os.getenv("CLOUD_URL", "http://cloud-api:8000/api")
CLOUD_TOKEN = os.getenv("CLOUD_TOKEN", "")
SYNC_INTERVAL_S = 10


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[MQTT] Connecte ({reason_code})")
    client.subscribe(f"{PREFIX}/edge/capteurs", qos=0)
    client.subscribe(f"{PREFIX}/edge/evenements", qos=1)
    client.subscribe(f"{PREFIX}/fog/resultats", qos=1)


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except Exception as exc:
        print(f"[WARN] JSON invalide sur {msg.topic}: {exc}")
        return

    if msg.topic.endswith("/edge/capteurs"):
        insert_mesure(payload, DB_PATH)
    elif msg.topic.endswith("/edge/evenements"):
        insert_evenement(payload, source="edge", db_path=DB_PATH)
        print(f"[DB] Evenement: {payload.get('type')} ({payload.get('id')})")
    elif msg.topic.endswith("/fog/resultats"):
        payload.setdefault("type", payload.get("decision", "inconnu"))
        insert_evenement(payload, source="fog", db_path=DB_PATH)


def sync_to_cloud() -> None:
    headers = {"Authorization": f"Bearer {CLOUD_TOKEN}"} if CLOUD_TOKEN else {}

    mesures = get_unsynced_mesures(limit=100, db_path=DB_PATH)
    if mesures:
        try:
            r = requests.post(f"{CLOUD_URL}/mesures", json={"items": mesures}, headers=headers, timeout=5)
            if r.ok:
                mark_mesures_synced([m["id"] for m in mesures], DB_PATH)
                print(f"[SYNC] {len(mesures)} mesures")
        except requests.RequestException:
            pass

    evenements = get_unsynced_evenements(limit=50, db_path=DB_PATH)
    if evenements:
        try:
            r = requests.post(f"{CLOUD_URL}/evenements", json={"items": evenements}, headers=headers, timeout=5)
            if r.ok:
                mark_evenements_synced([e["id"] for e in evenements], DB_PATH)
                print(f"[SYNC] {len(evenements)} evenements")
        except requests.RequestException:
            pass

    purge_old_mesures(keep_last=10000, db_path=DB_PATH)


def main():
    init_db(DB_PATH)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="lumiguard-fog-db")
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_start()

    print(f"[FOG-DB] {DB_PATH}")
    try:
        while True:
            time.sleep(SYNC_INTERVAL_S)
            sync_to_cloud()
    except KeyboardInterrupt:
        print("\n[FOG-DB] Arret.")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()