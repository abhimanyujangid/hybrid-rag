"""Cross-encoder reranker: reads question and chunk together and reorders candidates."""
from typing import Callable

from app.core.config import settings


class Reranker:
    """`scorer(query, texts)` returns one score per text. The default is a local model."""

    def __init__(self, scorer: Callable[[str, list[str]], list[float]] | None = None):
        if scorer is None:
            from fastembed.rerank.cross_encoder import TextCrossEncoder  # slow to load

            model = TextCrossEncoder(settings.reranker_model)
            scorer = lambda query, texts: list(model.rerank(query, texts))
        self.scorer = scorer

    def rerank(self, query: str, chunk_ids: list[str], texts: list[str]) -> list[str]:
        """Reorder the ids, best first. It can never add a chunk that was not a candidate."""
        if not chunk_ids:
            return []
        scores = self.scorer(query, texts)
        order = sorted(range(len(chunk_ids)), key=lambda i: -scores[i])  # stable on ties
        return [chunk_ids[i] for i in order]
