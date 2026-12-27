import json
import os
import time
import urllib.request

import paho.mqtt.client as mqtt

PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "m2i2a/equipe04/")
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "fog")
MQTT_PASS = os.getenv("MQTT_PASS", "")
CLOUD_URL = os.getenv("CLOUD_URL", "http://api:8000/api")
CLOUD_TOKEN = os.getenv("CLOUD_TOKEN", "")
TOPIC = PREFIX + "edge/commande/modele"


def dernier_modele():
    req = urllib.request.Request(CLOUD_URL + "/modele/latest",
                                 headers={"X-API-Token": CLOUD_TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.load(r)
    except Exception:
        return None


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="lumiguard-fog-model")
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    client.connect_async(MQTT_HOST, MQTT_PORT)
    client.loop_start()
    derniere_version, dernier_envoi = None, 0
    print("[MODELE] surveille l'API", flush=True)
    while True:
        m = dernier_modele()
        if m and client.is_connected() and (m["version"] != derniere_version
                                           or time.time() - dernier_envoi > 300):
            msg = {"version": m["version"], "couche": m["couche"], "fichier": m["fichier"],
                   "f1": m["f1"], "taille_ko": m["taille_ko"], "date": m["date"],
                   "sha256": m.get("sha256"),
                   "url": f"/api/modele/{m['version']}/fichier"}
            client.publish(TOPIC, json.dumps(msg), qos=1, retain=True).wait_for_publish()
            if m["version"] != derniere_version:
                print(f"[MODELE] publie {m['version']} (F1 {m['f1']}) sur {TOPIC}", flush=True)
            derniere_version, dernier_envoi = m["version"], time.time()
        time.sleep(15)


if __name__ == "__main__":
    main()
