import json
import os
from pathlib import Path

import faiss
import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

from utils import user_folder

load_dotenv()
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
_MODEL = None

def _model():
    global _MODEL
    if _MODEL is None:
        _MODEL = SentenceTransformer(MODEL_NAME)
    return _MODEL

def _index_paths(username):
    folder = user_folder(username) / "vectorstores"
    return folder / "vocabulary.faiss", folder / "vocabulary.json"

def _load(username):
    index_path, meta_path = _index_paths(username)
    if index_path.exists() and meta_path.exists():
        return faiss.read_index(str(index_path)), json.loads(meta_path.read_text(encoding="utf-8"))
    return None, []

def add_vocabulary_to_index(username, term, spelling, note=""):
    index, metadata = _load(username)
    text = f"{term}. Preferred Tanglish spelling: {spelling}. {note}".strip()
    vector = _model().encode([f"passage: {text}"], normalize_embeddings=True).astype("float32")
    if index is None:
        index = faiss.IndexFlatIP(vector.shape[1])
    if index.d != vector.shape[1]:
        raise RuntimeError("Saved vocabulary index uses a different embedding dimension. Remove this account's vectorstore and add the vocabulary again.")
    index.add(vector)
    metadata.append({"term": term, "spelling": spelling, "note": note, "text": text})
    index_path, meta_path = _index_paths(username)
    faiss.write_index(index, str(index_path))
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

def search_vocabulary(username, query, top_k=8):
    index, metadata = _load(username)
    if index is None or not metadata:
        return []
    vector = _model().encode([f"query: {query}"], normalize_embeddings=True).astype("float32")
    scores, ids = index.search(vector, min(top_k, len(metadata)))
    found = []
    for score, idx in zip(scores[0], ids[0]):
        if idx >= 0 and score > 0.20:
            item = metadata[int(idx)].copy()
            item["score"] = float(score)
            found.append(item)
    return found
