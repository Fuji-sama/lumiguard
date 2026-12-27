import os
import sys
import json
import time
import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "mosquitto")
PORT = int(os.getenv("MQTT_PORT", "1883"))
PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "m2i2a/equipe04/")

# usage : python simulate_fog.py reconnu Sara
#         decisions : reconnu, ouvert, inconnu, refuse
decision = sys.argv[1] if len(sys.argv) > 1 else "reconnu"
nom = sys.argv[2] if len(sys.argv) > 2 else None

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.username_pw_set("fog", os.getenv("FOG_PASSWORD"))
c.connect(HOST, PORT)
c.loop_start()
msg = {"ts": int(time.time() * 1000), "decision": decision}
if nom:
    msg["nom"] = nom
c.publish(PREFIX + "fog/resultats", json.dumps(msg), qos=1).wait_for_publish()
print("decision envoyee :", msg)
