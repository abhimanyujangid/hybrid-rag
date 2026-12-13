"""Build data/chunks.jsonl from data/documents.

Usage: python -m app.ingestion.pipeline [--size N] [--overlap N]
"""
import argparse
import json
from pathlib import Path

from app.core.config import settings
from app.ingestion.chunker import chunk_document
from app.ingestion.contextualizer import add_context
from app.ingestion.loader import load_documents
from app.ingestion.tokens import token_counter

DATA = Path(__file__).resolve().parents[2] / "data"


def build_chunks(size: int, overlap: int) -> list[dict]:
    documents = load_documents(DATA / "documents")
    count_tokens = token_counter()
    chunks = [
        chunk
        for document in documents
        for chunk in chunk_document(document, size, overlap, count_tokens, settings.chunk_max_tokens)
    ]
    return add_context(chunks) if settings.contextual_prefix_enabled else chunks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--size", type=int, default=settings.chunk_size, help="words per chunk")
    parser.add_argument("--overlap", type=int, default=settings.chunk_overlap, help="words shared")
    args = parser.parse_args()

    chunks = build_chunks(args.size, args.overlap)
    if not chunks:
        raise SystemExit(f"no documents found in {DATA / 'documents'}")

    # Non-default sizes go to their own file so they can be compared later.
    is_default = (args.size, args.overlap) == (settings.chunk_size, settings.chunk_overlap)
    out = DATA / ("chunks.jsonl" if is_default else f"chunks_{args.size}.jsonl")
    out.write_text("".join(json.dumps(chunk) + "\n" for chunk in chunks), encoding="utf-8")

    lengths = [len(chunk["text"].split()) for chunk in chunks]
    print(f"size={args.size} overlap={args.overlap} -> {out.name}")
    print(f"documents={len({c['document'] for c in chunks})} chunks={len(chunks)}")
    print(f"words per chunk: avg={sum(lengths) / len(lengths):.0f} min={min(lengths)} max={max(lengths)}")
    count_tokens = token_counter()
    print(f"longest chunk in tokens: {max(count_tokens(c['text']) for c in chunks)}")


if __name__ == "__main__":
    main()
