"""Optional per-user semantic search for custom vocabulary."""
import json
import os
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np
from utils import user_folder

load_dotenv()
MODEL_NAME=os.getenv("EMBEDDING_MODEL","intfloat/multilingual-e5-base")
_MODEL=None

def _model():
    global _MODEL
    if _MODEL is None:
        _MODEL=SentenceTransformer(MODEL_NAME)
    return _MODEL

def _paths(username):
    folder=user_folder(username)/"vectorstores"
    return folder/"vocabulary.faiss",folder/"vocabulary.json"

def _load(username):
    ip,mp=_paths(username)
    if ip.exists() and mp.exists():
        return faiss.read_index(str(ip)),json.loads(mp.read_text(encoding="utf-8"))
    return None,[]

def add_vocabulary_to_index(username,term,spelling,note=""):
    index,metadata=_load(username)
    text=f"{term}. Preferred spelling: {spelling}. {note}".strip()
    vector=_model().encode([f"passage: {text}"],normalize_embeddings=True).astype("float32")
    if index is None: index=faiss.IndexFlatIP(vector.shape[1])
    index.add(vector); metadata.append({"term":term,"spelling":spelling,"note":note})
    ip,mp=_paths(username); faiss.write_index(index,str(ip))
    mp.write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")

def search_vocabulary(username,query,top_k=8):
    index,metadata=_load(username)
    if index is None or not metadata:return []
    vector=_model().encode([f"query: {query}"],normalize_embeddings=True).astype("float32")
    scores,ids=index.search(vector,min(top_k,len(metadata)))
    return [dict(metadata[int(i)],score=float(s)) for s,i in zip(scores[0],ids[0]) if i>=0 and s>0.2]
