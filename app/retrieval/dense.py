"""Dense (meaning-based) search: embeddings stored in a local Qdrant collection.

Usage: python -m app.retrieval.dense "your question" [-k 5]
"""
import argparse
import hashlib
import json
import uuid
from pathlib import Path
from typing import Protocol

from qdrant_client import QdrantClient, models

from app.core.config import settings
from app.ingestion.contextualizer import search_text
from app.retrieval.bm25 import DATA, read_chunks

STORE_PATH = DATA / "vector_store"
COLLECTION = "chunks"
BATCH_SIZE = 64


class Embedder(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedder:
    """Local embedding model. It is downloaded once, on first use."""

    def __init__(self, model_name: str = settings.embedding_model):
        from fastembed import TextEmbedding  # imported here because it is slow to load

        self.model = TextEmbedding(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self.model.passage_embed(texts, batch_size=BATCH_SIZE)]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self.model.query_embed(text))).tolist()


def fingerprint(chunks: list[dict], model_name: str) -> str:
    """Changes when the model or any chunk changes, so we know when to rebuild."""
    content = [model_name] + [[c["chunk_id"], search_text(c)] for c in chunks]
    return hashlib.sha256(json.dumps(content).encode("utf-8")).hexdigest()


class DenseIndex:
    """Vector search over chunks. Query and chunks must use the same embedder."""

    def __init__(self, client: QdrantClient, embedder: Embedder):
        self.client = client
        self.embedder = embedder

    def build(self, chunks: list[dict]) -> None:
        """Replace the collection with these chunks. Running it again adds no duplicates."""
        if not chunks:
            raise ValueError("cannot build an index without chunks")
        vectors = self.embedder.embed_documents([search_text(c) for c in chunks])
        if self.client.collection_exists(COLLECTION):
            self.client.delete_collection(COLLECTION)
        self.client.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(size=len(vectors[0]), distance=models.Distance.COSINE),
        )
        points = [
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, chunk["chunk_id"])),
                vector=vector,
                payload={"chunk_id": chunk["chunk_id"]},
            )
            for chunk, vector in zip(chunks, vectors)
        ]
        for start in range(0, len(points), BATCH_SIZE):
            self.client.upsert(COLLECTION, points[start:start + BATCH_SIZE])

    def count(self) -> int:
        return self.client.count(COLLECTION).count

    def search(self, query: str, k: int = settings.dense_top_k) -> list[str]:
        """Return up to k chunk ids, most similar first."""
        result = self.client.query_points(COLLECTION, query=self.embedder.embed_query(query), limit=k)
        return [point.payload["chunk_id"] for point in result.points]


def open_index(chunks: list[dict], store: Path = STORE_PATH) -> DenseIndex:
    """Open the saved index, rebuilding it if the chunks or the model changed.

    Qdrant's local mode allows one process at a time to open the store.
    """
    store.mkdir(parents=True, exist_ok=True)
    try:
        if settings.qdrant_url:
            client = QdrantClient(url=settings.qdrant_url)
        else:
            client = QdrantClient(path=str(store))
    except RuntimeError as error:
        if "already accessed" not in str(error):
            raise
        raise SystemExit(
            "The vector store is open in another run (an answer, search or evaluation command). "
            "Wait for it to finish, then try again."
        ) from None
    index = DenseIndex(client, FastEmbedder())
    saved = store / "fingerprint.txt"
    current = fingerprint(chunks, settings.embedding_model)
    stale = not saved.exists() or saved.read_text() != current
    if stale or not index.client.collection_exists(COLLECTION):
        print(f"embedding {len(chunks)} chunks...")
        saved.unlink(missing_ok=True)  # so an interrupted build is not trusted next time
        index.build(chunks)
        saved.write_text(current)
    return index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("query")
    parser.add_argument("-k", type=int, default=5, help="number of results")
    args = parser.parse_args()

    chunks = read_chunks()
    index = open_index(chunks)
    by_id = {c["chunk_id"]: c for c in chunks}
    for rank, chunk_id in enumerate(index.search(args.query, args.k), start=1):
        print(f"{rank}. {chunk_id}  [{by_id[chunk_id]['section']}]")
    index.client.close()


if __name__ == "__main__":
    main()
