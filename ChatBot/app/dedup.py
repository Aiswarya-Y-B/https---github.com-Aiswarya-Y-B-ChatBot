import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.cluster import AgglomerativeClustering
from .config import settings

_model = None

def embed_texts(texts: list[str]) -> np.ndarray:
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.embed_model)
    return _model.encode(texts, normalize_embeddings=True)

def cluster_by_similarity(vectors: np.ndarray, threshold: float) -> list[int]:
    if len(vectors) == 0:
        return []
    # Convert cosine threshold to distance for Agglomerative (1 - cosine)
    distance_threshold = 1 - threshold
    clustering = AgglomerativeClustering(
        n_clusters=None, metric="cosine", linkage="average",
        distance_threshold=distance_threshold
    ).fit(vectors)
    return clustering.labels_.tolist()
