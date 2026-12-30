"""Streamlit UI for the Voice-First Citizen Service Navigator."""

import uuid
import httpx
import streamlit as st

API_BASE = "http://localhost:8000"

st.set_page_config(page_title="Citizen Service Navigator", layout="wide")
st.title("Voice-First Citizen Service Navigator")
st.caption("EY Techathon 7.0 — Grounded Navigator & Facilitator (Mock Summary Only)")

if "session_id" not in st.session_state:
    st.session_state.session_id = f"sess-{uuid.uuid4().hex[:8]}"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "state" not in st.session_state:
    st.session_state.state = "LISTEN"
if "citations" not in st.session_state:
    st.session_state.citations = []

col_chat, col_side = st.columns([2, 1])

with col_side:
    st.subheader("Workflow Stage")
    st.info(f"Current State: **{st.session_state.state}**")
    st.subheader("Source Citations")
    if st.session_state.citations:
        for c in st.session_state.citations:
            with st.expander(f"{c.get('doc_name')} — {c.get('section_id')}"):
                st.write(c.get("passage", ""))
    else:
        st.write("No citations yet.")

    st.subheader("Case File")
    st.markdown(
        f"[Download Case File PDF]({API_BASE}/casefile/{st.session_state.session_id}/pdf)"
    )

with col_chat:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    audio_val = st.audio_input("Speak your need (EN / HI / TE / Code-mixed)")
    if audio_val is not None:
        files = {"file": ("mic.wav", audio_val.getvalue(), "audio/wav")}
        data = {"session_id": st.session_state.session_id, "language_hint": "en-IN"}
        resp = httpx.post(f"{API_BASE}/audio", files=files, data=data, timeout=20.0)
        if resp.status_code == 200:
            body = resp.json()
            st.session_state.messages.append(
                {"role": "user", "content": body.get("transcript", "")}
            )
            st.session_state.messages.append(
                {"role": "assistant", "content": body.get("reply", "")}
            )
            st.session_state.state = body.get("state", "LISTEN")
            st.session_state.citations = body.get("citations", [])
            st.rerun()

    if prompt := st.chat_input("Or type your message for testing..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        resp = httpx.post(
            f"{API_BASE}/chat",
            json={"session_id": st.session_state.session_id, "text": prompt},
            timeout=20.0,
        )
        if resp.status_code == 200:
            body = resp.json()
            st.session_state.messages.append(
                {"role": "assistant", "content": body.get("reply", "")}
            )
            st.session_state.state = body.get("state", "LISTEN")
            st.session_state.citations = body.get("citations", [])
            st.rerun()
