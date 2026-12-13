"""Compare BM25, dense and hybrid retrieval on the golden set.

Usage: python -m app.evaluation.runner [--save-baseline | --heldout]

--heldout is the final check on questions that were never used for tuning. It
only reports totals, and leaves the baseline alone.

A question is a "quote" hit when a top-5 chunk of the expected document holds the
expected quote, and a "doc" hit when any top-5 chunk is from that document.
The run fails if hybrid loses a question that the saved baseline answered.
"""
import argparse
import json
import sys
from pathlib import Path

from app.core.config import settings
from app.evaluation.metrics import recall_at_k, reciprocal_rank
from app.retrieval.bm25 import BM25Index, read_chunks
from app.retrieval.dense import open_index
from app.retrieval.fusion import rrf

EVALS = Path(__file__).resolve().parents[2] / "evals"
GOLDEN_PATH = EVALS / "golden_set.json"
HELDOUT_PATH = EVALS / "heldout.json"
RESULTS = EVALS / "results"
BASELINE_PATH = RESULTS / "baseline.json"
MODES = ["bm25", "dense", "hybrid"]
TYPES = ["exact_id", "paraphrase", "mixed", "all"]
RRF_KS = [10, 60, 100]


def load_questions(path: Path = GOLDEN_PATH) -> list[dict]:
    """Answerable questions only: unanswerable ones have no chunk to retrieve."""
    return [q for q in json.loads(path.read_text(encoding="utf-8")) if q["expected_doc"]]


def score(ranked: list[str], question: dict, chunks_by_id: dict) -> dict:
    top = [chunks_by_id[i] for i in ranked[: settings.final_top_k]]
    in_doc = [c["document"] == question["expected_doc"] for c in top]
    has_quote = [d and question["expected_section_or_quote"] in c["text"] for d, c in zip(in_doc, top)]
    return {
        "doc": recall_at_k(in_doc, settings.final_top_k),
        "quote": recall_at_k(has_quote, settings.final_top_k),
        "rr": reciprocal_rank(has_quote, settings.final_top_k),
        "top": [c["chunk_id"] for c in top],
    }


def summarize(rows: list[dict], mode: str) -> dict:
    summary = {}
    for kind in TYPES:
        picked = [r["modes"][mode] for r in rows if kind in ("all", r["type"])]
        if picked:
            summary[kind] = {m: sum(p[m] for p in picked) / len(picked) for m in ("doc", "quote", "rr")}
            summary[kind]["n"] = len(picked)
    return summary


def lost_questions(old: list[dict], new: list[dict], mode: str = "hybrid") -> list[str]:
    """Ids that were a quote hit before and are not now."""
    now = {r["id"]: r["modes"][mode]["quote"] for r in new}
    return [r["id"] for r in old if r["modes"][mode]["quote"] and r["id"] in now and not now[r["id"]]]


def print_table(summaries: dict) -> None:
    print(f"\nrecall@{settings.final_top_k} (quote) | doc in brackets | MRR")
    print(f"{'type':12}" + "".join(f"{mode:>22}" for mode in MODES))
    for kind in TYPES:
        if kind not in summaries[MODES[0]]:
            continue
        cells = [summaries[mode][kind] for mode in MODES]
        print(f"{kind:12}" + "".join(f"{c['quote']:>8.2f} ({c['doc']:.2f}) {c['rr']:.2f}" for c in cells))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--save-baseline", action="store_true", help="accept this run as the new baseline")
    parser.add_argument("--heldout", action="store_true", help="final check on the held-out set")
    args = parser.parse_args()
    if args.heldout and args.save_baseline:
        parser.error("the baseline is always built from the golden set")

    chunks = read_chunks()
    chunks_by_id = {c["chunk_id"]: c for c in chunks}
    bm25 = BM25Index.from_chunks(chunks)
    dense = open_index(chunks)
    rows, candidates = [], []
    for question in load_questions(HELDOUT_PATH if args.heldout else GOLDEN_PATH):
        lists = [
            bm25.search(question["question"], settings.bm25_top_k),
            dense.search(question["question"], settings.dense_top_k),
        ]
        ranked = {"bm25": lists[0], "dense": lists[1], "hybrid": rrf(lists)}
        candidates.append((question, lists))
        rows.append({
            "id": question["id"],
            "type": question["type"],
            "modes": {mode: score(ranked[mode], question, chunks_by_id) for mode in MODES},
        })
    dense.client.close()

    summaries = {mode: summarize(rows, mode) for mode in MODES}
    print_table(summaries)

    if args.heldout:
        RESULTS.mkdir(exist_ok=True)
        report = {"questions_scored": len(rows), "summary": summaries}
        (RESULTS / "heldout.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        return

    wins = [r["id"] for r in rows
            if r["modes"]["hybrid"]["quote"] and not r["modes"]["bm25"]["quote"] and not r["modes"]["dense"]["quote"]]
    print(f"\nhybrid wins (both alone fail): {wins or 'none'}")

    print("\nhybrid with other RRF k values (quote recall / MRR):")
    for k in RRF_KS:
        scores = [score(rrf(lists, k), question, chunks_by_id) for question, lists in candidates]
        print(f"  k={k:<4} {sum(s['quote'] for s in scores) / len(scores):.2f} / {sum(s['rr'] for s in scores) / len(scores):.2f}")

    report = {
        "config": {
            "chunk_size": settings.chunk_size, "chunk_overlap": settings.chunk_overlap,
            "chunks": len(chunks), "embedding_model": settings.embedding_model,
            "rrf_k": settings.rrf_k, "final_top_k": settings.final_top_k,
        },
        "summary": summaries,
        "questions": rows,
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "latest.json").write_text(json.dumps(report, indent=1), encoding="utf-8")

    if args.save_baseline or not BASELINE_PATH.exists():
        BASELINE_PATH.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(f"\nsaved baseline: {BASELINE_PATH.relative_to(EVALS.parent)}")
        return
    lost = lost_questions(json.loads(BASELINE_PATH.read_text(encoding="utf-8"))["questions"], rows)
    if lost:
        print(f"\nREGRESSION GATE FAILED, hybrid lost: {lost}")
        sys.exit(1)
    print("\nregression gate passed")


if __name__ == "__main__":
    main()
