
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def convert_to_tanglish(text, vocabulary=None, retrieved_terms=None):
    """
    Convert Tamil, English or mixed-language transcripts into natural Tanglish.
    """

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing from .env")

    model = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-120b"
    ).strip()

    client = Groq(api_key=api_key)

    vocabulary_text = "\n".join(
        str(item) for item in (vocabulary or [])
    )

    retrieved_text = "\n".join(
        str(item) for item in (retrieved_terms or [])
    )

    prompt = f"""
You are an expert Tamil-English Tanglish transcription editor.

Convert the supplied transcript into natural, readable Tanglish.
Write Tamil words using English alphabets.
Preserve English words naturally.
Do not translate the meaning or add new information.
Preserve names, numbers and original intent.

Custom vocabulary:
{vocabulary_text}

Relevant vocabulary:
{retrieved_text}

Transcript:
{text}
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a professional Tanglish conversion assistant."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content.strip()
