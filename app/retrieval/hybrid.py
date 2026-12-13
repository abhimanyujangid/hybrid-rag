"""The full retrieval path: BM25 and dense, fused with RRF, optionally reranked."""
from app.core.config import settings
from app.ingestion.contextualizer import search_text
from app.retrieval.fusion import rrf


def retrieve(query: str, bm25, dense, chunks_by_id: dict, reranker=None) -> list[str]:
    """Return chunk ids, best first."""
    ranked = rrf([
        bm25.search(query, settings.bm25_top_k),
        dense.search(query, settings.dense_top_k),
    ])
    if reranker:
        candidates = ranked[: settings.rerank_candidates]
        ranked = reranker.rerank(query, candidates, [search_text(chunks_by_id[i]) for i in candidates])
    return ranked
