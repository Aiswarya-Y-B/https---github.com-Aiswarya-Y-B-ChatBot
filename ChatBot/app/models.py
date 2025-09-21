from sqlalchemy import String, Integer, DateTime, Text, Float, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from .db import Base

class Article(Base):
    __tablename__ = "articles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    url: Mapped[str] = mapped_column(String(1024), unique=True)
    source: Mapped[str] = mapped_column(String(255))
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str] = mapped_column(String(1024))
    summary: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    category: Mapped[str] = mapped_column(String(64))
    cluster_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    embedding = relationship("Embedding", back_populates="article", uselist=False)

class Embedding(Base):
    __tablename__ = "embeddings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), unique=True)
    vector: Mapped[bytes] = mapped_column()
    article = relationship("Article", back_populates="embedding")

class Highlight(Base):
    __tablename__ = "highlights"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    day_key: Mapped[str] = mapped_column(String(16))  # YYYY-MM-DD
    category: Mapped[str] = mapped_column(String(64))
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"))
    rank: Mapped[int] = mapped_column(Integer)
    score: Mapped[float] = mapped_column(Float)

    article = relationship("Article")
    __table_args__ = (UniqueConstraint("day_key","category","article_id", name="uq_highlight"),)
