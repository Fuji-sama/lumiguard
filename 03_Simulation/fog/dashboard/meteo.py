import json
import os
import time
import unicodedata
import urllib.parse
import urllib.request

URL = os.getenv("METEO_URL", "https://api.open-meteo.com/v1/forecast")
LAT = os.getenv("METEO_LAT", "36.7169")
LON = os.getenv("METEO_LON", "4.0497")
LIEU = os.getenv("METEO_LIEU", "Tizi Ouzou")

MOTS = ["meteo", "weather", "pluie", "pleut", "rain", "vent", "wind", "neige", "snow",
        "soleil", "sunny", "dehors", "outside", "parapluie", "umbrella", "orage", "storm",
        "temps qu", "quel temps", "forecast", "demain", "tomorrow"]

CODES = {0: "ciel degage", 1: "plutot degage", 2: "partiellement nuageux", 3: "couvert",
         45: "brouillard", 48: "brouillard givrant", 51: "bruine legere", 53: "bruine",
         55: "bruine forte", 56: "bruine verglacante", 57: "bruine verglacante",
         61: "pluie legere", 63: "pluie", 65: "pluie forte", 66: "pluie verglacante",
         67: "pluie verglacante", 71: "neige legere", 73: "neige", 75: "neige forte",
         77: "grains de neige", 80: "averses legeres", 81: "averses", 82: "averses violentes",
         85: "averses de neige", 86: "averses de neige", 95: "orage",
         96: "orage avec grele", 99: "orage violent avec grele"}

_cache = {"t": 0.0, "texte": None}


def norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def besoin(textes):
    q = norm(" ".join(textes))
    return any(m in q for m in MOTS) or "طقس" in q or "مطر" in q


def _at(liste, i):
    try:
        return liste[i]
    except (IndexError, TypeError):
        return None


def meteo_texte():
    if _cache["texte"] and time.time() - _cache["t"] < 600:
        return _cache["texte"]
    params = urllib.parse.urlencode({
        "latitude": LAT, "longitude": LON, "timezone": "auto", "forecast_days": 3,
        "current": "temperature_2m,weather_code,wind_speed_10m,precipitation",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
    })
    try:
        with urllib.request.urlopen(f"{URL}?{params}", timeout=6) as r:
            data = json.load(r)
        cur = data["current"]
        txt = (f"Meteo a {LIEU} : maintenant {cur.get('temperature_2m')} C, "
               f"{CODES.get(cur.get('weather_code'), 'temps inconnu')}, "
               f"vent {cur.get('wind_speed_10m')} km/h, pluie {cur.get('precipitation')} mm.")
        jours = data.get("daily", {})
        for i, nom in enumerate(["aujourd'hui", "demain", "apres-demain"]):
            if _at(jours.get("time"), i) is None:
                break
            txt += (f" {nom} : {CODES.get(_at(jours.get('weather_code'), i), '?')}, "
                    f"{_at(jours.get('temperature_2m_min'), i)} a {_at(jours.get('temperature_2m_max'), i)} C, "
                    f"risque de pluie {_at(jours.get('precipitation_probability_max'), i)} %.")
    except Exception:
        return None
    _cache["t"], _cache["texte"] = time.time(), txt
    return txt
