from fastapi import FastAPI, Depends, Query
from fastapi.responses import JSONResponse
from datetime import date
from typing import Optional
from sqlalchemy.orm import Session
from ..db import get_session, Base, engine
from ..models import Highlight
from ..ingest.pipeline import run_ingest
from ..rag import build_index, answer

Base.metadata.create_all(bind=engine)
app = FastAPI(title="News Highlights & Chatbot (AU)")

@app.post("/ingest")
def trigger_ingest(days: Optional[int] = None):
    run_ingest(days=days)
    return {"status": "ok"}

@app.post("/index")
def build(day_key: Optional[str] = None, session: Session = Depends(get_session)):
    n = build_index(session, day_key=day_key or date.today().isoformat())
    return {"indexed": n}

@app.get("/highlights")
def highlights(day_key: Optional[str] = None, session: Session = Depends(get_session)):
    day_key = day_key or date.today().isoformat()
    hs = (session.query(Highlight)
                .filter(Highlight.day_key==day_key)
                .order_by(Highlight.category, Highlight.rank)
                .all())
    out = []
    for h in hs:
        a = h.article
        out.append({
            "category": h.category, "rank": h.rank, "score": h.score,
            "title": a.title, "source": a.source, "author": a.author,
            "url": a.url, "published_at": a.published_at.isoformat()
        })
    return out

@app.get("/chat")
def chat(q: str = Query(..., description="Question about today's news highlights"),
         session: Session = Depends(get_session)):
    res = answer(session, q)
    return JSONResponse(res)
