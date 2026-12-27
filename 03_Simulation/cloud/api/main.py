import os
import json
import hashlib
import urllib.request
from datetime import date
from pathlib import Path

from fastapi import Body, FastAPI, Header, HTTPException
from fastapi.responses import PlainTextResponse

from db import (init_db, insert_mesure, insert_evenement, get_recent_evenements,
                get_connection, register_modele)

TOKEN = os.getenv("API_TOKEN")
DB = Path(os.getenv("DB_PATH", "/data/lumiguard.db"))

LLM_BASE = os.getenv("LLM_BASE_URL", "").rstrip("/")
LLM_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "auto")
LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "75"))

SYSTEM = (
    "Tu es ZINA IA, l'assistant d'une maison connectee pour personnes sourdes. "
    "Tu peux discuter normalement et repondre aux questions generales. "
    "Reponds dans la langue de la question, en 1 a 4 phrases courtes et simples. "
    "Pour tout ce qui concerne la maison, utilise uniquement le CONTEXTE fourni et "
    "n'invente jamais une information sur la maison; si elle manque, dis-le. "
    "Le CONTEXTE contient aussi la liste de taches de l'utilisateur et parfois la meteo; "
    "si la meteo n'y est pas, dis que tu n'as pas pu la recuperer. "
    "Tu peux gerer la liste de taches. Pour ajouter, terminer ou supprimer une tache, "
    "ecris ta reponse, puis a la fin une ligne par action, exactement sous cette forme : "
    'ACTION: {"action":"add_task","text":"..."} ou '
    'ACTION: {"action":"complete_task","id":N} ou ACTION: {"action":"delete_task","id":N} '
    "(N = l'identifiant entre crochets dans la liste). "
    "N'affirme jamais avoir modifie la liste sans ecrire la ligne ACTION. "
    "En cas de gaz ou d'incendie, conseille d'evacuer et d'appeler la protection civile."
)

app = FastAPI()
init_db(DB)

MODELS_DIR = Path(os.getenv("MODELS_DIR", "/models"))
METRICS_FILE = Path(os.getenv("METRICS_FILE", "/metrics/metrics_wp6.json"))


def enregistrer_modele_edge():
    fichier = MODELS_DIR / "model_rf.h"
    if not fichier.exists():
        return
    f1 = 0.0
    try:
        f1 = float(json.loads(METRICS_FILE.read_text())["rf_edge_8x6"]["f1_macro"])
    except Exception:
        pass
    taille = round(fichier.stat().st_size / 1024, 2)
    jour = date.fromtimestamp(fichier.stat().st_mtime).isoformat()
    register_modele("v1.0", "edge", fichier.name, f1, taille, jour, DB)


enregistrer_modele_edge()


def verif(x_api_token, authorization):
    token = x_api_token or (authorization or "").removeprefix("Bearer ").strip()
    if not TOKEN or token != TOKEN:
        raise HTTPException(401, "token invalide")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/mesures")
def mesures(body: dict = Body(...), x_api_token: str = Header(None),
            authorization: str = Header(None)):
    verif(x_api_token, authorization)
    items = body.get("items", [body])
    try:
        for it in items:
            insert_mesure(it, DB)
    except (ValueError, TypeError) as e:
        raise HTTPException(422, f"mesure invalide : {e}")
    return {"status": "ok", "recues": len(items)}


@app.post("/api/evenements")
def evenements(body: dict = Body(...), x_api_token: str = Header(None),
               authorization: str = Header(None)):
    verif(x_api_token, authorization)
    items = body.get("items", [body])
    try:
        for it in items:
            insert_evenement(it, source=it.get("source", "edge"), db_path=DB)
    except (ValueError, TypeError) as e:
        raise HTTPException(422, f"evenement invalide : {e}")
    return {"status": "ok", "recus": len(items)}


@app.get("/api/evenements")
def liste_evenements(limit: int = 20, x_api_token: str = Header(None),
                     authorization: str = Header(None)):
    verif(x_api_token, authorization)
    return get_recent_evenements(limit, DB)


def _sha(nom):
    try:
        return hashlib.sha256((MODELS_DIR / nom).read_bytes()).hexdigest()
    except OSError:
        return None


@app.get("/api/modele/latest")
def modele(x_api_token: str = Header(None), authorization: str = Header(None)):
    verif(x_api_token, authorization)
    with get_connection(DB) as conn:
        row = conn.execute("SELECT * FROM modeles ORDER BY date DESC, version DESC LIMIT 1").fetchone()
    if row is None:
        raise HTTPException(404, "pas de modele")
    out = dict(row)
    out["sha256"] = _sha(out["fichier"])
    return out


@app.get("/api/modele/{version}/fichier", response_class=PlainTextResponse)
def modele_fichier(version: str, x_api_token: str = Header(None),
                   authorization: str = Header(None)):
    verif(x_api_token, authorization)
    with get_connection(DB) as conn:
        row = conn.execute("SELECT fichier FROM modeles WHERE version = ?", (version,)).fetchone()
    if row is None or Path(row["fichier"]).name != row["fichier"]:
        raise HTTPException(404, "modele inconnu")
    chemin = MODELS_DIR / row["fichier"]
    if not chemin.exists():
        raise HTTPException(404, "fichier absent")
    return chemin.read_text(encoding="utf-8", errors="replace")


@app.post("/api/assistant")
def assistant(q: dict = Body(...), x_api_token: str = Header(None),
              authorization: str = Header(None)):
    verif(x_api_token, authorization)
    question = str(q.get("question", ""))[:500]
    contexte = str(q.get("contexte", ""))[:4000]
    if not LLM_BASE or not LLM_KEY or LLM_KEY == "changeme":
        raise HTTPException(503, "modele IA non configure")
    historique = []
    for m in (q.get("historique") or [])[-8:]:
        if isinstance(m, dict) and m.get("role") in ("user", "assistant"):
            historique.append({"role": m["role"], "content": str(m.get("content", ""))[:800]})
    payload = {
        "model": LLM_MODEL,
        "messages": [{"role": "system", "content": SYSTEM}] + historique + [
            {"role": "user", "content": f"CONTEXTE (etat actuel de la maison) :\n{contexte}\n\nQUESTION : {question}"},
        ],
        "max_tokens": 300,
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        LLM_BASE + "/chat/completions", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + LLM_KEY})
    try:
        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as r:
            data = json.load(r)
        texte = (data["choices"][0]["message"]["content"] or "").strip()
    except Exception as e:
        raise HTTPException(502, f"modele IA indisponible : {type(e).__name__}")
    if not texte:
        raise HTTPException(502, "modele IA : reponse vide")
    return {"answer": texte, "source": "llm"}
