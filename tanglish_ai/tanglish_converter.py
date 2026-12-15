
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def convert_to_tanglish(text, vocabulary=None, retrieved_terms=None):
    """
    Convert English, Tamil and mixed-language transcripts
    into natural conversational Tanglish.
    """

    if not text or not text.strip():
        raise ValueError("Transcript is empty. Please provide text to convert.")

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing from your local .env file."
        )

    model = os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-120b"
    ).strip()

    client = Groq(api_key=api_key)

    # Prepare custom vocabulary
    vocab_lines = []

    for item in vocabulary or []:
        if isinstance(item, dict):
            vocab_lines.append(
                f"{item.get('term', '')} -> "
                f"{item.get('spelling', '')} "
                f"({item.get('note', '')})"
            )
        else:
            vocab_lines.append(str(item))

    for item in retrieved_terms or []:
        if isinstance(item, dict):
            vocab_lines.append(
                f"{item.get('term', '')} -> "
                f"{item.get('spelling', '')}"
            )
        else:
            vocab_lines.append(str(item))

    vocabulary_text = "\n".join(vocab_lines)

    prompt = f"""
You are an expert Tamil-English conversational Tanglish editor.

YOUR MAIN TASK:
Convert the complete transcript into natural spoken Tamil
written using English alphabets (Tanglish).

IMPORTANT:
The input may contain:
1. Completely English speech.
2. Completely Tamil speech.
3. Mixed Tamil-English speech.

CONVERSION RULES:

1. Convert English sentences into natural conversational Tamil
   written using English alphabets.

2. Convert Tamil sentences into readable Tanglish.

3. For mixed Tamil-English speech, preserve natural code-switching.

4. Do NOT leave complete English sentences unchanged.
   English speech must also be converted into Tanglish.

5. Keep commonly used technical words in English where appropriate,
   including AI, API, Speech-to-Text, Text-to-Speech,
   software, platform and applications.

6. Preserve people's names, company names, product names
   and technical abbreviations.

7. Use natural spoken Tamil, not formal literary Tamil.

8. Do not translate Tamil into English.

9. Do not summarize, shorten, invent or omit spoken information.

10. Preserve the original meaning and sentence order.

11. Preserve every timestamp exactly as provided.
    Never remove, modify or regenerate timestamps.

12. Keep each timestamp attached to its corresponding sentence.

13. Preserve speaker names and labels when present.

14. Apply the preferred vocabulary consistently.

TANGLISH STYLE EXAMPLES:

English:
Hello everyone, my name is Tom.

Tanglish:
Hello ellarukkum, en peyar Tom.

English:
Today I have two awesome colleagues with me.

Tanglish:
Innaikku en kooda rendu awesome colleagues irukkaanga.

English:
Let's get started.

Tanglish:
Vaanga, start pannalaam.

English:
How do we integrate the APIs?

Tanglish:
API-gala eppadi integrate panrom?

English:
We can support different use cases.

Tanglish:
Different use cases-ku namma support panna mudiyum.

TIMESTAMP FORMAT:
[00:00:00 - 00:00:07] Converted Tanglish sentence.

PREFERRED VOCABULARY:
{vocabulary_text}

TRANSCRIPT TO CONVERT:
{text}

FINAL INSTRUCTIONS:

Return the complete converted transcript only.

Do not include an introduction, explanation, summary,
English translation or additional comments.

Do not remove or change timestamps.

Convert all English conversational sentences into natural Tanglish.
"""


    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a professional Tamil-English "
                    "conversational Tanglish transcription editor. "
                    "You must convert English speech into natural "
                    "spoken Tamil written in English letters."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    result = response.choices[0].message.content

    if not result:
        raise RuntimeError(
            "The Tanglish conversion model returned an empty response."
        )

    return result.strip()
