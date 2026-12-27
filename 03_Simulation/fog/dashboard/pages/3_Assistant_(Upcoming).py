import streamlit as st

from common import setup
from assistant import repondre, demander_llm
from stt import transcrire

d = setup()

st.title("Assistant (Upcoming)")

use_llm = st.toggle("Modele IA (FreeLLMAPI)", value=True)
if use_llm:
    st.caption("Le modele recoit ta question et un resume texte de la maison. "
               "Jamais d'image ni de voix. Desactive ce bouton pour des reponses 100 % locales.")

if "chat" not in st.session_state:
    st.session_state.chat = [("assistant",
        "Bonjour Capitaine. Ecris ta question, ou appuie sur le micro pour parler.")]

for role, texte in st.session_state.chat:
    with st.chat_message(role):
        st.write(texte)

if st.session_state.get("note"):
    st.warning(st.session_state.pop("note"))

try:
    entree = st.chat_input("Ecris ta question ou appuie sur le micro", accept_audio=True)
except TypeError:
    entree = st.chat_input("Ecris ta question")

question = None
if entree:
    if isinstance(entree, str):
        question = entree
    else:
        question = (entree.text or "").strip() or None
        audio = getattr(entree, "audio", None)
        if not question and audio is not None:
            with st.spinner("Je transcris ta voix..."):
                texte, erreur = transcrire(audio.getvalue(), None)
            if erreur:
                st.error(erreur)
            elif not texte:
                st.warning("Je n'ai rien entendu. Reessaie.")
            else:
                question = texte

if question:
    st.session_state.chat.append(("user", question))
    reponse = None
    if use_llm:
        with st.spinner("Je reflechis..."):
            histo = [{"role": r, "content": t.replace("\n\n*(modele IA)*", "")}
                     for r, t in st.session_state.chat[:-1]][-8:]
            reponse, erreur = demander_llm(question, d, histo)
        if reponse:
            reponse += "\n\n*(modele IA)*"
        else:
            st.session_state.note = f"Modele IA indisponible ({erreur}). Reponse locale."
    if not reponse:
        reponse = repondre(question, d)
    st.session_state.chat.append(("assistant", reponse))
    st.rerun()
