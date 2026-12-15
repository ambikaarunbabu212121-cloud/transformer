
"""Multilingual transcription with local-first Faster-Whisper and explicit Groq cloud fallback."""

import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from pydub import AudioSegment

load_dotenv()

MAX_CHUNK_MS = 8 * 60 * 1000
_LOCAL_MODEL = None
TARGET_BITRATE = "64k"
GROQ_MAX_BYTES = 24 * 1024 * 1024


def _configure_ffmpeg():
    custom = os.getenv("FFMPEG_BIN", "").strip()

    if custom and Path(custom).is_dir():
        os.environ["PATH"] = custom + os.pathsep + os.environ.get("PATH", "")

    AudioSegment.converter = os.getenv("FFMPEG_EXE") or "ffmpeg"
    AudioSegment.ffmpeg = AudioSegment.converter
    AudioSegment.ffprobe = os.getenv("FFPROBE_EXE") or "ffprobe"


def _load_audio(path):
    _configure_ffmpeg()

    try:
        return AudioSegment.from_file(str(path))
    except Exception as exc:
        raise RuntimeError(
            "Could not open this recording. Install FFmpeg and ensure "
            f"ffmpeg and ffprobe are on PATH. Audio reader details: {exc}"
        ) from exc


def _chunks(audio):
    for start in range(0, len(audio), MAX_CHUNK_MS):
        yield start, audio[start:start + MAX_CHUNK_MS]


def format_timestamp(seconds):
    """Convert seconds into HH:MM:SS format."""
    seconds = max(0, int(seconds))
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_timestamped_transcript(segments):
    """Build readable transcript lines containing start and end timestamps."""
    lines = []

    for seg in segments:
        text = (seg.get("text") or "").strip()

        if not text:
            continue

        start = format_timestamp(seg.get("start", 0))
        end = format_timestamp(seg.get("end", 0))

        review = " [REVIEW]" if seg.get("review_required") else ""

        lines.append(f"[{start} - {end}] {text}{review}")

    return "\n".join(lines)


def _flag_segment(seg):
    # This is a review heuristic, not a calibrated confidence score.
    text = (seg.get("text") or "").strip()
    reasons = []

    if not text:
        reasons.append("empty segment")

    if seg.get("avg_logprob") is not None:
        if float(seg["avg_logprob"]) < -1.0:
            reasons.append("low model log-probability")

    if seg.get("no_speech_prob") is not None:
        if float(seg["no_speech_prob"]) > 0.6:
            reasons.append("possible silence/no-speech")

    if text and (len(text) < 3 or re_only_symbols(text)):
        reasons.append("unusual short output")

    seg["review_required"] = bool(reasons)
    seg["review_reason"] = "; ".join(reasons)

    return seg


def re_only_symbols(text):
    return not any(
        ch.isalnum() or "\u0B80" <= ch <= "\u0BFF"
        for ch in text
    )


def _transcribe_local(chunks, progress_callback):
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "Local transcription is not installed. Run: "
            "pip install faster-whisper. Alternatively choose "
            "Groq cloud transcription in the app."
        ) from exc

    global _LOCAL_MODEL

    model_size = os.getenv("FASTER_WHISPER_MODEL", "small")
    device = os.getenv("FASTER_WHISPER_DEVICE", "cpu")
    compute = os.getenv("FASTER_WHISPER_COMPUTE_TYPE", "int8")

    if _LOCAL_MODEL is None:
        _LOCAL_MODEL = WhisperModel(
            model_size,
            device=device,
            compute_type=compute
        )

    model = _LOCAL_MODEL

    all_segments = []
    languages = []
    probabilities = []

    total = len(chunks)

    for index, (offset_ms, chunk) in enumerate(chunks, start=1):
        with tempfile.NamedTemporaryFile(
            suffix=".wav", delete=False
        ) as tmp:
            temp_path = tmp.name

        try:
            chunk.export(temp_path, format="wav")

            segments, info = model.transcribe(
                temp_path,
                beam_size=5,
                vad_filter=True
            )

            languages.append(info.language)
            probabilities.append(float(info.language_probability))

            offset = offset_ms / 1000

            for item in segments:
                seg = {
                    "start": round(float(item.start) + offset, 2),
                    "end": round(float(item.end) + offset, 2),
                    "text": item.text.strip(),
                    "avg_logprob": getattr(item, "avg_logprob", None),
                    "no_speech_prob": getattr(item, "no_speech_prob", None),
                }

                all_segments.append(_flag_segment(seg))

        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass

        if progress_callback:
            progress_callback(index, total)

    language = max(set(languages), key=languages.count) if languages else "unknown"

    lang_conf = (
        sum(probabilities) / len(probabilities)
        if probabilities else None
    )

    return all_segments, language, lang_conf


