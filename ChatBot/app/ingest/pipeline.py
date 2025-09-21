# app/ingest/pipeline.py
import argparse
import os
from datetime import datetime, timezone, timedelta, date

from sqlalchemy import select

from ..db import Base, engine, SessionLocal
from ..models import Article, Embedding
from ..config import settings
from ..utils.text import normalize_whitespace
from ..classify import classify_text
from ..dedup import embed_texts, cluster_by_similarity
from ..highlight import select_highlights
from .rss_fetcher import load_feeds, fetch_feed


def run_ingest(days: int | None = None, force: bool = False) -> None:
    """
    Fetch -> classify -> deduplicate -> select highlights.
    If force=True, existing URLs are UPDATED (upsert) instead of skipped.
    """
    Base.metadata.create_all(bind=engine)

    feeds = load_feeds(os.path.join(os.path.dirname(__file__), "rss_feeds.yml"))
    cutoff = datetime.now(timezone.utc) - timedelta(days=days or settings.days_back)

    collected: list[Article] = []
    fetched_total = 0
    skipped_old = 0
    skipped_dup = 0
    upserts = 0
    inserts = 0

    with SessionLocal() as s:
        for f in feeds:
            items = fetch_feed(f["url"], max_items=settings.max_items_per_feed)
            fetched_total += len(items)

            for it in items:
                # Time window filter
                if it["published_at"] < cutoff:
                    skipped_old += 1
                    continue

                # Look up by unique URL
                existing: Article | None = s.scalar(select(Article).where(Article.url == it["url"]))

                # Decide insert / update / skip
                if existing is not None and not force:
                    skipped_dup += 1
                    continue

                content = it["summary"]
                category = classify_text(f"{it['title']}. {content}")

                if existing is None:
                    # INSERT
                    a = Article(
                        url=it["url"],
                        source=f["name"],
                        author=it.get("author") or "",
                        title=normalize_whitespace(it["title"]),
                        summary=normalize_whitespace(it["summary"]),
                        content=normalize_whitespace(content),
                        published_at=it["published_at"],
                        category=category,
                    )
                    s.add(a)
                    s.flush()  # obtain id
                    inserts += 1
                else:
                    # UPDATE (UPSERT path)
                    a = existing
                    a.source = f["name"]
                    a.author = it.get("author") or ""
                    a.title = normalize_whitespace(it["title"])
                    a.summary = normalize_whitespace(it["summary"])
                    a.content = normalize_whitespace(content)
                    a.published_at = it["published_at"]
                    a.category = category
                    upserts += 1

                collected.append(a)

        s.commit()

        # --- Dedup clustering over the items we touched in THIS run ---
        texts = [f"{a.title}. {a.summary}" for a in collected]
        if len(texts) >= 2:
            X = embed_texts(texts)
            labels = cluster_by_similarity(X, settings.sim_threshold)
            for idx, (a, lab) in enumerate(zip(collected, labels)):
                a.cluster_id = int(lab)

                # Upsert embedding for this article
                emb: Embedding | None = s.scalar(select(Embedding).where(Embedding.article_id == a.id))
                vec = X[idx].tobytes()
                if emb is None:
                    s.add(Embedding(article_id=a.id, vector=vec))
                else:
                    emb.vector = vec

            s.commit()

        elif len(texts) == 1:
            # Single item → single cluster id
            collected[0].cluster_id = 0
            # Ensure embedding exists as well
            X = embed_texts([texts[0]])
            emb: Embedding | None = s.scalar(select(Embedding).where(Embedding.article_id == collected[0].id))
            vec = X[0].tobytes()
            if emb is None:
                s.add(Embedding(article_id=collected[0].id, vector=vec))
            else:
                emb.vector = vec
            s.commit()
        # else: nothing collected on this run

        # --- Select highlights for today ---
        day_key = date.today().isoformat()
        select_highlights(s, day_key=day_key)

    print(
        "Ingest complete. "
        f"Fetched: {fetched_total}, added: {inserts}, upserts: {upserts}, "
        f"skipped_old: {skipped_old}, skipped_dup: {skipped_dup}. "
        f"Highlights selected for {day_key}."
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=None, help="How many days back to ingest")
    ap.add_argument("--force", action="store_true", help="Insert or UPDATE even if URL exists")
    args = ap.parse_args()
    run_ingest(days=args.days, force=args.force)
