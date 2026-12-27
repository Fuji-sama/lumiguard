import json
import re
import time
import unicodedata
import urllib.request
from statistics import mean

import meteo
import todo
from common import (API_URL, API_TOKEN, PIECES, ts_ms, ev_nom, EVENTS, DECISIONS, GAZ_SEUIL, TEMP_SEUIL, EMAILS, TACHES, RDV,
                    heure, api_ok)


def norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def contient(q, mots):
    return any(m in q for m in mots)


def derniere_decision(autres):
    dec = [a for a in autres if a.get("topic") == "fog/resultats" and "decision" in a]
    return dec[-1] if dec else None


def reponse_capteur(nom, cle, unite, seuil, tele):
    vals = [t[cle] for t in tele if isinstance(t.get(cle), (int, float))]
    if not vals:
        return f"Je ne recois aucune mesure de {nom} pour le moment."
    cur, m = vals[-1], mean(vals)
    texte = f"{nom.capitalize()} : {cur}{unite} (moyenne {m:.1f}{unite}). "
    if seuil and cur >= seuil:
        return texte + f"Attention, c'est au-dessus du seuil d'alarme ({seuil}) !"
    if len(vals) >= 40 and m and abs(cur - m) / m > 0.3:
        return texte + "C'est different de d'habitude, je surveille."
    return texte + "C'est normal."


def repondre(question, d):
    q = norm(question)
    with d["lock"]:
        tele = list(d["telemetry"])
        events = list(d["events"])
        autres = list(d["autres"])

    if contient(q, ["aide", "help", "que peux", "tu sais faire"]):
        return ("Je peux te dire : qui est a la porte, s'il y a une alerte, l'etat du gaz, "
                "de la temperature, des vibrations, les lampes de chaque piece, et un resume de la maison. "
                "En demonstration, je connais aussi des e-mails, des taches et des rendez-vous fictifs.")

    if contient(q, ["lampe", "lumiere", "allume", "eclair"]):
        lampes = tele[-1].get("lampes") if tele else None
        if not isinstance(lampes, dict):
            return "Je n'ai pas d'information sur les lampes pour le moment."
        on = [nom for cle, nom in PIECES if lampes.get(cle)]
        off = [nom for cle, nom in PIECES if cle in lampes and not lampes.get(cle)]
        return ("Lampes allumees : " + (", ".join(on) if on else "aucune")
                + ". Eteintes : " + (", ".join(off) if off else "aucune") + ".")

    if contient(q, ["mail", "courrier"]):
        liste = "; ".join(f"{de} : {sujet}" for de, sujet in EMAILS)
        return f"Tu as {len(EMAILS)} e-mails non lus (donnees de demonstration) : {liste}."

    if contient(q, ["tache", "a faire", "todo", "liste"]):
        restantes = [t["texte"] for t in todo.load() if not t["fait"]]
        if not restantes:
            return "Ta liste de taches est vide."
        return f"Il te reste {len(restantes)} taches : " + "; ".join(restantes) + "."

    if contient(q, ["rendez", "agenda", "calendrier", "reunion"]):
        return ("Tes rendez-vous du jour (demonstration) : "
                + "; ".join(f"{h} {t}" for h, t in RDV) + ".")

    if contient(q, ["gaz"]):
        return reponse_capteur("le gaz", "gaz", "", GAZ_SEUIL, tele)

    if contient(q, ["temperature", "chaud", "froid", "degre"]):
        return reponse_capteur("la temperature", "temp", " °C", TEMP_SEUIL, tele)

    if contient(q, ["vibration"]):
        return reponse_capteur("la vibration", "vib_rms", "", None, tele)

    if contient(q, ["porte", "visage", "qui est", "inconnu", "sonne", "frappe"]):
        a = derniere_decision(autres)
        if a:
            texte, _ = DECISIONS.get(str(a.get("decision")), (str(a.get("decision")), ""))
            nom = f" ({a['nom']})" if a.get("nom") else ""
            return f"Derniere decision de la porte a {heure(ts_ms(a))} : {texte}{nom}."
        visites = [e for e in events if ev_nom(e) in ("frappe", "sonnette")]
        if visites:
            e = visites[-1]
            return (f"Derniere visite : {ev_nom(e)} a {heure(ts_ms(e))}. "
                    "Je n'ai pas encore de decision de reconnaissance du visage.")
        return "Personne n'est venu a la porte pour le moment."

    if contient(q, ["alerte", "danger", "evenement", "incident", "probleme"]):
        if not events:
            return "Aucune alerte pour le moment. Tout est calme."
        lignes = []
        for e in reversed(events[-3:]):
            n = ev_nom(e)
            texte = EVENTS.get(n, (n, "", ""))[0]
            lignes.append(f"{heure(ts_ms(e))} {texte}")
        en_cours = time.time() - ts_ms(events[-1]) / 1000 < 30
        debut = "Alerte en cours ! " if en_cours else "Pas d'alerte en cours. "
        return debut + "Dernieres alertes : " + "; ".join(lignes) + "."

    if contient(q, ["bonjour", "salut", "hello", "etat", "resume", "maison", "situation",
                    "va bien", "ca va"]):
        edge = bool(tele) and time.time() - tele[-1].get("_recu", 0) < 5
        couches = (f"Edge {'ok' if edge else 'hors ligne'}, Fog {'ok' if d['connected'] else 'hors ligne'}, "
                   f"Cloud {'ok' if api_ok() else 'hors ligne'}.")
        capteurs = ""
        if tele:
            t = tele[-1]
            capteurs = f" Gaz {t.get('gaz')}, temperature {t.get('temp')} °C."
        alerte = " Aucune alerte." if not events else (
            f" Derniere alerte : {EVENTS.get(ev_nom(events[-1]), (ev_nom(events[-1]),))[0]} "
            f"a {heure(ts_ms(events[-1]))}.")
        return "Bonjour Capitaine. " + couches + capteurs + alerte

    return ("Je n'ai pas compris. Essaie par exemple : « Qui est a la porte ? », "
            "« Y a-t-il une alerte ? » ou « Etat du gaz ». Ecris « aide » pour la liste.")


