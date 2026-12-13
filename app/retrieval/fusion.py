"""Reciprocal Rank Fusion: merge ranked lists using only the positions, not the scores."""
from app.core.config import settings


def rrf(rankings: list[list[str]], k: int = settings.rrf_k) -> list[str]:
    """score(id) = sum of 1 / (k + rank) over every list that contains the id. Ties go by id."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (k + rank)
    return sorted(scores, key=lambda item: (-scores[item], item))
