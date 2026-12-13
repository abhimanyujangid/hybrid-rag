"""Ablation on the golden set: hybrid with and without contextual prefix and reranker.

Usage: python -m app.evaluation.ablation

Indexes are built in memory, so the saved ones are left alone.
"""
import json
import time

from qdrant_client import QdrantClient

from app.evaluation.runner import RESULTS, load_questions, score, summarize
from app.ingestion.contextualizer import add_context, search_text
from app.ingestion.tokens import token_counter
from app.retrieval.bm25 import BM25Index, read_chunks
from app.retrieval.dense import DenseIndex, FastEmbedder
from app.retrieval.hybrid import retrieve
from app.retrieval.reranker import Reranker

VARIANTS = [  # name, contextual prefix, reranker
    ("hybrid", False, False),
    ("+prefix", True, False),
    ("+reranker", False, True),
    ("+both", True, True),
]


def main() -> None:
    plain = [{k: v for k, v in c.items() if k != "context"} for c in read_chunks()]
    embedder, reranker, count_tokens = FastEmbedder(), Reranker(), token_counter()
    indexes = {}
    for prefix in (False, True):
        chunks = add_context(plain) if prefix else plain
        over = sum(count_tokens(search_text(c)) > 512 for c in chunks)
        print(f"indexing {len(chunks)} chunks, prefix={prefix} ({over} over 512 tokens)...")
        dense = DenseIndex(QdrantClient(":memory:"), embedder)
        dense.build(chunks)
        indexes[prefix] = (BM25Index.from_chunks(chunks), dense, {c["chunk_id"]: c for c in chunks})

    questions = load_questions()
    report = {}
    for name, prefix, rerank in VARIANTS:
        bm25, dense, chunks_by_id = indexes[prefix]
        rows, seconds = [], 0.0
        for question in questions:
            start = time.perf_counter()
            ranked = retrieve(question["question"], bm25, dense, chunks_by_id, reranker if rerank else None)
            seconds += time.perf_counter() - start
            rows.append({
                "id": question["id"],
                "type": question["type"],
                "modes": {name: score(ranked, question, chunks_by_id)},
            })
        report[name] = {
            "summary": summarize(rows, name),
            "ms_per_question": 1000 * seconds / len(questions),
            "questions": rows,
        }

    print(f"\n{'variant':12}{'recall@5':>9}{'MRR':>6}{'exact':>7}{'para':>6}{'mixed':>7}{'ms':>7}")
    for name, result in report.items():
        s = result["summary"]
        print(f"{name:12}{s['all']['quote']:>9.2f}{s['all']['rr']:>6.2f}{s['exact_id']['quote']:>7.2f}"
              f"{s['paraphrase']['quote']:>6.2f}{s['mixed']['quote']:>7.2f}{result['ms_per_question']:>7.0f}")

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "ablation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
