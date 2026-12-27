import time
import html

import pandas as pd
import streamlit as st

from common import (setup, logo_inline, PIECES, ts_ms, ev_nom, heure, carte, couches, EVENTS, DECISIONS,
                    GAZ_SEUIL, TEMP_SEUIL)

d = setup()


@st.fragment(run_every=1)
def live():
    with d["lock"]:
        tele = list(d["telemetry"])
        events = list(d["events"])
        autres = list(d["autres"])

    t1, t2 = st.columns([2, 3])
    t1.markdown('<div style="display:flex; align-items:center; gap:14px">'
                + logo_inline(56) + '<span style="font-size:2.4rem; font-weight:700">ZINA IA</span></div>',
                unsafe_allow_html=True)
    t2.markdown('<div style="text-align:right; padding-top:1.2rem">'
                + couches(d, tele) + "</div>", unsafe_allow_html=True)

    alerte = None
    alerte_live = None
    if tele:
        last_t = tele[-1]
        if isinstance(last_t.get("gaz"), (int, float)) and last_t["gaz"] >= GAZ_SEUIL:
            alerte_live = ("gaz", f"Gaz: {last_t['gaz']} (seuil {GAZ_SEUIL})")
        elif isinstance(last_t.get("temp"), (int, float)) and last_t["temp"] >= TEMP_SEUIL:
            alerte_live = ("incendie", f"Temperature: {last_t['temp']} °C (seuil {TEMP_SEUIL} °C)")

    if alerte_live:
        nom, detail = alerte_live
        texte, couleur, icone = EVENTS.get(nom, (nom, "#f85149", "⚠️"))
        st.markdown(
            f'<div class="banner" style="--c:{couleur}">{icone} '
            f'{html.escape(texte)}<br><small>{html.escape(detail)} — {heure(ts_ms(tele[-1]))}</small></div>',
            unsafe_allow_html=True)
    else:
        if events:
            e = events[-1]
            recu_s = e.get("_recu", ts_ms(e) / 1000)
            if time.time() - recu_s < 30:
                alerte = e
        if alerte:
            nom = ev_nom(alerte)
            texte, couleur, icone = EVENTS.get(nom, (nom, "#4f8cff", "ℹ️"))
            st.markdown(
                f'<div class="banner" style="--c:{couleur}">{icone} '
                f'{html.escape(texte)}<br><small>{heure(ts_ms(alerte))}</small></div>',
                unsafe_allow_html=True)
        else:
            st.markdown('<div class="calme">✅ Tout est calme</div>', unsafe_allow_html=True)

    st.write("")
    st.subheader("Lampes de la maison")
    lampes = tele[-1].get("lampes") if tele else None
    if isinstance(lampes, dict):
        cols = st.columns(len(PIECES))
        for col, (cle, nom) in zip(cols, PIECES):
            etat = lampes.get(cle)
            if etat is None:
                texte, couleur = "?", "#8b949e"
            elif etat:
                texte, couleur = "💡 Allumee", "#e3b341"
            else:
                texte, couleur = "Eteinte", "#6e7681"
            col.markdown(carte(nom, texte, "", couleur), unsafe_allow_html=True)
        nb = sum(1 for cle, _ in PIECES if lampes.get(cle))
        st.caption(f"{nb} lampe(s) allumee(s) sur {len(PIECES)}")
    else:
        st.info("Pas d'information sur les lampes pour le moment.")

    st.write("")
    st.subheader("Capteurs")
    if tele:
        t = tele[-1]
        gaz = t.get("gaz", 0)
        temp = t.get("temp", 0)
        cols = st.columns(5)
        g_ok = gaz < GAZ_SEUIL
        cols[0].markdown(carte("Gaz", gaz, "Normal" if g_ok else "DANGER",
                               "#2ea043" if g_ok else "#f85149"), unsafe_allow_html=True)
        t_ok = temp < TEMP_SEUIL
        cols[1].markdown(carte("Temperature", f"{temp} °C", "Normal" if t_ok else "Trop chaud",
                               "#2ea043" if t_ok else "#f85149"), unsafe_allow_html=True)
        cols[2].markdown(carte("Vibration", t.get("vib_rms", "-"), "RMS", "#4f8cff"),
                         unsafe_allow_html=True)
        cols[3].markdown(carte("Son", t.get("son", "-"), "niveau", "#4f8cff"),
                         unsafe_allow_html=True)
        pir = t.get("pir", 0)
        cols[4].markdown(carte("Mouvement", "Oui" if pir else "Non",
                               "PIR - mode " + html.escape(str(t.get("mode", "-"))),
                               "#d29922" if pir else "#2ea043"), unsafe_allow_html=True)
        if not t.get("capteur_ok", True):
            st.warning("Un capteur ne repond pas")

        df = pd.DataFrame(tele[-300:])
        df["heure"] = [heure(ts_ms(t)) for t in tele[-300:]]
        df = df.set_index("heure")
        st.write("")
        c1, c2, c3 = st.columns(3)
        c1.caption("Gaz")
        if "gaz" in df.columns:
            c1.area_chart(df[["gaz"]], color="#f85149", height=200)
        c2.caption("Temperature (°C)")
        if "temp" in df.columns:
            c2.area_chart(df[["temp"]], color="#d29922", height=200)
        c3.caption("Vibration")
        if "vib_rms" in df.columns:
            c3.area_chart(df[["vib_rms"]], color="#4f8cff", height=200)
    else:
        st.info("En attente des capteurs...")

    left, right = st.columns(2)

    with left:
        st.subheader("Alertes")
        if events:
            lignes = ""
            for e in reversed(events[-8:]):
                n = ev_nom(e)
                texte, couleur, icone = EVENTS.get(n, (n, "#4f8cff", "ℹ️"))
                lignes += (f'<div class="ev" style="--c:{couleur}"><span class="t">'
                           f'{heure(ts_ms(e))}</span><span class="pill">{html.escape(str(n))}'
                           f'</span><span>{icone} {html.escape(texte)}</span></div>')
            st.markdown(lignes, unsafe_allow_html=True)
        else:
            st.write("Aucune alerte pour le moment.")

    with right:
        st.subheader("Decisions de la porte")
        decisions = [a for a in autres if a.get("topic") == "fog/resultats" and "decision" in a]
        if decisions:
            lignes = ""
            for a in reversed(decisions[-8:]):
                n = str(a.get("decision"))
                texte, couleur = DECISIONS.get(n, (n, "#4f8cff"))
                nom = a.get("nom")
                if nom:
                    texte += " - " + str(nom)
                lignes += (f'<div class="ev" style="--c:{couleur}"><span class="t">'
                           f'{heure(ts_ms(a))}</span><span class="pill">{html.escape(n)}'
                           f'</span><span>{html.escape(texte)}</span></div>')
            st.markdown(lignes, unsafe_allow_html=True)
        else:
            st.write("Aucune decision pour le moment.")

    st.subheader("Modele IA (Edge)")
    m = d.get("modele")
    cc = st.columns(4)
    if isinstance(m, dict):
        infos = [("Version", m.get("version", "-")), ("F1", m.get("f1", "-")),
                 ("Taille", f"{m.get('taille_ko', '-')} Ko"), ("Date", m.get("date", "-"))]
        for col, (nom, val) in zip(cc, infos):
            col.markdown(carte(nom, val, "recu du Fog", "#a371f7"), unsafe_allow_html=True)
    else:
        for col, nom in zip(cc, ["Version", "F1", "Taille", "Date"]):
            col.markdown(carte(nom, "-", "en attente du Fog", "#8b949e"), unsafe_allow_html=True)


live()
