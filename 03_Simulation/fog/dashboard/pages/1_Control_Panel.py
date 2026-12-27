import html

import streamlit as st

from common import setup, logo_inline, couches, carte, publish_cmd, PIECES

d = setup()


def send_command(label, topic_suffix, payload):
    ok, err = publish_cmd(topic_suffix, payload)
    if ok:
        st.session_state["cp_feedback"] = ("success", f"Command sent to ESP32: {label}")
    else:
        st.session_state["cp_feedback"] = ("error", f"Failed to send command ({label}): {err}")


def on_single_lamp_toggle(room_key, room_name):
    desired_on = bool(st.session_state[f"cp_lamp_{room_key}"])
    send_command(
        f"{room_name} {'ON' if desired_on else 'OFF'}",
        "fog/commande/lampes",
        {room_key: 1 if desired_on else 0},
    )


def set_all_lamps(desired_on):
    payload = {key: (1 if desired_on else 0) for key, _ in PIECES}
    send_command(
        "All Lamps ON" if desired_on else "All Lamps OFF",
        "fog/commande/lampes",
        payload,
    )


@st.fragment(run_every=1)
def control_panel():
    with d["lock"]:
        tele = list(d["telemetry"])

    t1, t2 = st.columns([2, 3])
    t1.markdown(
        '<div style="display:flex; align-items:center; gap:14px">'
        + logo_inline(48)
        + '<span style="font-size:2rem; font-weight:700">Control Panel</span></div>',
        unsafe_allow_html=True,
    )
    t2.markdown(
        '<div style="text-align:right; padding-top:1rem">' + couches(d, tele) + "</div>",
        unsafe_allow_html=True,
    )

    feedback = st.session_state.pop("cp_feedback", None)
    if feedback:
        level, msg = feedback
        if level == "success":
            st.success(msg)
        else:
            st.error(msg)

    latest = tele[-1] if tele else {}
    fenetre_etat = latest.get("fenetre")
    robinet_etat = latest.get("robinet")
    serrure_etat = latest.get("serrure") or st.session_state.get("cp_door_last")
    lampes = latest.get("lampes") if isinstance(latest.get("lampes"), dict) else None
    vib_fenetre = latest.get("vib_fenetre")
    vib_robinet = latest.get("vib_robinet")

    if not tele:
        st.info("Waiting for live telemetry from the Wokwi ESP32 to display actual actuator states.")

    st.write("")
    # --- Door Control ---
    st.subheader("Door Control")
    d_info, d_btn = st.columns([2, 2])
    if serrure_etat == "ouverte":
        d_label, d_color = "Open", "#2ea043"
    elif serrure_etat == "fermee":
        d_label, d_color = "Closed", "#6e7681"
    else:
        d_label, d_color = "Unknown", "#8b949e"
    d_note = "Door lock servo (GPIO 32)" if serrure_etat else "Click a button to send lock command"
    d_info.markdown(carte("Door Status (ESP32)", d_label, d_note, d_color), unsafe_allow_html=True)
    with d_btn:
        d1, d2 = st.columns(2)
        if d1.button("Open Door", use_container_width=True, type="primary"):
            st.session_state["cp_door_last"] = "ouverte"
            send_command("Open Door", "fog/commande/serrure", {"cmd": "ouvrir"})
            st.rerun(scope="fragment")
        if d2.button("Close Door", use_container_width=True):
            st.session_state["cp_door_last"] = "fermee"
            send_command("Close Door", "fog/commande/serrure", {"cmd": "fermer"})
            st.rerun(scope="fragment")

    st.write("")
    # --- Window Control ---
    st.subheader("Window Control")
    w_info, w_btn = st.columns([2, 2])
    if fenetre_etat == "ouverte":
        w_label, w_color = "Open", "#2ea043"
    elif fenetre_etat == "fermee":
        w_label, w_color = "Closed", "#6e7681"
    else:
        w_label, w_color = "Unknown", "#8b949e"
    w_note = (
        f"MPU6050 #1 vibration: {vib_fenetre:.2f}"
        if isinstance(vib_fenetre, (int, float))
        else "Waiting for MPU6050 #1 (0x68)"
    )
    w_info.markdown(carte("Window Status (ESP32)", w_label, w_note, w_color), unsafe_allow_html=True)
    with w_btn:
        b1, b2 = st.columns(2)
        if b1.button("Open Window", use_container_width=True, type="primary"):
            send_command("Open Window", "fog/commande/fenetre", {"cmd": "ouvrir"})
            st.rerun(scope="fragment")
        if b2.button("Close Window", use_container_width=True):
            send_command("Close Window", "fog/commande/fenetre", {"cmd": "fermer"})
            st.rerun(scope="fragment")

    st.write("")
    # --- Faucet Control ---
    st.subheader("Faucet Control")
    f_info, f_btn = st.columns([2, 2])
    if robinet_etat == "ouvert":
        f_label, f_color = "ON (Open)", "#4f8cff"
    elif robinet_etat == "ferme":
        f_label, f_color = "OFF (Closed)", "#6e7681"
    else:
        f_label, f_color = "Unknown", "#8b949e"
    f_note = (
        f"MPU6050 #2 vibration: {vib_robinet:.2f}"
        if isinstance(vib_robinet, (int, float))
        else "Waiting for MPU6050 #2 (0x69)"
    )
    f_info.markdown(carte("Faucet / Water Status (ESP32)", f_label, f_note, f_color), unsafe_allow_html=True)
    with f_btn:
        b3, b4 = st.columns(2)
        if b3.button("Open Faucet", use_container_width=True, type="primary"):
            send_command("Open Faucet", "fog/commande/robinet", {"cmd": "ouvrir"})
            st.rerun(scope="fragment")
        if b4.button("Close Faucet", use_container_width=True):
            send_command("Close Faucet", "fog/commande/robinet", {"cmd": "fermer"})
            st.rerun(scope="fragment")

    st.write("")
    # --- House Lighting Control ---
    st.subheader("House Lighting Control")
    lamp_cols = st.columns(len(PIECES))
    for col, (key, name) in zip(lamp_cols, PIECES):
        with col:
            if lampes is not None and key in lampes:
                is_on = bool(lampes.get(key))
                l_label = "ON" if is_on else "OFF"
                l_color = "#e3b341" if is_on else "#6e7681"
                l_note = "ESP32 reported"
            else:
                is_on = False
                l_label = "Unknown"
                l_color = "#8b949e"
                l_note = "Waiting..."

            st.markdown(carte(name, l_label, l_note, l_color), unsafe_allow_html=True)
            st.toggle(
                f"{name}",
                value=is_on,
                key=f"cp_lamp_{key}",
                on_change=on_single_lamp_toggle,
                args=(key, name),
            )

    if lampes is not None:
        on_count = sum(1 for key, _ in PIECES if lampes.get(key))
        st.caption(f"{on_count}/{len(PIECES)} lamps ON. Each toggle sends an individual MQTT command to the ESP32.")
    else:
        st.caption("Waiting for ESP32 lamp state. Each toggle controls its room individually via MQTT.")

    all_c1, all_c2, _ = st.columns([1, 1, 3])
    if all_c1.button("All ON", use_container_width=True):
        set_all_lamps(True)
        st.rerun(scope="fragment")
    if all_c2.button("All OFF", use_container_width=True):
        set_all_lamps(False)
        st.rerun(scope="fragment")


control_panel()