def contexte(d, avec_meteo=False):
    with d["lock"]:
        tele = list(d["telemetry"])
        events = list(d["events"])
        autres = list(d["autres"])
    lignes = []
    edge = bool(tele) and time.time() - tele[-1].get("_recu", 0) < 5
    lignes.append(f"Couches : Edge {'ok' if edge else 'hors ligne'}, "
                  f"Fog {'ok' if d['connected'] else 'hors ligne'}, Cloud ok.")
    if tele:
        t = tele[-1]
        lignes.append(f"Capteurs : gaz {t.get('gaz')} (seuil d'alarme {GAZ_SEUIL}), "
                      f"temperature {t.get('temp')} C (seuil {TEMP_SEUIL}), "
                      f"vibration {t.get('vib_rms')}, son {t.get('son')}, "
                      f"mouvement {'oui' if t.get('pir') else 'non'}, mode {t.get('mode')}.")
        lampes = t.get("lampes")
        if isinstance(lampes, dict):
            on = [nom for cle, nom in PIECES if lampes.get(cle)]
            off = [nom for cle, nom in PIECES if cle in lampes and not lampes.get(cle)]
            lignes.append("Lampes allumees : " + (", ".join(on) or "aucune")
                          + ". Eteintes : " + (", ".join(off) or "aucune") + ".")
        gaz = [x["gaz"] for x in tele if isinstance(x.get("gaz"), (int, float))]
        if len(gaz) >= 40:
            lignes.append(f"Moyenne du gaz recemment : {mean(gaz):.0f}.")
    else:
        lignes.append("Aucune mesure de capteur recue.")
    if events:
        recent = [f"{heure(ts_ms(e))} {ev_nom(e)}" for e in events[-5:]]
        lignes.append("Dernieres alertes : " + "; ".join(recent) + ".")
    else:
        lignes.append("Aucune alerte.")
    dec = [a for a in autres if a.get("topic") == "fog/resultats" and "decision" in a]
    if dec:
        recent = []
        for a in dec[-3:]:
            nom = "".join(c for c in str(a.get("nom", "")) if c.isalnum() or c == " ")[:30]
            recent.append(f"{heure(ts_ms(a))} {str(a.get('decision'))[:20]} {nom}".strip())
        lignes.append("Decisions de la porte : " + "; ".join(recent) + ".")
    mod = d.get("modele")
    if isinstance(mod, dict):
        lignes.append(f"Modele IA de l'Edge : version {mod.get('version')}, F1 {mod.get('f1')}, "
                      f"taille {mod.get('taille_ko')} Ko.")
    taches = todo.load()
    if taches:
        lignes.append("Liste de taches : " + "; ".join(
            f"[{t['id']}] {t['texte']} ({'faite' if t['fait'] else 'a faire'})" for t in taches) + ".")
    else:
        lignes.append("Liste de taches : vide.")
    lignes.append("Donnees de demonstration - e-mails : "
                  + "; ".join(f"{de} : {sujet}" for de, sujet in EMAILS)
                  + ". Rendez-vous : " + "; ".join(f"{h} {t}" for h, t in RDV) + ".")
    if avec_meteo:
        lignes.append(meteo.meteo_texte() or "Meteo : indisponible (pas de connexion internet).")
    return "\n".join(lignes)


ACTION_RE = re.compile(r"^\s*ACTION:\s*(\{.*\})\s*$", re.M)


def executer(a):
    action = a.get("action")
    if action == "add_task":
        texte = str(a.get("text", "")).strip()[:200]
        if texte:
            todo.add(texte)
            return f"✅ Tache ajoutee : {texte}"
        return None
    try:
        i = int(a.get("id"))
    except (TypeError, ValueError):
        return None
    if action == "complete_task":
        t = todo.set_done(i, True)
        return f"✅ Tache terminee : {t['texte']}" if t else f"⚠️ Tache {i} introuvable."
    if action == "delete_task":
        t = todo.delete(i)
        return f"🗑️ Tache supprimee : {t['texte']}" if t else f"⚠️ Tache {i} introuvable."
    return None


def appliquer_actions(texte):
    confirmations = []
    for m in ACTION_RE.finditer(texte):
        try:
            a = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(a, dict):
            c = executer(a)
            if c:
                confirmations.append(c)
    propre = ACTION_RE.sub("", texte)
    propre = re.sub(r"```[a-z]*\s*```", "", propre).strip()
    if confirmations:
        propre += "\n\n" + "\n".join(confirmations)
    return propre


def demander_llm(question, d, historique=None):
    historique = historique or []
    textes = [question] + [m["content"] for m in historique if m["role"] == "user"][-2:]
    body = json.dumps({"question": question,
                       "contexte": contexte(d, meteo.besoin(textes)),
                       "historique": historique}).encode()
    req = urllib.request.Request(
        API_URL + "/api/assistant", data=body,
        headers={"Content-Type": "application/json", "X-API-Token": API_TOKEN})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            reponse = json.load(r).get("answer")
    except Exception as e:
        return None, type(e).__name__
    return (appliquer_actions(reponse) if reponse else None), None
