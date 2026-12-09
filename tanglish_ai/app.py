import os
import time
from datetime import datetime
from io import BytesIO
import streamlit as st
from pydub import AudioSegment

from utils import (
    init_storage, register_user, authenticate_user, logout_user,
    save_upload, save_history, get_history, add_vocabulary,
    get_vocabulary, search_history, user_folder, get_user_stats
)
from transcription import transcribe_audio
from tanglish_converter import convert_to_tanglish
from embeddings import add_vocabulary_to_index, search_vocabulary
from document_generator import create_docx

st.set_page_config(
    page_title="Voice-to-Text Agent | Smart Audio Transcriber",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_storage()

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

:root {
    --bg: #070D16;
    --side: #0B1422;
    --card: #111F31;
    --card-soft: #14263B;
    --blue: #08B9F2;
    --blue-bright: #27D4FF;
    --blue-deep: #087FC5;
    --text: #F4F8FC;
    --muted: #A9BED1;
    --border: #17496B;
}

.stApp {
    background:
        radial-gradient(circle at 78% 8%, rgba(0, 153, 255, .10), transparent 28%),
        linear-gradient(145deg, #070D16 0%, #091321 55%, #050A11 100%);
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stHeader"] {
    background: rgba(7, 13, 22, .88);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0D1A2A 0%, #08111D 100%);
    border-right: 1px solid #153B58;
}

[data-testid="stSidebar"] > div:first-child {
    background: transparent;
}

h1, h2, h3, h4 {
    font-family: 'Space Grotesk', sans-serif !important;
    color: var(--text) !important;
    letter-spacing: -.02em;
}

h1 {
    text-shadow: 0 0 22px rgba(8, 185, 242, .12);
}

p, label, .stMarkdown, [data-testid="stCaptionContainer"] {
    color: #D5E3EF;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 {
    color: var(--blue-bright) !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    color: #DCEAF5 !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label {
    border-radius: 10px;
    padding: 7px 10px;
    margin: 2px 0;
    transition: background .2s ease;
}

[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] label:hover {
    background: rgba(8, 185, 242, .12);
}

div.stButton > button,
div.stDownloadButton > button,
[data-testid="stFormSubmitButton"] button {
    background: linear-gradient(135deg, #08B9F2 0%, #087FC5 100%);
    color: #04111D !important;
    border: 1px solid #27D4FF;
    border-radius: 12px;
    padding: .68rem 1rem;
    font-weight: 700;
    min-height: 42px;
    box-shadow: 0 5px 18px rgba(0, 174, 239, .16);
    transition: all .2s ease;
}

div.stButton > button:hover,
div.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    color: #FFFFFF !important;
    border: 1px solid #70E4FF;
    background: linear-gradient(135deg, #079BD5 0%, #075FA5 100%);
    box-shadow: 0 7px 24px rgba(0, 174, 239, .28);
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #14263B, #0E1B2B);
    padding: 17px;
    border: 1px solid #1C5275;
    border-radius: 16px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, .16);
}

[data-testid="stMetricLabel"] {
    color: #AFC5D8 !important;
}

[data-testid="stMetricValue"] {
    color: var(--blue-bright) !important;
}

[data-testid="stFileUploader"] {
    background: rgba(17, 31, 49, .88);
    border: 1px dashed #159DD0;
    border-radius: 16px;
    padding: 13px;
}

[data-testid="stFileUploader"] section {
    background: transparent;
}

div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea,
div[data-baseweb="select"] > div {
    background: #0D1A2A !important;
    color: #F4F8FC !important;
    border-color: #24516F !important;
    border-radius: 10px !important;
}

div[data-baseweb="input"] input:focus,
div[data-baseweb="textarea"] textarea:focus {
    border-color: var(--blue) !important;
    box-shadow: 0 0 0 1px var(--blue) !important;
}

[data-testid="stTabs"] button[role="tab"] {
    color: #B8CBDC;
}

[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: var(--blue-bright);
    border-bottom-color: var(--blue-bright);
}

[data-testid="stExpander"] {
    background: rgba(17, 31, 49, .72);
    border: 1px solid #1B4B6C;
    border-radius: 12px;
}

[data-testid="stAlert"] {
    border-radius: 12px;
}

hr {
    border-color: #1B3D58;
}

.hero {
    padding: 28px;
    border-radius: 22px;
    background:
        radial-gradient(circle at 85% 20%, rgba(0, 183, 255, .19), transparent 32%),
        linear-gradient(120deg, #10243A 0%, #0B1726 62%, #0B2035 100%);
    border: 1px solid #087FB5;
    box-shadow: 0 12px 34px rgba(0, 0, 0, .20), inset 0 0 28px rgba(0, 153, 255, .04);
    margin-bottom: 20px;
}

.hero h1, .hero h2 {
    color: #F5FAFF !important;
}

.hero h1 span, .hero h2 span {
    color: var(--blue-bright);
}

.hero p {
    color: #C2D8E9;
    margin-bottom: 0;
}

.small-muted {
    color: #91AFC5;
    font-size: 13px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #1B4B6C;
    border-radius: 12px;
    overflow: hidden;
}

::selection {
    background: #087FC5;
    color: white;
}
</style>
""", unsafe_allow_html=True)

def show_auth():
    st.markdown('<div class="hero"><h1>🎙️ Voice-to-Text Agent</h1><p>Your personal Tamil, English and code-mixed audio transcription workspace.</p></div>', unsafe_allow_html=True)
    login_tab, signup_tab = st.tabs(["Sign in", "Create account"])
    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", use_container_width=True)
        if submitted:
            user = authenticate_user(username, password)
            if user:
                st.session_state.user = user
                st.rerun()
            else:
                st.error("The username or password is incorrect.")
    with signup_tab:
        with st.form("signup_form"):
            new_username = st.text_input("Choose a username")
            new_password = st.text_input("Create password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            create = st.form_submit_button("Create account", use_container_width=True)
        if create:
            if new_password != confirm:
                st.error("The passwords do not match.")
            elif len(new_password) < 10:
                st.error("Use at least 10 characters for your password.")
            else:
                ok, message = register_user(new_username, new_password)
                if ok:
                    st.success(message + " You can now sign in.")
                else:
                    st.error(message)

if "user" not in st.session_state:
    show_auth()
    st.stop()

user = st.session_state.user
username = user["username"]

with st.sidebar:
    st.markdown("## 🎙️ Voice-to-Text Agent")
    st.caption(f"Signed in as **{username}**")
    page = st.radio(
        "Workspace",
        ["Home Dashboard", "Upload Audio", "Audio Transcription",
         "Tanglish Conversion", "Custom Vocabulary", "Transcription History",
         "Download Documents", "Settings"],
        label_visibility="collapsed",
    )
    st.divider()
    if st.button("Sign out", use_container_width=True):
        logout_user()
        st.rerun()
    st.markdown('<p class="small-muted">Your recordings and transcripts are stored in your own account folder.</p>', unsafe_allow_html=True)

if "current_transcript" not in st.session_state:
    st.session_state.current_transcript = ""
if "current_tanglish" not in st.session_state:
    st.session_state.current_tanglish = ""
if "current_filename" not in st.session_state:
    st.session_state.current_filename = ""
if "current_history_id" not in st.session_state:
    st.session_state.current_history_id = None

def page_header(title, subtitle):
    st.title(title)
    st.caption(subtitle)

if page == "Home Dashboard":
    page_header("Welcome to Voice-to-Text Agent", "Your private workspace for converting speech into readable Tanglish.")
    st.markdown('<div class="hero"><h2>Speak naturally. Get clear Tanglish.</h2><p>Upload Tamil, English or mixed-language recordings, review the transcript, convert it and export a Word or text document.</p></div>', unsafe_allow_html=True)
    stats = get_user_stats(username)
    c1, c2, c3 = st.columns(3)
    c1.metric("Saved transcriptions", stats["transcriptions"])
    c2.metric("Custom vocabulary", stats["vocabulary"])
    c3.metric("Audio files", stats["audio"])
    st.subheader("Quick start")
    q1, q2, q3 = st.columns(3)
    with q1:
        st.markdown("### 01 · Upload")
        st.write("Choose an MP3, WAV or M4A recording.")
    with q2:
        st.markdown("### 02 · Transcribe")
        st.write("Generate and review the original-language transcript.")
    with q3:
        st.markdown("### 03 · Convert")
        st.write("Create natural Tanglish and download your document.")

elif page == "Upload Audio":
    page_header("Upload Audio", "Supported formats: MP3, WAV and M4A.")
    uploaded = st.file_uploader("Choose an audio file", type=["mp3", "wav", "m4a"])
    if uploaded:
        raw_audio = uploaded.getvalue()
        size_mb = len(raw_audio) / (1024 * 1024)
        try:
            audio_duration = len(AudioSegment.from_file(BytesIO(raw_audio), format=uploaded.name.rsplit(".", 1)[-1].lower())) / 1000
            duration_label = f"{int(audio_duration // 60)}m {int(audio_duration % 60)}s"
        except Exception:
            duration_label = "Unavailable (check FFmpeg)"
        st.success(f"Selected: {uploaded.name}")
        c1, c2, c3 = st.columns(3)
        c1.metric("File size", f"{size_mb:.2f} MB")
        c2.metric("Duration", duration_label)
        c3.metric("Format", uploaded.name.rsplit(".", 1)[-1].upper())
        st.audio(raw_audio, format=uploaded.type)
        if st.button("Save audio to my workspace", use_container_width=True):
            path = save_upload(username, uploaded.name, uploaded.getvalue())
            st.session_state.audio_path = str(path)
            st.session_state.current_filename = uploaded.name
            st.success("Audio saved to your account. Open Audio Transcription to process it.")
    else:
        st.info("Your selected audio will appear here with playback and file details.")

elif page == "Audio Transcription":
    page_header("Audio Transcription", "Convert your recording into its original spoken language.")
    uploaded = st.file_uploader("Upload MP3, WAV or M4A", type=["mp3", "wav", "m4a"], key="transcribe_upload")
    if uploaded:
        raw = uploaded.getvalue()
        try:
            audio_duration = len(AudioSegment.from_file(BytesIO(raw), format=uploaded.name.rsplit(".", 1)[-1].lower())) / 1000
            duration_label = f"{int(audio_duration // 60)}m {int(audio_duration % 60)}s"
        except Exception:
            duration_label = "Unavailable (check FFmpeg)"
        st.write(f"**File:** {uploaded.name} · **Size:** {len(raw)/(1024*1024):.2f} MB · **Duration:** {duration_label}")
        st.audio(raw, format=uploaded.type)
        if st.button("Start transcription", type="primary", use_container_width=True):
            try:
                audio_path = save_upload(username, uploaded.name, raw)
                st.session_state.current_filename = uploaded.name
                progress = st.progress(0, text="Preparing audio...")
                status = st.empty()
                def update_progress(done, total):
                    pct = int(done / max(total, 1) * 100)
                    progress.progress(pct, text=f"Transcribing audio chunk {done} of {total}...")
                    status.info(f"Processed {done}/{total} audio chunks.")
                with st.spinner("Contacting transcription service..."):
                    text, duration = transcribe_audio(str(audio_path), progress_callback=update_progress)
                st.session_state.current_transcript = text
                st.session_state.current_tanglish = ""
                st.session_state.audio_duration = duration
                st.success("Transcription completed. Review the text below.")
            except Exception as exc:
                st.error(str(exc))
    if st.session_state.current_transcript:
        st.subheader("Original transcript")
        edited_transcript = st.text_area("Review and edit the transcript", value=st.session_state.current_transcript, height=240, key="transcript_editor")
        st.session_state.current_transcript = edited_transcript
        if st.button("Save transcript", use_container_width=True):
            hid = save_history(username, st.session_state.current_filename, edited_transcript, "")
            st.session_state.current_history_id = hid
            st.success("Transcript saved to your history.")

elif page == "Tanglish Conversion":
    page_header("Tanglish Conversion", "Convert the reviewed source transcript into natural Tanglish.")
    source = st.text_area("Source transcript", value=st.session_state.current_transcript, height=220, placeholder="Paste or transcribe Tamil, English or mixed-language speech...")
    if st.button("Convert to Tanglish", type="primary", use_container_width=True):
        if not source.strip():
            st.warning("Please provide a transcript first.")
        else:
            try:
                terms = search_vocabulary(username, source, top_k=12)
                vocab = get_vocabulary(username)
                with st.spinner("Generating natural Tanglish..."):
                    result = convert_to_tanglish(source, vocabulary=vocab, retrieved_terms=terms)
                st.session_state.current_transcript = source
                st.session_state.current_tanglish = result
                hid = save_history(username, st.session_state.current_filename or "pasted-text", source, result)
                st.session_state.current_history_id = hid
                st.success("Tanglish conversion completed.")
            except Exception as exc:
                st.error(str(exc))
    if st.session_state.current_tanglish:
        st.subheader("Editable Tanglish output")
        st.session_state.current_tanglish = st.text_area("Edit the Tanglish result", value=st.session_state.current_tanglish, height=260, key="tanglish_editor")
        col1, col2 = st.columns(2)
        with col1:
            st.download_button("Download TXT", st.session_state.current_tanglish.encode("utf-8"), file_name="tanglish_transcript.txt", mime="text/plain", use_container_width=True)
        with col2:
            doc = create_docx(st.session_state.current_tanglish, "Tanglish Transcription", username)
            st.download_button("Download Word DOCX", doc, file_name="tanglish_transcript.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)

elif page == "Custom Vocabulary":
    page_header("Custom Vocabulary", "Save preferred spellings for names, places and frequently used terms.")
    with st.form("vocab_form"):
        term = st.text_input("Tamil / English term")
        spelling = st.text_input("Preferred Tanglish spelling")
        note = st.text_input("Optional note")
        add = st.form_submit_button("Add vocabulary")
    if add:
        if term.strip() and spelling.strip():
            add_vocabulary(username, term.strip(), spelling.strip(), note.strip())
            add_vocabulary_to_index(username, term.strip(), spelling.strip(), note.strip())
            st.success("Vocabulary saved to your private account.")
        else:
            st.warning("Enter both the term and its preferred spelling.")
    entries = get_vocabulary(username)
    st.subheader("Your saved vocabulary")
    if entries:
        st.dataframe([{"Term": x["term"], "Preferred spelling": x["spelling"], "Note": x["note"]} for x in entries], use_container_width=True, hide_index=True)
    else:
        st.info("No custom vocabulary has been added yet.")

elif page == "Transcription History":
    page_header("Transcription History", "Only your account's saved transcriptions are shown here.")
    query = st.text_input("Search your saved transcripts")
    items = search_history(username, query) if query.strip() else get_history(username)
    if not items:
        st.info("No matching transcription history.")
    for item in items:
        with st.expander(f'{item["created_at"]} · {item["filename"]}'):
            st.markdown("**Original transcript**")
            st.write(item["transcript"] or "—")
            st.markdown("**Tanglish**")
            st.write(item["tanglish"] or "—")
            if st.button("Load this transcription", key=f'load_{item["id"]}'):
                st.session_state.current_transcript = item["transcript"]
                st.session_state.current_tanglish = item["tanglish"]
                st.session_state.current_filename = item["filename"]
                st.session_state.current_history_id = item["id"]
                st.success("Loaded. Open Tanglish Conversion or Download Documents.")

elif page == "Download Documents":
    page_header("Download Documents", "Create editable Word and plain-text copies.")
    history = get_history(username)
    if history:
        choices = {f'{x["created_at"]} · {x["filename"]}': x for x in history}
        selected_label = st.selectbox("Choose a saved transcription", list(choices.keys()))
        chosen = choices[selected_label]
        output = chosen["tanglish"] or chosen["transcript"]
        doc_name = st.text_input("Document title", value="Tanglish Transcription")
        st.text_area("Document preview", value=output, height=220, disabled=True)
        col1, col2 = st.columns(2)
        with col1:
            st.download_button("Download TXT", output.encode("utf-8"), file_name="transcription.txt", mime="text/plain", use_container_width=True)
        with col2:
            doc = create_docx(output, doc_name, username, created_at=chosen["created_at"])
            st.download_button("Download DOCX", doc, file_name="transcription.docx", mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)
    else:
        st.info("Complete a transcription to see downloadable documents here.")

elif page == "Settings":
    page_header("Settings & Privacy", "Manage your account and application configuration.")
    st.markdown("### Account")
    st.write(f"**Username:** {username}")
    st.markdown("### API configuration")
    st.write("API keys are read from your local `.env` file and are never stored in your account database.")
    st.markdown("### Privacy")
    st.write("This starter application keeps user records separated by account ID in a local SQLite database and account-specific folders.")
    st.warning("For public internet deployment with many users, add HTTPS, managed authentication, rate limiting, backups and a production database before storing sensitive recordings.")
    st.markdown("### Model configuration")
    st.write(f"OpenAI transcription model: `{os.getenv('OPENAI_TRANSCRIPTION_MODEL', 'gpt-transcribe')}`")
    st.write(f"Groq text model: `{os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')}`")
