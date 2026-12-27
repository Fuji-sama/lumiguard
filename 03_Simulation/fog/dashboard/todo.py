import json
import os
from pathlib import Path

CANDIDATS = [Path(os.getenv("TODO_FILE", "/data/todo.json")),
             Path(__file__).with_name("todo.json")]


def chemin():
    for p in CANDIDATS:
        try:
            p.parent.mkdir(parents=True, exist_ok=True)
            if os.access(p.parent, os.W_OK):
                return p
        except OSError:
            continue
    return CANDIDATS[-1]


def load():
    try:
        data = json.loads(chemin().read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save(items):
    chemin().write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")


def add(texte):
    items = load()
    item = {"id": max([t["id"] for t in items], default=0) + 1, "texte": texte, "fait": False}
    items.append(item)
    save(items)
    return item


def set_done(i, fait=True):
    items = load()
    for t in items:
        if t["id"] == i:
            t["fait"] = bool(fait)
            save(items)
            return t
    return None


def delete(i):
    items = load()
    for t in items:
        if t["id"] == i:
            save([x for x in items if x["id"] != i])
            return t
    return None
