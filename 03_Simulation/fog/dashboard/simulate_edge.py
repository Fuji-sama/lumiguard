import os
import sys
import json
import time
import random
import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "mosquitto")
PORT = int(os.getenv("MQTT_PORT", "1883"))
PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "m2i2a/equipe04/")

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.username_pw_set("edge", os.getenv("EDGE_PASSWORD"))
c.connect(HOST, PORT)
c.loop_start()


def now():
    return int(time.time() * 1000)


LAMPES_FILE = "/tmp/lampes.json"
LAMPES = {"cuisine": 1, "salle_de_bain": 0, "chambre1": 1, "chambre2": 0, "hall": 1}


def lire_lampes():
    try:
        return json.load(open(LAMPES_FILE))
    except Exception:
        return LAMPES


# usage : python simulate_edge.py lampe chambre1 off
if len(sys.argv) == 4 and sys.argv[1] == "lampe":
    etat = lire_lampes()
    etat[sys.argv[2]] = 1 if sys.argv[3] == "on" else 0
    json.dump(etat, open(LAMPES_FILE, "w"))
    print("lampes :", etat)
    sys.exit()

pic = len(sys.argv) > 1 and sys.argv[1] == "pic"

if len(sys.argv) > 1 and not pic:
    # un seul evenement : python simulate_edge.py gaz
    c.publish(PREFIX + "edge/evenements",
              json.dumps({"id": f"sim-{now()}", "ts": now(), "type": sys.argv[1],
                          "niveau": "haut" if sys.argv[1] in ("gaz", "incendie", "effraction") else "info"}), qos=1).wait_for_publish()
    print("evenement envoye :", sys.argv[1])
else:
    gaz, temp = (310, 24.5) if pic else (180, 24.5)
    print("mesures envoyees chaque seconde (Ctrl+C pour arreter)")
    while True:
        gaz += random.randint(-3, 3) if pic else random.randint(-8, 8)
        temp += random.uniform(-0.2, 0.2)
        m = {"ts": now(), "vib_rms": round(random.uniform(0.05, 0.2), 2),
             "son": random.randint(280, 340), "pir": random.choice([0, 0, 0, 1]),
             "gaz": gaz, "temp": round(temp, 1), "mode": "maison", "capteur_ok": True,
             "lampes": lire_lampes()}
        c.publish(PREFIX + "edge/capteurs", json.dumps(m), qos=0)
        time.sleep(1)
