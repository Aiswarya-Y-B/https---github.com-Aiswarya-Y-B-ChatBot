import os, faiss, numpy as np
from datetime import date
from sqlalchemy.orm import Session
from transformers import pipeline
from .config import settings
from .models import Highlight, Article
from .dedup import embed_texts

SUMMARIZER = None

def _summarizer():
    global SUMMARIZER
    if SUMMARIZER is None:
        # Use a light model by default; swap to OpenAI in production if desired.
        SUMMARIZER = pipeline("summarization", model="facebook/bart-large-cnn")
    return SUMMARIZER

def build_index(session: Session, path: str | None = None, day_key: str | None = None):
    path = path or settings.index_path
    day_key = day_key or date.today().isoformat()
    hs = (session.query(Highlight)
                .filter(Highlight.day_key==day_key)
                .order_by(Highlight.category, Highlight.rank)
                .all())
    docs = []
    meta = []
    for h in hs:
        a = h.article
        text = f"{a.title}. {a.summary or a.content} (Source: {a.source})"
        docs.append(text)
        meta.append({"article_id": a.id, "title": a.title, "source": a.source, "url": a.url, "category": a.category})

    if not docs:
        if os.path.exists(path): os.remove(path)
        return 0

    X = embed_texts(docs).astype("float32")
    index = faiss.IndexFlatIP(X.shape[1])
    faiss.normalize_L2(X)
    index.add(X)

    faiss.write_index(index, path)
    (pathlib := __import__("pathlib")).Path(settings.data_dir).mkdir(parents=True, exist_ok=True)
    with open(os.path.join(settings.data_dir, "meta.json"), "w", encoding="utf-8") as f:
        __import__("json").dump(meta, f, ensure_ascii=False, indent=2)
    return len(docs)

def answer(session: Session, question: str, k: int = 5):
    path = settings.index_path
    if not os.path.exists(path) or not os.path.exists(os.path.join(settings.data_dir, "meta.json")):
        return {"answer": "Index not ready. Please run ingest to build highlights first.", "contexts": []}

    import json
    meta = json.load(open(os.path.join(settings.data_dir, "meta.json"), "r", encoding="utf-8"))
    index = faiss.read_index(path)
    qv = embed_texts([question]).astype("float32")
    faiss.normalize_L2(qv)
    D, I = index.search(qv, min(k, index.ntotal))
    ctxs = []
    for idx in I[0]:
        m = meta[idx]
        a = session.get(Article, m["article_id"])
        ctxs.append({"title": a.title, "snippet": (a.summary or a.content)[:400], "source": a.source, "url": a.url})
    # Summarize contexts as an answer
    joined = " ".join([c["snippet"] for c in ctxs])
    ans = _summarizer()(joined[:3500], max_length=180, min_length=60, do_sample=False)[0]["summary_text"]
    return {"answer": ans, "contexts": ctxs}
