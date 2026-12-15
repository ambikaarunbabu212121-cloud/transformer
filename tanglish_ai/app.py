import json
import os
import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from utils import (
    init_storage, register_user, authenticate_user, logout_user, save_upload,
    save_history, get_history, search_history, get_vocabulary, add_vocabulary,
    get_user_stats, delete_history_item, user_folder
)
from transcription import transcribe_audio
from tanglish_converter import convert_to_tanglish
from document_generator import create_report_pdf, create_report_txt, create_docx

load_dotenv()
st.set_page_config(page_title="Voice-to-Text Agent", page_icon="🎙️", layout="wide")
init_storage()

st.markdown("""
<style>
:root{--bg:#070D16;--side:#0B1422;--card:#111F31;--blue:#08B9F2;--bright:#27D4FF;--text:#F4F8FC}
.stApp{background:radial-gradient(circle at 78% 8%,rgba(0,153,255,.10),transparent 28%),linear-gradient(145deg,#070D16,#091321 55%,#050A11);color:var(--text)}
[data-testid="stHeader"]{background:rgba(7,13,22,.88)}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0D1A2A,#08111D);border-right:1px solid #153B58}
h1,h2,h3{color:var(--text)!important}
p,label,.stMarkdown{color:#D5E3EF}
div.stButton>button,div.stDownloadButton>button,[data-testid="stFormSubmitButton"] button{background:linear-gradient(135deg,#08B9F2,#087FC5);color:#04111D!important;border:1px solid #27D4FF;border-radius:11px;font-weight:700;min-height:40px}
[data-testid="stMetric"]{background:#111F31;padding:14px;border:1px solid #1C5275;border-radius:14px}
[data-testid="stMetricValue"]{color:#27D4FF}
[data-testid="stFileUploader"]{background:#111F31;border:1px dashed #159DD0;border-radius:14px}
div[data-baseweb="input"] input,div[data-baseweb="textarea"] textarea,div[data-baseweb="select"]>div{background:#0D1A2A!important;color:#F4F8FC!important;border-color:#24516F!important}
.hero{padding:24px;border-radius:20px;background:linear-gradient(120deg,#10243A,#0B1726 62%,#0B2035);border:1px solid #087FB5;margin-bottom:18px}
.hero p{color:#C2D8E9}
</style>
""", unsafe_allow_html=True)

def auth_screen():
    st.markdown('<div class="hero"><h1>🎙️ Voice-to-Text Agent</h1><p>Multilingual transcription with private local processing and optional cloud fallback.</p></div>', unsafe_allow_html=True)
    a,b=st.tabs(["Sign in","Create account"])
    with a:
        with st.form("login"):
            u=st.text_input("Username"); p=st.text_input("Password",type="password")
            ok=st.form_submit_button("Sign in",use_container_width=True)
        if ok:
            user=authenticate_user(u,p)
            if user: st.session_state.user=user; st.rerun()
            else: st.error("Incorrect username or password.")
    with b:
        with st.form("register"):
            u=st.text_input("Choose username"); p=st.text_input("Create password",type="password"); c=st.text_input("Confirm password",type="password")
            ok=st.form_submit_button("Create account",use_container_width=True)
        if ok:
            if p!=c: st.error("Passwords do not match.")
            else:
                success,msg=register_user(u,p)
                (st.success if success else st.error)(msg)

if "user" not in st.session_state:
    auth_screen(); st.stop()
user=st.session_state.user
username=user["username"]

with st.sidebar:
    st.markdown("## 🎙️ Voice-to-Text Agent")
    st.caption(f"Signed in as **{username}**")
    engine_label=st.selectbox("Transcription engine",["Local (private)","Groq (cloud fallback)"],help="Local processing keeps audio on this computer. Groq sends audio to the cloud provider.")
    engine="local" if engine_label.startswith("Local") else "groq"
    st.caption("Local model: " + os.getenv("FASTER_WHISPER_MODEL","small"))
    page=st.radio("Workspace",["Dashboard","Transcribe recordings","History & reports","Tanglish conversion","Custom vocabulary","Settings & privacy"])
    st.divider()
    if st.button("Sign out",use_container_width=True):
        logout_user(); st.rerun()

def fmt_duration(seconds):
    seconds=int(seconds or 0); return f"{seconds//3600:02d}:{(seconds%3600)//60:02d}:{seconds%60:02d}"

def safe_stem(filename):
    return re.sub(r"[^A-Za-z0-9_.-]+","_",Path(filename).stem)[:90] or "recording"

def report_dict(filename, result, report_id, created_at):
    return {
        "filename":filename,"report_id":report_id,"created_at":created_at,
        "duration":result.get("duration",0),"language":result.get("language","unknown"),
        "language_confidence":result.get("language_confidence"),"engine":result.get("engine",""),
        "quality_notes":result.get("quality_notes",""),"segments":result.get("segments",[]),
        "text":result.get("text","")
    }

def save_report_files(report):
    folder=user_folder(username)/"reports"
    stem=safe_stem(report["filename"])+"_transcript"
    txt=create_report_txt(report); pdf=create_report_pdf(report)
    (folder/(stem+".txt")).write_text(txt,encoding="utf-8")
    (folder/(stem+".pdf")).write_bytes(pdf)
    return txt,pdf,stem

