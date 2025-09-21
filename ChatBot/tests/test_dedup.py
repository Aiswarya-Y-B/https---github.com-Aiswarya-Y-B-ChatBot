import numpy as np
from app.dedup import cluster_by_similarity


def test_cluster_by_similarity():
    # two identical vectors should be same cluster
    X = np.array([[1, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=float)
    labels = cluster_by_similarity(X, 0.8)
    assert labels[0] == labels[1]
