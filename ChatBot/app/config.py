# app/config.py
from pydantic import BaseModel
import os

# NEW: load .env for backend
try:
    from dotenv import load_dotenv, find_dotenv
    load_dotenv(find_dotenv(), override=False)
except Exception:
    pass

class Settings(BaseModel):
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./news.db")
    data_dir: str = os.getenv("DATA_DIR", "./data")

    labels: list[str] = os.getenv("LABELS", "sports,lifestyle,music,finance").split(",")
    zero_shot_model: str = os.getenv("ZERO_SHOT_MODEL", "facebook/bart-large-mnli")
    embed_model: str = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    sim_threshold: float = float(os.getenv("SIM_THRESHOLD", "0.82"))
    top_n_per_category: int = int(os.getenv("TOP_N_PER_CATEGORY", "5"))
    max_items_per_feed: int = int(os.getenv("MAX_ITEMS_PER_FEED", "200"))
    days_back: int = int(os.getenv("DAYS_BACK", "1"))

    index_path: str = os.getenv("INDEX_PATH", "./data/faiss.index")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")

settings = Settings()
os.makedirs(settings.data_dir, exist_ok=True)
