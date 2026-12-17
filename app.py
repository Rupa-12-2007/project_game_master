import os
import sqlite3

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError
from ai import AIConnectionError
from backend import MAX_PLAYER_MESSAGE_LENGTH, chat
from db import create_session, initialize_database, list_sessions, load_messages

try:
    for setting_name in ("GEMINI_API_KEY", "GEMINI_MODEL"):
        if setting_name not in os.environ and setting_name in st.secrets:
            os.environ[setting_name] = st.secrets[setting_name]
except StreamlitSecretNotFoundError as error:
    if error.error_id != "no-secrets-found":
        raise

st.set_page_config(page_title="Project Game Master", page_icon="🎲")

st.title("Project Game Master")
st.write(
    "A friendly host for fictional tabletop adventures. Take an action, "
    "ask about the sample documents, or request a mission."
)

if "chat_error" not in st.session_state:
    st.session_state.chat_error = None

try:
    initialize_database()
    sessions = list_sessions()
    if not sessions:
        st.session_state.current_session_id = create_session()
        sessions = list_sessions()
    elif "current_session_id" not in st.session_state:
        st.session_state.current_session_id = sessions[0]["id"]
except sqlite3.Error:
    st.error("Unable to load saved chat history. Please try again.")
    st.stop()

if "resume_session_id" in st.session_state:
    resume_session_id = st.session_state.pop("resume_session_id")
    if any(session["id"] == resume_session_id for session in sessions):
        st.session_state.current_session_id = resume_session_id

play_tab, history_tab, about_tab = st.tabs(
    ["Play", "History", "About & Rules"]
)

with play_tab:
    st.subheader("Play")

    if st.button("Start a new session", key="new_session"):
        try:
            st.session_state.current_session_id = create_session()
            st.session_state.chat_error = None
        except sqlite3.Error:
            st.session_state.chat_error = (
                "Unable to create a new session. Please try again."
            )

    try:
        sessions = list_sessions()
    except sqlite3.Error:
        st.error("Unable to load saved chat history. Please try again.")
        st.stop()

    session_ids = [session["id"] for session in sessions]
    if st.session_state.current_session_id not in session_ids:
        st.session_state.current_session_id = session_ids[0]

    session_labels = {
        session["id"]: f'{session["title"]} ({session["updated_at"]})'
        for session in sessions
    }
    previous_session_id = st.session_state.current_session_id
    session_id = st.selectbox(
        "Current session",
        options=session_ids,
        format_func=lambda selected_id: session_labels[selected_id],
        key="current_session_id",
    )
    if session_id != previous_session_id:
        st.session_state.chat_error = None

    current_session = next(
        session for session in sessions if session["id"] == session_id
    )
    st.caption(
        f"Playing: {current_session['title']} · "
        f"Last active {current_session['updated_at']}"
    )

    try:
        messages = load_messages(session_id)
    except sqlite3.Error:
        st.error("Unable to load this session's messages. Please try again.")
        st.stop()

    st.subheader("Conversation")
    if messages:
        for message in messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])
    else:
        st.caption("Your conversation will appear here after you send a message.")

    with st.form("player_message_form"):
        player_message = st.text_input(
            "Your message",
            placeholder="What would you like to do in the adventure?",
            max_chars=MAX_PLAYER_MESSAGE_LENGTH,
        )
        send_message = st.form_submit_button("Send")

    if send_message:
        if player_message.strip():
            st.session_state.chat_error = None
            try:
                with st.spinner("The Game Master is thinking..."):
                    chat(player_message, session_id)
            except AIConnectionError as error:
                st.session_state.chat_error = error.user_message
            except sqlite3.Error:
                st.session_state.chat_error = (
                    "Unable to save this conversation. Please try again."
                )
            else:
                st.session_state.chat_error = None

            st.rerun()
        else:
            st.warning("Enter a message before sending.")

    if st.session_state.chat_error:
        st.error(st.session_state.chat_error)

with history_tab:
    st.subheader("History")
    st.write("Select a saved session to review its conversation.")

    if sessions:
        history_session_id = st.selectbox(
            "Saved sessions",
            options=session_ids,
            format_func=lambda selected_id: session_labels[selected_id],
            key="history_session_id",
        )
        try:
            history_messages = load_messages(history_session_id)
        except sqlite3.Error:
            st.error("Unable to load saved chat history. Please try again.")
        else:
            if history_messages:
                for message in history_messages:
                    with st.chat_message(message["role"]):
                        st.write(message["content"])
            else:
                st.caption("This session has no messages yet.")

            if st.button("Resume this session", key="resume_session"):
                st.session_state.resume_session_id = history_session_id
                st.rerun()
    else:
        st.caption("No saved sessions yet. Start a session in Play.")

with about_tab:
    st.subheader("About this game")
    st.write(
        "Project Game Master hosts fictional, text-based tabletop adventures. "
        "AI narration is imaginative and is not authoritative real-world advice."
    )

    st.subheader("About your saved data")
    st.info(
        "Your sessions, messages, and generated adventures are saved in a local "
        "SQLite database. Do not enter sensitive personal information. "
        "Deployed storage may be temporary."
    )

    st.subheader("Sample rules and scenario sources")
    st.write(
        "Rules answers may use these original sample documents. The Game Master "
        "should name the source document or section when using a passage."
    )
    st.markdown(
        "- `docs/game_rules.md`: Starting Supplies, Taking an Action, Working Together\n"
        "- `docs/sample_scenarios.md`: The Dark at Greywake, Lighthouse Clue, Starting Choice"
    )
