import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_DB_PATH = Path("lumiguard.db")


def get_connection(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db(db_path: Path | str = DEFAULT_DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS mesures (
                id     INTEGER PRIMARY KEY AUTOINCREMENT,
                ts     INTEGER NOT NULL,
                vib    REAL,
                son    INTEGER,
                gaz    INTEGER,
                pir    INTEGER,
                temp   REAL,
                mode   TEXT DEFAULT 'maison',
                ok     INTEGER DEFAULT 1,
                synced INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS evenements (
                id     TEXT PRIMARY KEY,
                ts     INTEGER NOT NULL,
                type   TEXT NOT NULL,
                niveau TEXT NOT NULL,
                source TEXT DEFAULT 'edge',
                detail TEXT,
                synced INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS modeles (
                version   TEXT PRIMARY KEY,
                couche    TEXT NOT NULL,
                fichier   TEXT NOT NULL,
                f1        REAL,
                taille_ko REAL,
                date      TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_mesures_ts ON mesures(ts);
            CREATE INDEX IF NOT EXISTS idx_mesures_synced ON mesures(synced);
            CREATE INDEX IF NOT EXISTS idx_evenements_ts ON evenements(ts);
            """
        )


def insert_mesure(payload: Dict[str, Any], db_path: Path | str = DEFAULT_DB_PATH) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO mesures (ts, vib, son, gaz, pir, temp, mode, ok, synced)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                int(payload.get("ts", 0)),
                float(payload.get("vib_rms", payload.get("vib", 0.0))),
                int(payload.get("son", 0)),
                int(payload.get("gaz", 0)),
                int(payload.get("pir", 0)),
                float(payload.get("temp", 0.0)),
                str(payload.get("mode", "maison")),
                1 if payload.get("capteur_ok", payload.get("ok", True)) else 0,
            ),
        )
        return int(cur.lastrowid)


def insert_evenement(
    payload: Dict[str, Any],
    source: str = "edge",
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    ev_id = str(payload.get("id", f"{source}-{payload.get('ts', 0)}"))
    detail = payload.get("detail")
    if detail is None:
        detail = json.dumps(payload, ensure_ascii=False)

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO evenements (id, ts, type, niveau, source, detail, synced)
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (
                ev_id,
                int(payload.get("ts", 0)),
                str(payload.get("type", "inconnu")),
                str(payload.get("niveau", "info")),
                source,
                str(detail),
            ),
        )


def register_modele(
    version: str,
    couche: str,
    fichier: str,
    f1: float,
    taille_ko: float,
    date_iso: str,
    db_path: Path | str = DEFAULT_DB_PATH,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO modeles (version, couche, fichier, f1, taille_ko, date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (version, couche, fichier, f1, taille_ko, date_iso),
        )


def get_unsynced_mesures(limit: int = 100, db_path: Path | str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, ts, vib, son, gaz, pir, temp, mode, ok FROM mesures WHERE synced = 0 ORDER BY id ASC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def mark_mesures_synced(ids: List[int], db_path: Path | str = DEFAULT_DB_PATH) -> None:
    if not ids:
        return
    placeholders = ",".join("?" for _ in ids)
    with get_connection(db_path) as conn:
        conn.execute(f"UPDATE mesures SET synced = 1 WHERE id IN ({placeholders})", ids)


def get_unsynced_evenements(limit: int = 50, db_path: Path | str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, ts, type, niveau, source, detail FROM evenements WHERE synced = 0 ORDER BY ts ASC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def mark_evenements_synced(ids: List[str], db_path: Path | str = DEFAULT_DB_PATH) -> None:
    if not ids:
        return
    placeholders = ",".join("?" for _ in ids)
    with get_connection(db_path) as conn:
        conn.execute(f"UPDATE evenements SET synced = 1 WHERE id IN ({placeholders})", ids)


def get_recent_evenements(limit: int = 20, db_path: Path | str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, ts, type, niveau, source, detail FROM evenements ORDER BY ts DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def purge_old_mesures(keep_last: int = 10000, db_path: Path | str = DEFAULT_DB_PATH) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            DELETE FROM mesures
            WHERE synced = 1
              AND id NOT IN (
                  SELECT id FROM mesures ORDER BY id DESC LIMIT ?
              )
            """,
            (keep_last,),
        )
        return cur.rowcount


if __name__ == "__main__":
    init_db()
    insert_mesure({"ts": 1000, "vib_rms": 0.12, "son": 310, "pir": 0, "gaz": 180, "temp": 24.5, "mode": "maison", "capteur_ok": True})
    insert_evenement({"id": "ev-test-0001", "ts": 1050, "type": "frappe", "niveau": "info", "gaz": 180, "temp": 24.5})
    register_modele("v1.0", "edge", "model_rf.h", 0.93, 18.4, "2026-12-22")
    print(get_recent_evenements())