if page=="Dashboard":
    st.title("Welcome to Voice-to-Text Agent")
    st.markdown('<div class="hero"><h2>One recording. One clear report.</h2><p>Automatic language detection, timestamped transcripts, review flags and separate PDF/TXT reports.</p></div>',unsafe_allow_html=True)
    stats=get_user_stats(username)
    a,b,c=st.columns(3); a.metric("Reports saved",stats["transcriptions"]); b.metric("Vocabulary terms",stats["vocabulary"]); c.metric("Audio files stored",stats["audio"])
    st.subheader("PRD workflow")
    st.write("1. Upload one or more recordings.  2. Transcribe each file independently.  3. Review flagged sections.  4. Download one PDF and TXT report per recording.")
    st.info("Local Faster-Whisper is the default privacy-friendly engine. Cloud fallback is optional and sends audio to Groq for processing.")

elif page=="Transcribe recordings":
    st.title("Transcribe recordings")
    st.caption("Accepted formats: MP3, WAV, M4A, MP4, OGG and FLAC. Long recordings are processed in ordered chunks.")
    uploads=st.file_uploader("Select one or more audio files",type=["mp3","wav","m4a","mp4","ogg","flac"],accept_multiple_files=True)
    if uploads:
        st.write(f"Selected **{len(uploads)}** file(s). Each file is processed independently.")
        if st.button("Start batch transcription",type="primary",use_container_width=True):
            results=[]; errors=[]
            overall=st.progress(0,text="Starting batch...")
            for file_index,uploaded in enumerate(uploads, start=1):
                st.markdown(f"**{file_index}/{len(uploads)} · {uploaded.name}**")
                file_progress=st.progress(0,text="Preparing audio...")
                status=st.empty()
                saved_path=None
                try:
                    saved_path=save_upload(username,uploaded.name,uploaded.getvalue())
                    def progress(done,total):
                        pct=int(done/max(total,1)*100)
                        file_progress.progress(pct,text=f"Audio chunks: {done}/{total}")
                        status.caption(f"File {file_index}: chunk {done} of {total}")
                    result=transcribe_audio(saved_path,progress_callback=progress,engine=engine)
                    # Keep the most recently completed transcript available to the
                    # Tanglish conversion page during this Streamlit session.
                    st.session_state["latest_transcript"] = result.get("text", "")
                    st.session_state["latest_transcript_filename"] = uploaded.name
                    created=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    rid=f"VTT-{datetime.now():%Y%m%d%H%M%S}-{file_index:02d}"
                    report=report_dict(uploaded.name,result,rid,created)
                    txt,pdf,stem=save_report_files(report)
                    history_id=save_history(username,uploaded.name,result["text"],"",{
                        "report_id":rid,"language":result["language"],"language_confidence":result.get("language_confidence"),"duration":result["duration"],
                        "segments":result["segments"],"engine":result["engine"],
                        "quality_notes":result["quality_notes"],"audio_path":str(saved_path)
                    })
                    results.append({"filename":uploaded.name,"report":report,"txt":txt,"pdf":pdf,"stem":stem,"history_id":history_id})
                    st.success(f"Completed: {uploaded.name} · {report['language']} · {fmt_duration(report['duration'])}")
                    review_count=sum(1 for x in result["segments"] if x.get("review_required"))
                    st.caption(f"Detected language: {report['language']} | Review flags: {review_count} | Report ID: {rid}")
                except Exception as exc:
                    errors.append({"filename":uploaded.name,"error":str(exc)})
                    st.error(f"Failed: {uploaded.name} — {exc}. The remaining files will continue.")
                overall.progress(int(file_index/len(uploads)*100),text=f"Batch progress: {file_index}/{len(uploads)}")
            st.session_state["batch_results"]=results
            st.session_state["batch_errors"]=errors
            st.subheader("Batch summary")
            st.write(f"Successful: **{len(results)}** · Failed: **{len(errors)}**")
            if errors:
                st.download_button("Download batch error log", "\n".join(f"{x['filename']}: {x['error']}" for x in errors),file_name="batch_error_log.txt",mime="text/plain")
    if st.session_state.get("batch_results"):
        st.subheader("Reports from this batch")
        for item in st.session_state.batch_results:
            with st.expander(item["filename"]):
                st.download_button("Download PDF",item["pdf"],file_name=item["stem"]+".pdf",mime="application/pdf",key=f"pdf_{item['history_id']}")
                st.download_button("Download TXT",item["txt"],file_name=item["stem"]+".txt",mime="text/plain",key=f"txt_{item['history_id']}")
                st.text_area("Transcript preview",item["report"]["text"],height=130,key=f"preview_{item['history_id']}")

