import streamlit as st

import todo
from common import setup, EMAILS, RDV

setup()

st.title("My Journey (Upcoming)")
st.warning("E-mails et rendez-vous : donnees de demonstration (fictives).")

taches = todo.load()
restantes = sum(1 for t in taches if not t["fait"])
st.info(f"Bonjour Capitaine. Tu as {len(EMAILS)} e-mails non lus, "
        f"{restantes} taches a faire et un rendez-vous a {RDV[1][0]}.")


def coche(i):
    todo.set_done(i, st.session_state[f"tache{i}"])


c1, c2, c3 = st.columns(3)
with c1:
    st.subheader(f"📧 E-mails ({len(EMAILS)})")
    for de, sujet in EMAILS:
        st.markdown(f"**{de}**  \n{sujet}")
with c2:
    st.subheader("✅ A faire")
    for t in taches:
        st.checkbox(t["texte"], value=t["fait"], key=f"tache{t['id']}",
                    on_change=coche, args=(t["id"],))
    if not taches:
        st.write("Aucune tache. Demande a l'assistant d'en ajouter.")
    nouvelle = st.text_input("Nouvelle tache", key="nouvelle")
    if st.button("Ajouter") and nouvelle.strip():
        todo.add(nouvelle.strip()[:200])
        st.rerun()
with c3:
    st.subheader("📅 Rendez-vous")
    for h, texte in RDV:
        st.markdown(f"`{h}`  {texte}")
