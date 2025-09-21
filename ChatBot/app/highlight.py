from collections import Counter, defaultdict
from datetime import datetime, timezone
from .models import Article, Highlight
from .config import settings

def score_articles(articles: list[Article]) -> dict[int, float]:
    # Higher when multiple sources report same cluster; boost recency & title length as a weak proxy for richness.
    now = datetime.now(timezone.utc).timestamp()
    by_cluster = Counter(a.cluster_id for a in articles if a.cluster_id is not None)
    scores: dict[int, float] = {}
    for a in articles:
        freshness = max(0.1, 1.0 - min(86400, (now - a.published_at.timestamp()))/86400)  # last 24h
        cluster_boost = 1.0 + (by_cluster.get(a.cluster_id, 1) - 1) * 0.5
        richness = min(1.0, len((a.summary or a.content or a.title)) / 1000.0)
        scores[a.id] = 0.6*cluster_boost + 0.3*freshness + 0.1*richness
    return scores

def select_highlights(session, day_key: str):
    q = session.query(Article).filter(Article.published_at >= f"{day_key} 00:00:00").all()
    by_cat: dict[str, list[Article]] = defaultdict(list)
    for a in q: by_cat[a.category].append(a)

    scores = score_articles(q)
    session.query(Highlight).filter(Highlight.day_key==day_key).delete()
    for cat, items in by_cat.items():
        items_sorted = sorted(items, key=lambda a: scores[a.id], reverse=True)[:settings.top_n_per_category]
        for rank, a in enumerate(items_sorted, start=1):
            session.add(Highlight(day_key=day_key, category=cat, article_id=a.id, rank=rank, score=scores[a.id]))
    session.commit()
