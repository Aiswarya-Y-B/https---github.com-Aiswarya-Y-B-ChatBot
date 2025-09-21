from __future__ import annotations
import feedparser, requests, yaml
from datetime import datetime, timezone
from ..utils.text import clean_html, normalize_whitespace

def load_feeds(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["feeds"]

def fetch_feed(feed_url: str, max_items: int = 200) -> list[dict]:
    parsed = feedparser.parse(feed_url)
    items = []
    for e in parsed.entries[:max_items]:
        title = normalize_whitespace(e.get("title", ""))
        summary = clean_html(e.get("summary", ""))
        link = e.get("link")
        author = e.get("author", "")
        published = e.get("published_parsed") or e.get("updated_parsed")
        if published:
            from time import mktime
            published_at = datetime.fromtimestamp(mktime(published), tz=timezone.utc)
        else:
            published_at = datetime.now(tz=timezone.utc)
        items.append({
            "title": title, "summary": summary, "url": link,
            "author": author, "published_at": published_at
        })
    return items
