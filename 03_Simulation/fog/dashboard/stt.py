import io
import os

import streamlit as st


@st.cache_resource
def charger_modele():
    from faster_whisper import WhisperModel
    return WhisperModel(os.getenv("WHISPER_MODEL", "base"), device="cpu", compute_type="int8")


def transcrire(audio_bytes, langue=None):
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        return None, "La reconnaissance vocale n'est pas installee (faster-whisper)."
    try:
        modele = charger_modele()
        segments, _ = modele.transcribe(io.BytesIO(audio_bytes), language=langue, vad_filter=True)
        texte = " ".join(s.text.strip() for s in segments).strip()
        return texte, None
    except Exception as e:
        return None, f"Erreur de reconnaissance vocale : {e}"
