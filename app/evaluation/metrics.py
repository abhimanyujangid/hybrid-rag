"""Retrieval metrics. `hits` marks, best first, whether each result is relevant."""


def recall_at_k(hits: list[bool], k: int = 5) -> float:
    """1 if a relevant result is in the top k, else 0 (each question has one right answer)."""
    return 1.0 if any(hits[:k]) else 0.0


def reciprocal_rank(hits: list[bool], k: int = 5) -> float:
    """1 / position of the first relevant result in the top k, else 0. Its average is MRR."""
    for rank, hit in enumerate(hits[:k], start=1):
        if hit:
            return 1 / rank
    return 0.0
