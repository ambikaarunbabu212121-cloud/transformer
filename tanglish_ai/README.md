# 🎙️ Voice-to-Text Agent

**A Local-First Multilingual AI Speech Transcription Application**

Voice-to-Text Agent is a Streamlit-based application that converts audio recordings into text using AI-powered speech recognition. It supports multiple audio formats, automatic language detection, timestamped transcripts, Tanglish conversion and downloadable reports.

## ✨ Key Features

- **Multiple Audio Formats:** Supports MP3, WAV, M4A, MP4, OGG and FLAC.
- **Batch Processing:** Upload multiple recordings and process them independently.
- **AI Speech Recognition:** Local transcription using Faster-Whisper.
- **Cloud Fallback:** Optional Groq cloud transcription.
- **Language Detection:** Automatically detects the spoken language.
- **Timestamped Transcripts:** Generates transcripts with timestamps.
- **Long Audio Support:** Splits long recordings into ordered 8-minute chunks.
- **PDF and TXT Reports:** Generates separate reports for each recording.
- **Tanglish Conversion:** Converts English, Tamil and mixed-language transcripts into conversational Tanglish.
- **Custom Vocabulary:** Supports preferred spellings for specific words and technical terms.
- **Transcription History:** Stores user history and reports locally.
- **Review Flags:** Highlights sections that may need manual checking.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Backend |
| Streamlit | User interface |
| Faster-Whisper | Local speech recognition |
| Groq API | Optional cloud transcription and Tanglish conversion |
| SQLite | Local data storage |
| FAISS | Vocabulary search |
| Sentence Transformers | Multilingual embeddings |
| ReportLab | PDF generation |
| python-docx | Word document generation |
| FFmpeg | Audio processing |

## 💻 System Requirements

- Windows 10/11 or Linux
- Python 3.12
- FFmpeg and FFprobe
- Internet connection for initial model download and optional cloud features

## 🚀 Installation and Setup

### 1. Clone the repository

```powershell
git clone -b tanglish-ai-update https://github.com/ambikaarunbabu212121-cloud/transformer.git
```

### 2. Open the application folder

```powershell
cd transformer\tanglish_ai
```

### 3. Create a virtual environment

```powershell
py -3.12 -m venv .venv312
```

### 4. Activate the environment

```powershell
.\.venv312\Scripts\Activate.ps1
```

### 5. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 6. Configure environment variables

```powershell
Copy-Item .env.example .env
notepad .env
```

Add your Groq API key if you want to use optional cloud transcription or Tanglish conversion.

Keep your actual `.env` file private. Never upload API keys to GitHub.

### 7. Verify FFmpeg

```powershell
ffmpeg -version
ffprobe -version
```

### 8. Run the application

```powershell
python -m streamlit run app.py
```

Open the application in your browser:

http://localhost:8501

## 🔒 Local and Cloud Processing

**Local Processing – Faster-Whisper**

- Processes audio on the computer running the application.
- Does not require a Groq API key.
- Downloads the selected speech recognition model when needed.

**Optional Cloud Processing – Groq**

- Requires an internet connection and API key.
- Sends audio to the cloud provider for processing.
- Review the provider's privacy and data-retention policies before uploading confidential recordings.

## 📄 Generated Reports

Each successfully processed recording receives its own PDF and TXT report.

Reports can include:
- Recording filename
- Report ID and creation date
- Audio duration
- Detected language
- Timestamped transcript
- Review indicators
- Processing information

## ⚠️ Current Limitations

- Review flags are indicators, not calibrated confidence scores.
- Speaker diarization is not implemented.
- Some cloud transcription responses may not provide exact timestamps.
- Accuracy and language-detection targets require formal testing against reference transcripts.
- The application is a local prototype and is not hardened for public multi-user deployment.

## 🔐 Privacy

User history and recordings are stored locally in the application's data directory.

The application includes report and associated audio deletion functionality. Downloaded reports and copies sent to cloud providers are not automatically deleted.

Do not expose the prototype publicly without appropriate security, encryption, access-control and privacy reviews.

## 📁 Project Structure

```text
tanglish_ai/
│
├── app.py
├── transcription.py
├── tanglish_converter.py
├── document_generator.py
├── embeddings.py
├── utils.py
├── requirements.txt
├── .env.example
├── TESTING_CHECKLIST.md
└── README.md
```

## 🧪 Testing

Use `TESTING_CHECKLIST.md` to verify:

- Supported audio formats
- Multiple-file processing
- Long recordings
- Timestamp accuracy
- PDF and TXT report generation
- Language detection
- Local and cloud transcription
- Data separation and deletion

Accuracy and performance results should only be reported after testing with representative recordings.

## 👩‍💻 Author

**Ambika A**

Project: Voice-to-Text Agent

GitHub: https://github.com/ambikaarunbabu212121-cloud/transformer

---

*Voice-to-Text Agent – Making multilingual speech transcription easier with AI.*
