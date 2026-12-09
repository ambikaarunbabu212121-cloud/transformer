
import os
import time
from dotenv import load_dotenv
from groq import Groq
from pydub import AudioSegment

load_dotenv()

def transcribe_audio(audio_path, progress_callback=None):
    """
    Transcribe MP3, WAV and M4A files using Groq Whisper.
    Returns: transcript text and audio duration in seconds.
    """

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing from .env")

    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    # Configure FFmpeg
    ffmpeg_bin = (
        r"C:\Users\HP\AppData\Local\Microsoft\WinGet\Packages"
        r"\Gyan.FFmpeg.Shared_Microsoft.Winget.Source_8wekyb3d8bbwe"
        r"\ffmpeg-9.1-full_build-shared\bin"
    )

    os.environ["PATH"] = (
        ffmpeg_bin + os.pathsep + os.environ.get("PATH", "")
    )

    AudioSegment.converter = os.path.join(ffmpeg_bin, "ffmpeg.exe")
    AudioSegment.ffmpeg = AudioSegment.converter
    AudioSegment.ffprobe = os.path.join(ffmpeg_bin, "ffprobe.exe")

    # Read audio duration
    audio = AudioSegment.from_file(audio_path)
    duration = len(audio) / 1000

    if progress_callback:
        progress_callback(0, 1)

    client = Groq(api_key=api_key)

    filename = os.path.basename(audio_path)

    with open(audio_path, "rb") as audio_file:
        result = client.audio.transcriptions.create(
            file=(filename, audio_file.read()),
            model=os.getenv(
                "GROQ_TRANSCRIPTION_MODEL",
                "whisper-large-v3"
            ),
            response_format="json",
            temperature=0.0
        )

    if progress_callback:
        progress_callback(1, 1)

    return result.text, duration