elif page=="History & reports":
    st.title("History & reports")
    query=st.text_input("Search file names, languages or transcript text")
    rows=search_history(username,query) if query.strip() else get_history(username)
    if not rows: st.info("No saved reports yet.")
    for row in rows:
        with st.expander(f"{row['created_at']} · {row['filename']} · {row['language'] or 'language unknown'}"):
            segments=json.loads(row.get("segments_json") or "[]")
            report={"filename":row["filename"],"report_id":row["report_id"],"created_at":row["created_at"],
                    "duration":row["duration"],"language":row["language"],"language_confidence":row.get("language_confidence"),
                    "engine":row["engine"],"quality_notes":row["quality_notes"],"segments":segments,"text":row["transcript"]}
            stem=safe_stem(row["filename"])+"_transcript"
            col1,col2=st.columns(2)
            with col1: st.download_button("Download PDF",create_report_pdf(report),file_name=stem+".pdf",mime="application/pdf",key=f"hp_{row['id']}")
            with col2: st.download_button("Download TXT",create_report_txt(report),file_name=stem+".txt",mime="text/plain",key=f"ht_{row['id']}")
            st.caption(f"Report ID: {row['report_id']} | Duration: {fmt_duration(row['duration'])} | Engine: {row['engine']}")
            st.text_area("Transcript",row["transcript"],height=150,key=f"trans_{row['id']}")
            flagged=sum(1 for s in segments if s.get("review_required"))
            st.caption(f"Segments flagged for manual review: {flagged}. Speaker labels are not generated by the current engines.")
            if st.button("Delete this report and its stored audio",key=f"del_{row['id']}",type="secondary"):
                delete_history_item(username,row["id"]); st.success("Report record and associated audio file deleted."); st.rerun()

elif page=="Tanglish conversion":
    st.title("Tanglish conversion")
    latest_transcript = st.session_state.get("latest_transcript", "")
    latest_filename = st.session_state.get("latest_transcript_filename", "")

    if latest_transcript:
        st.caption(f"Latest available transcript: {latest_filename}")
    else:
        st.info("No transcript is available yet. First transcribe a recording, or paste text below.")

    use_latest_col, clear_col = st.columns([1, 1])
    with use_latest_col:
        if st.button(
            "Use Latest Transcript",
            use_container_width=True,
            disabled=not bool(latest_transcript.strip())
        ):
            st.session_state["tanglish_source"] = latest_transcript
            st.rerun()
    with clear_col:
        if st.button("Clear text", use_container_width=True):
            st.session_state["tanglish_source"] = ""
            st.session_state.pop("converted_text", None)
            st.rerun()

    source=st.text_area(
        "Transcript to convert",
        height=220,
        key="tanglish_source",
        placeholder="Paste a transcript here, or click 'Use Latest Transcript'."
    )
    if st.button("Convert to Tanglish",type="primary"):
        if not source.strip(): st.warning("Enter a transcript first.")
        else:
            try:
                vocab=get_vocabulary(username)
                with st.spinner("Converting..."):
                    converted=convert_to_tanglish(source,vocabulary=vocab)
                st.session_state["converted_text"]=converted
            except Exception as exc: st.error(str(exc))
    if st.session_state.get("converted_text"):
        out=st.text_area("Editable Tanglish output",st.session_state.converted_text,height=220)
        st.download_button("Download Tanglish TXT",out,file_name="tanglish_transcript.txt")

elif page=="Custom vocabulary":
    st.title("Custom vocabulary")
    with st.form("vocab"):
        term=st.text_input("Original term or name"); spelling=st.text_input("Preferred Tanglish spelling"); note=st.text_input("Note (optional)")
        submit=st.form_submit_button("Save vocabulary")
    if submit:
        if term.strip() and spelling.strip():
            add_vocabulary(username,term.strip(),spelling.strip(),note.strip())
            try:
                from embeddings import add_vocabulary_to_index
                add_vocabulary_to_index(username,term.strip(),spelling.strip(),note.strip())
            except Exception as exc:
                st.warning(f"Vocabulary saved. Semantic search index was not updated: {exc}")
            st.success("Vocabulary saved.")
        else: st.warning("Enter both the original term and preferred spelling.")
    for item in get_vocabulary(username):
        st.write(f"**{item['term']}** → {item['spelling']}  {item['note']}")

elif page=="Settings & privacy":
    st.title("Settings & privacy")
    st.write(f"Account: **{username}**")
    st.markdown("### Audio processing")
    st.write("Local engine: Faster-Whisper. Audio is processed on this computer after the model is downloaded.")
    st.write("Cloud fallback: Groq. Selecting it uploads audio chunks to Groq's service; check its current privacy and retention terms before processing sensitive recordings.")
    st.markdown("### Storage and deletion")
    st.write("Audio and reports are stored under this application's local `data/` directory. Use History & reports to delete a report and its associated audio.")
    st.warning("This is a local prototype, not a hardened public multi-user deployment. Do not use sensitive recordings on a public server without HTTPS, encryption at rest, access controls, backups and a tested retention policy.")
    st.markdown("### Model configuration")
    st.write(f"Faster-Whisper model: `{os.getenv('FASTER_WHISPER_MODEL','small')}`")
    st.write(f"Groq transcription model: `{os.getenv('GROQ_TRANSCRIPTION_MODEL','whisper-large-v3')}`")
    st.write("Speaker identification is not supplied by the current transcription engines and is therefore not shown as if it were detected.")
