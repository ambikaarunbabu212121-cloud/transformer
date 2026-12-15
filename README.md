# Voice-to-Text Agent

A Streamlit, local-first multilingual transcription prototype. Each uploaded recording is processed independently and receives its own PDF and TXT report.

## Included features

- Single or batch upload: MP3, WAV, M4A, MP4, OGG and FLAC.
- Local-first speech recognition with Faster-Whisper; optional Groq cloud fallback.
- Automatic language detection and timestamped segments.
- Long recordings split into ordered 8-minute chunks and reassembled in original order.
- One `[file-name]_transcript.pdf` and `.txt` report per recording.
- Review flags using available model metadata and conservative text heuristics.
- Batch progress and per-file error log; one failure does not stop later files.
- Local SQLite accounts, PBKDF2 password hashes, per-user history and custom vocabulary.
- Optional multilingual FAISS vocabulary search and Groq Tanglish conversion.
- History report download and deletion of the associated audio file.

## Requirements

- Windows 10/11 or Linux; Python 3.12 recommended.
- FFmpeg and FFprobe installed and available on PATH.
- Internet for first model download and optional Groq cloud features.
- Local model resources: `small` is the default. Larger Faster-Whisper models need more RAM/compute.

## Windows setup

Open PowerShell in this folder:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install --upgrade pip
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Add `GROQ_API_KEY` only if you want cloud transcription or Tanglish conversion. Local transcription does not require an API key.

Check FFmpeg:

```powershell
ffmpeg -version
ffprobe -version
```

Start the app:

```powershell
.\.venv312\Scripts\python.exe -m streamlit run app.py
```

Open `http://localhost:8501`.

## Local and cloud processing

**Local (private) is the default.** Faster-Whisper downloads the selected model the first time and performs transcription on the computer running Streamlit. Set `FASTER_WHISPER_MODEL` to `tiny`, `base`, `small`, `medium` or `large-v3` as hardware permits.

**Groq cloud fallback is optional.** Selecting it sends audio chunks to Groq. Review the provider's current terms, privacy and retention information before using recordings containing personal or confidential information.

## Report notes and limitations

- A detected language and language probability are reported by Faster-Whisper. Cloud response language is reported when supplied; a confidence probability is not invented when the provider does not supply one.
- Review flags are indicators based on model segment metadata and simple text checks. They are **not calibrated confidence scores** and must be checked by a person.
- Current transcription engines do not provide speaker diarization in this app. Speaker labels are explicitly marked as unavailable rather than fabricated.
- Some cloud model/API combinations may not return timestamped segments. In that case the report labels timing as estimated or unavailable.
- Accuracy targets (WER/CER <=15%), >=95% language detection, 10-language coverage and cost per minute require a real reference test set. They are not claimed as passed by this code.
- This prototype stores data locally, but it is not hardened for public multi-user hosting. Do not expose it to the public internet or use sensitive recordings without HTTPS, encryption at rest, robust access controls, backups, retention controls and a security review.

## Privacy and deletion

Account history and recordings are stored in `data/`. Use **History & reports → Delete this report and its stored audio** to remove an individual report and its linked recording. Back up data before deleting. Removing a report does not remove copies previously downloaded by the user or sent to a cloud provider.

## Project files

- `app.py` — Streamlit interface, batch workflow and reports
- `transcription.py` — local/cloud engines, audio splitting and timestamps
- `utils.py` — local authentication, storage, history and deletion
- `document_generator.py` — PDF, TXT and DOCX output
- `tanglish_converter.py` — optional Groq Tanglish conversion
- `embeddings.py` — optional FAISS vocabulary search
- `requirements.txt` — dependencies
- `.env.example` — safe configuration template

- ## 📸 Application Screenshots

### 1. Dashboard
![Voice-to-Text Agent Dashboard](screenshots/dashboard.png)

### 2. Audio Transcription
![Audio Transcription](screenshots/transcription.png)

### 3. History and Reports
![History and Reports](screenshots/history.png)

### 4. Tanglish Conversion
![Tanglish Conversion](screenshots/tanglish-conversion.png)
