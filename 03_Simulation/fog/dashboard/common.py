import os
import json
import time
import html
import threading
import urllib.request
from collections import deque
from datetime import datetime

import streamlit as st
import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "mosquitto")
PORT = int(os.getenv("MQTT_PORT", "1883"))
PREFIX = os.getenv("MQTT_TOPIC_PREFIX", "m2i2a/equipe04/")
PASSWORD = os.getenv("DASHBOARD_PASSWORD")
FOG_PASSWORD = os.getenv("FOG_PASSWORD", "")
API_URL = os.getenv("API_URL", "http://api:8000")
API_TOKEN = os.getenv("API_TOKEN", "")

# seuils d'exemple, a regler avec le firmware
PIECES = [
    ("cuisine", "Cuisine"),
    ("salle_de_bain", "Salle de bain"),
    ("chambre1", "Chambre 1"),
    ("chambre2", "Chambre 2"),
    ("hall", "Hall"),
]

GAZ_SEUIL = 2500
TEMP_SEUIL = 50

EVENTS = {
    "frappe": ("Quelqu'un frappe a la porte", "#2ea043", "🚪"),
    "sonnette": ("Sonnette", "#2ea043", "🔔"),
    "gaz": ("Fuite de gaz", "#f85149", "☣️"),
    "incendie": ("Incendie", "#f85149", "🔥"),
    "effraction": ("Effraction", "#f85149", "🚨"),
    "rodeur": ("Rodeur", "#d29922", "👤"),
}

DECISIONS = {
    "reconnu": ("Visage reconnu", "#2ea043"),
    "ouvert": ("Porte ouverte", "#2ea043"),
    "inconnu": ("Inconnu : permission demandee", "#d29922"),
    "refuse": ("Refuse : porte fermee", "#f85149"),
}

CSS = """
<style>
.card {background:#161b22; border:1px solid #30363d; border-radius:12px;
       padding:14px 16px; border-left:6px solid var(--c);}
.card .l {color:#8b949e; font-size:0.85rem;}
.card .v {font-size:2rem; font-weight:700; line-height:1.2;}
.card .n {color:var(--c); font-size:0.85rem;}
.banner {border-radius:12px; padding:18px 22px; font-size:1.5rem; font-weight:700;
         color:white; background:var(--c);}
.banner small {font-weight:400; opacity:0.9; font-size:1rem;}
.calme {border-radius:12px; padding:18px 22px; background:#161b22;
        border:1px solid #30363d; color:#8b949e; font-size:1.2rem;}
.lamp {display:inline-block; width:46px; height:46px; border-radius:50%;
       margin-right:12px; background:var(--c); box-shadow:0 0 18px var(--c);}
.ev {display:flex; gap:12px; align-items:center; padding:8px 12px; margin-bottom:6px;
     background:#161b22; border-radius:8px; border-left:5px solid var(--c);}
.ev .t {color:#8b949e; font-family:monospace;}
.pill {padding:3px 12px; border-radius:20px; font-size:0.85rem; color:white;
       background:var(--c);}
.layer {display:inline-block; margin-left:18px; font-size:1.05rem;}
.dot {display:inline-block; width:12px; height:12px; border-radius:50%;
      background:var(--c); margin-right:6px;}
</style>
"""

# donnees fictives (page "Ma journee" et assistant)
EMAILS = [
    ("Dr. Djerbi", "Confirmation de la demo"),
    ("Elyamine", "Rapport : section securite"),
    ("Djamel", "Firmware pret a tester"),
]
TACHES = [
    ("Mettre a jour le Gantt", False),
    ("Tester R10 avec Djamel", False),
    ("Pousser la preuve 4.1 / 4.2", True),
]
RDV = [
    ("10:00", "Reunion d'equipe"),
    ("15:00", "Essai du banc de mesure"),
    ("18:30", "Revision du rapport"),
]

_api = {"t": 0, "ok": False}


