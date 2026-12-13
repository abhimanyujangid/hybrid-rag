"""BM25 keyword search over the chunks.

Usage: python -m app.retrieval.bm25 "your question" [-k 5]
"""
import argparse
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

from app.core.config import settings
from app.ingestion.contextualizer import search_text

DATA = Path(__file__).resolve().parents[2] / "data"
CHUNKS_PATH = DATA / "chunks.jsonl"
INDEX_PATH = DATA / "bm25_index.json"

WORD = re.compile(r"[a-z0-9]+")
# Keeps compounds such as ts-999, response_model and app.get in one piece.
IDENTIFIER = re.compile(r"[a-z0-9_]+(?:[-.][a-z0-9_]+)*")
SEPARATORS = re.compile(r"[-._]+")


def tokenize_simple(text: str) -> list[str]:
    """Lowercase and split on everything that is not a letter or digit."""
    return WORD.findall(text.lower())


def tokenize_identifiers(text: str) -> list[str]:
    """Keep identifiers whole, and also add their parts so plain words still match."""
    tokens = []
    for token in IDENTIFIER.findall(text.lower()):
        parts = [part for part in SEPARATORS.split(token) if part]
        tokens.append(token)
        if parts != [token]:
            tokens.extend(parts)
    return tokens


TOKENIZERS = {"simple": tokenize_simple, "identifiers": tokenize_identifiers}


class BM25Index:
    """BM25 index over chunk texts. The same tokenizer is used for chunks and queries."""

    def __init__(self, chunk_ids: list[str], tokens: list[list[str]], tokenizer: str):
        if not chunk_ids:
            raise ValueError("cannot build an index without chunks")
        self.chunk_ids = chunk_ids
        self.tokens = tokens
        self.tokenizer = tokenizer
        self.bm25 = BM25Okapi(tokens)

    @classmethod
    def from_chunks(cls, chunks: list[dict], tokenizer: str = "identifiers") -> "BM25Index":
        tokenize = TOKENIZERS[tokenizer]
        return cls([c["chunk_id"] for c in chunks], [tokenize(search_text(c)) for c in chunks], tokenizer)

    def search(self, query: str, k: int = settings.bm25_top_k) -> list[str]:
        """Return up to k chunk ids, best first. Chunks sharing no word with the query are left out."""
        query_tokens = TOKENIZERS[self.tokenizer](query)
        scores = self.bm25.get_scores(query_tokens)
        ranked = sorted(range(len(scores)), key=lambda i: (-scores[i], self.chunk_ids[i]))
        return [self.chunk_ids[i] for i in ranked[:k] if scores[i] > 0]

    def save(self, path: Path) -> None:
        data = {"tokenizer": self.tokenizer, "chunk_ids": self.chunk_ids, "tokens": self.tokens}
        path.write_text(json.dumps(data), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "BM25Index":
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(data["chunk_ids"], data["tokens"], data["tokenizer"])


def read_chunks(path: Path = CHUNKS_PATH) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"{path} not found. Run: python -m app.ingestion.pipeline")
    with path.open(encoding="utf-8") as lines:
        return [json.loads(line) for line in lines]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("query")
    parser.add_argument("-k", type=int, default=5, help="number of results")
    args = parser.parse_args()

    chunks = read_chunks()
    # Rebuild when the chunks are newer than the saved index.
    if INDEX_PATH.exists() and INDEX_PATH.stat().st_mtime >= CHUNKS_PATH.stat().st_mtime:
        index = BM25Index.load(INDEX_PATH)
    else:
        index = BM25Index.from_chunks(chunks)
        index.save(INDEX_PATH)

    by_id = {c["chunk_id"]: c for c in chunks}
    for rank, chunk_id in enumerate(index.search(args.query, args.k), start=1):
        print(f"{rank}. {chunk_id}  [{by_id[chunk_id]['section']}]")


if __name__ == "__main__":
    main()
