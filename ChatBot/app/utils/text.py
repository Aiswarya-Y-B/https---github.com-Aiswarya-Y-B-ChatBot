import re
from bs4 import BeautifulSoup

def clean_html(text: str) -> str:
    if not text: return ""
    if "<" in text and ">" in text:
        return BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    return text

def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()