@st.cache_resource
def start_mqtt():
    d = {
        "telemetry": deque(maxlen=3600),
        "events": deque(maxlen=200),
        "autres": deque(maxlen=200),
        "modele": None,
        "connected": False,
        "lock": threading.Lock(),
    }

    def on_connect(c, userdata, flags, rc, props=None):
        d["connected"] = (rc == 0)
        if rc == 0:
            c.subscribe(PREFIX + "#", qos=1)

    def on_disconnect(c, userdata, flags, rc, props=None):
        d["connected"] = False

    def on_message(c, userdata, msg):
        topic = msg.topic[len(PREFIX):]
        try:
            data = json.loads(msg.payload.decode())
            if not isinstance(data, dict):
                data = {"texte": str(data)}
        except Exception:
            data = {"texte": msg.payload.decode(errors="ignore")}
        data["_recu"] = time.time()
        with d["lock"]:
            if topic == "edge/commande/modele":
                d["modele"] = data
            elif topic == "edge/capteurs":
                if {"gaz", "temp", "vib_rms"}.issubset(data.keys()):
                    d["telemetry"].append(data)
            elif topic == "edge/evenements":
                d["events"].append(data)
            else:
                data["topic"] = topic
                d["autres"].append(data)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set("dashboard", PASSWORD)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.connect_async(HOST, PORT)
    client.loop_start()
    return d


def publish_cmd(topic_suffix, payload):
    """Publish a command to the Fog broker using the fog user (dashboard stays read-only)."""
    topic = PREFIX + topic_suffix.lstrip("/")
    if not isinstance(payload, (str, bytes)):
        payload = json.dumps(payload)
    try:
        pub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        pub.username_pw_set("fog", FOG_PASSWORD)
        pub.connect(HOST, PORT, keepalive=15)
        pub.loop_start()
        info = pub.publish(topic, payload, qos=1)
        info.wait_for_publish(timeout=3)
        ok = info.is_published()
        pub.loop_stop()
        pub.disconnect()
        return ok, "" if ok else "Publication timeout"
    except Exception as exc:
        return False, str(exc)


def api_ok():
    if time.time() - _api["t"] > 5:
        try:
            urllib.request.urlopen(API_URL + "/api/health", timeout=1)
            _api["ok"] = True
        except Exception:
            _api["ok"] = False
        _api["t"] = time.time()
    return _api["ok"]


def ts_ms(e):
    ts = e.get("ts", 0)
    if isinstance(ts, (int, float)) and ts > 1e12:
        return ts
    return e.get("_recu", time.time()) * 1000


def ev_nom(e):
    n = e.get("type") or e.get("event") or "?"
    return "effraction" if n == "choc" else n


def heure(ts):
    try:
        return datetime.fromtimestamp(ts / 1000).strftime("%H:%M:%S")
    except Exception:
        return "?"


def carte(label, valeur, note, couleur):
    return (f'<div class="card" style="--c:{couleur}"><div class="l">{label}</div>'
            f'<div class="v">{html.escape(str(valeur))}</div>'
            f'<div class="n">{note}</div></div>')


def couches(d, tele):
    edge = bool(tele) and time.time() - tele[-1].get("_recu", 0) < 5
    fog = d["connected"]
    cloud = api_ok()
    out = ""
    for nom, ok in (("Edge", edge), ("Fog", fog), ("Cloud", cloud)):
        c = "#2ea043" if ok else "#f85149"
        out += f'<span class="layer"><span class="dot" style="--c:{c}"></span>{nom}</span>'
    return out


HERE = os.path.dirname(os.path.abspath(__file__))


def logo_inline(taille=56):
    svg = open(os.path.join(HERE, "logo.svg")).read()
    return svg.replace('width="64" height="64"', f'width="{taille}" height="{taille}"')


def setup():
    st.set_page_config(page_title="ZINA IA", page_icon=os.path.join(HERE, "logo.png"),
                       layout="wide")
    st.logo(os.path.join(HERE, "logo.svg"))
    st.markdown(CSS, unsafe_allow_html=True)
    return start_mqtt()