def _transcribe_groq(chunks, progress_callback):
    try:
        from groq import Groq
    except ImportError as exc:
        raise RuntimeError(
            "Groq package is missing. Install dependencies with "
            "pip install -r requirements.txt."
        ) from exc

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing from your local .env file."
        )

    client = Groq(api_key=api_key)

    model_name = os.getenv(
        "GROQ_TRANSCRIPTION_MODEL",
        "whisper-large-v3"
    )

    all_segments = []
    languages = []
    total = len(chunks)

    for index, (offset_ms, chunk) in enumerate(chunks, start=1):
        with tempfile.NamedTemporaryFile(
            suffix=".mp3", delete=False
        ) as tmp:
            temp_path = tmp.name

        try:
            chunk.export(
                temp_path,
                format="mp3",
                bitrate=TARGET_BITRATE
            )

            if os.path.getsize(temp_path) > GROQ_MAX_BYTES:
                raise RuntimeError(
                    "An audio chunk exceeds the cloud provider's "
                    "upload limit. Reduce chunk length or bitrate."
                )

            with open(temp_path, "rb") as fh:
                response = client.audio.transcriptions.create(
                    file=(f"chunk_{index}.mp3", fh.read()),
                    model=model_name,
                    response_format="verbose_json",
                    timestamp_granularities=["segment"],
                    temperature=0.0,
                )

            lang = getattr(response, "language", None)

            if lang:
                languages.append(str(lang))

            offset = offset_ms / 1000
            raw_segments = getattr(response, "segments", None) or []

            for item in raw_segments:
                if hasattr(item, "model_dump"):
                    item = item.model_dump()
                elif not isinstance(item, dict):
                    item = vars(item)

                seg = {
                    "start": round(float(item.get("start", 0)) + offset, 2),
                    "end": round(float(item.get("end", 0)) + offset, 2),
                    "text": str(item.get("text", "")).strip(),
                    "avg_logprob": item.get("avg_logprob"),
                    "no_speech_prob": item.get("no_speech_prob"),
                }

                all_segments.append(_flag_segment(seg))

            if not raw_segments:
                text = getattr(response, "text", "") or ""

                all_segments.append(_flag_segment({
                    "start": round(offset, 2),
                    "end": round(offset + len(chunk) / 1000, 2),
                    "text": text.strip(),
                    "avg_logprob": None,
                    "no_speech_prob": None,
                    "timestamp_estimated": True
                }))

        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass

        if progress_callback:
            progress_callback(index, total)

    language = max(set(languages), key=languages.count) if languages else "unknown"

    return all_segments, language, None


def transcribe_audio(audio_path, progress_callback=None, engine="local"):
    """Return transcript text, timestamps, language and processing details."""

    path = Path(audio_path)

    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")

    audio = _load_audio(path)
    duration = len(audio) / 1000

    if duration <= 0:
        raise ValueError("The uploaded recording is empty.")

    chunks = list(_chunks(audio))

    if not chunks:
        raise ValueError("No audio data was found in the recording.")

    if progress_callback:
        progress_callback(0, len(chunks))

    if engine == "local":
        segments, language, language_confidence = _transcribe_local(
            chunks, progress_callback
        )

        engine_label = (
            f"Local Faster-Whisper "
            f"({os.getenv('FASTER_WHISPER_MODEL', 'small')})"
        )

    elif engine == "groq":
        segments, language, language_confidence = _transcribe_groq(
            chunks, progress_callback
        )

        engine_label = (
            f"Groq cloud "
            f"({os.getenv('GROQ_TRANSCRIPTION_MODEL', 'whisper-large-v3')})"
        )

    else:
        raise ValueError(
            "Unknown transcription engine. Choose local or groq."
        )

    # Preserve both timestamped and plain transcript versions.
    plain_text = " ".join(
        seg["text"] for seg in segments if seg.get("text")
    ).strip()

    transcript = format_timestamped_transcript(segments)

    flagged = sum(
        1 for seg in segments if seg.get("review_required")
    )

    notes = (
        f"{flagged} segment(s) flagged for manual review using "
        "available model metadata and text heuristics. "
        "Flags are not guaranteed confidence scores."
    )

    return {
        "text": transcript,
        "plain_text": plain_text,
        "duration": duration,
        "language": language,
        "language_confidence": language_confidence,
        "segments": segments,
        "engine": engine_label,
        "quality_notes": notes,
    }
