import os
import json
import sqlite3
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

TOKEN = os.getenv("API_TOKEN")
DB = "/data/lumiguard.db"
MODEL = "/data/model_latest.json"

app = FastAPI()


def verif(token):
    if not TOKEN or token != TOKEN:
        raise HTTPException(401, "token invalide")


class Mesure(BaseModel):
    ts: int
    vib_rms: float
    son: int
    pir: int
    gaz: int
    temp: float
    mode: str
    capteur_ok: bool


class Question(BaseModel):
    question: str


@app.post("/api/mesures")
def mesures(m: Mesure, x_api_token: str = Header(None)):
    verif(x_api_token)
    con = sqlite3.connect(DB)
    con.execute("create table if not exists mesures (ts integer, data text)")
    con.execute("insert into mesures values (?, ?)", (m.ts, m.model_dump_json()))
    con.commit()
    con.close()
    return {"status": "ok"}


@app.get("/api/modele/latest")
def modele(x_api_token: str = Header(None)):
    verif(x_api_token)
    if not os.path.exists(MODEL):
        raise HTTPException(404, "pas de modele")
    return json.load(open(MODEL))


@app.post("/api/assistant")
def assistant(q: Question, x_api_token: str = Header(None)):
    verif(x_api_token)
    return {"answer": "todo: " + q.question}
