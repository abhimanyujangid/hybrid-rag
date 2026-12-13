"""Tests for dense retrieval. A fake embedder keeps them fast and offline."""
from qdrant_client import QdrantClient

from app.retrieval.dense import DenseIndex, fingerprint

TOPICS = ["upload", "login", "weather"]


class FakeEmbedder:
    """One dimension per topic word."""

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text):
        return [float(text.lower().count(topic)) + 0.01 for topic in TOPICS]


CHUNKS = [
    {"chunk_id": "c0", "text": "The upload failed."},
    {"chunk_id": "c1", "text": "The login failed."},
    {"chunk_id": "c2", "text": "Nice weather today."},
]


def make_index() -> DenseIndex:
    index = DenseIndex(QdrantClient(":memory:"), FakeEmbedder())
    index.build(CHUNKS)
    return index


def test_closest_chunk_comes_first():
    assert make_index().search("login problem", k=3)[0] == "c1"


def test_building_twice_does_not_duplicate():
    index = make_index()
    index.build(CHUNKS)
    assert index.count() == len(CHUNKS)


def test_rebuild_drops_old_chunks():
    index = make_index()
    index.build(CHUNKS[:1])
    assert index.search("login", k=3) == ["c0"]


def test_fingerprint_changes_with_model_or_text():
    base = fingerprint(CHUNKS, "model-a")
    assert base == fingerprint(CHUNKS, "model-a")
    assert base != fingerprint(CHUNKS, "model-b")
    assert base != fingerprint([{**CHUNKS[0], "text": "changed"}, *CHUNKS[1:]], "model-a")
