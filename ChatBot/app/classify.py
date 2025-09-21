# app/classify.py
from transformers import pipeline
from .config import settings

labels = settings.labels

def _zero_shot():
    return pipeline("zero-shot-classification",
                    model=settings.zero_shot_model, device_map="auto")

_zs = None

def classify_text(text: str) -> str:
    global _zs
    text = (text or "")[:2000]
    text_low = text.lower()

    # 1) Motorsport guard — force 'sports' for common F1 cues
    if any(k in text_low for k in [
        "f1", "formula 1", "grand prix", "gp",
        "motorsport", "verstappen", "piastri", "ricciardo",
        "pole", "grid", "pit stop"
    ]):
        return "sports"

    # 2) Fallback keyword rules (keep as-is / extend if needed)
    rules = {
        "sports": ["sport", "match", "tournament", "goal", "afl", "nrl",
                   "cricket", "tennis", "football", "f1"],
        "finance": ["asx", "shares", "stocks", "interest rate", "budget",
                    "inflation", "economy", "rba", "earnings"],
        "music": ["album", "song", "tour", "band", "singer", "aria",
                  "concert", "gig"],
        "lifestyle": ["travel", "food", "health", "fashion", "wellness",
                      "home", "style"],
    }
    for label, kws in rules.items():
        if any(k in text_low for k in kws):
            return label

    # 3) Zero-shot as the final fallback
    if _zs is None:
        try:
            _zs = _zero_shot()
        except Exception:
            _zs = None
    if _zs:
        res = _zs(text, labels=labels, multi_label=False)
        return res["labels"][0]

    return "lifestyle"  # final safety default
