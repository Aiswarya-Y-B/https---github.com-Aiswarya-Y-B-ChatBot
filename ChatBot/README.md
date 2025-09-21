# AI‑Powered News Aggregation & Chatbot (Australia)

This reference implementation ingests Australian news (via RSS or APIs), classifies into sports, lifestyle, music, finance, deduplicates similar stories across outlets, ranks daily highlights, renders a small UI, and exposes a chatbot with RAG over the daily highlights.

> Designed to be runnable locally with CPU. You can swap models or providers via `.env`.

---

## Quick start

```bash
# 1) Python env
python -m venv .venv 
.venv/bin/activate

pip install -r requirements.txt

# 2) First‑time setup
python -m nltk.downloader punkt

# 3) Create DB & run a one‑off ingest
cp .env.sample .env   # (edit as needed)
python -m app.ingest.pipeline --days 1

# 4) Launch API (FastAPI) and UI (Streamlit) in separate terminals
uvicorn app.api.main:app --reload --port 8000
streamlit run app/ui/streamlit_app.py --server.port 8501
```

Open:
- API Docs: http://localhost:8000/docs
- UI: http://localhost:8501

---

## What it does

1. **Ingest**: Pulls items from configured RSS feeds (see `app/ingest/rss_feeds.yml`). Normalizes fields.
2. **Classify**: Zero‑shot text classifier (BART MNLI) or fallback keyword rules → `sports|lifestyle|music|finance`.
3. **Deduplicate**: Embeddings (`sentence-transformers/all-MiniLM-L6-v2`) + cosine similarity → clusters duplicates.
4. **Rank highlights**: Scores by cross‑source agreement, recency, keywords → top N per category per day.
5. **RAG Chatbot**: FAISS index over daily highlights; answers questions using retrieved context + summarizer.
6. **UI**: Streamlit dashboard shows daily highlights with title, author/source, frequency, and links.

---

## Configuration

- `.env` controls keys and thresholds. See `.env`.
- `app/ingest/rss_feeds.yml` lists Australian outlets (RSS). You can add more.
- Set `OPENAI_API_KEY` to use OpenAI for generation; otherwise defaults to local HF summarizer.

---

## Tests

```bash
pytest -q
```

---

## Project structure

```
app/
  api/main.py                # FastAPI endpoints (ingest trigger, highlights, chatbot)
  classify.py                # Zero-shot + keyword fallback
  config.py                  # Settings from env
  db.py                      # SQLAlchemy session + engine
  dedup.py                   # Embedding & clustering utilities
  highlight.py               # Scoring & selection of daily highlights
  models.py                  # SQLAlchemy ORM models
  rag.py                     # FAISS index + answer generation
  utils/text.py              # Normalization, cleaning
  ingest/
    pipeline.py              # Orchestrates ingest→classify→dedup→rank
    rss_fetcher.py           # Feedparser‑based fetcher
    rss_feeds.yml            # AU feeds (editable)
  ui/streamlit_app.py        # Simple dashboard
tests/
  test_classify.py
  test_dedup.py
```

---

## Notes

- This is a reference build with reasonable defaults. In production, add observability, retries, and robust error handling.
- For GPU acceleration, install `faiss-gpu` and model‑specific CUDA wheels.
