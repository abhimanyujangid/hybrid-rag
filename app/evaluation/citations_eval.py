"""Answer every golden question and measure how often the citations are real.

Usage: python -m app.evaluation.citations_eval
"""
import json

from app.core.config import settings
from app.evaluation.runner import GOLDEN_PATH, RESULTS
from app.generation.answer import answer_question
from app.generation.llm import OllamaLLM
from app.retrieval.bm25 import BM25Index, read_chunks
from app.retrieval.dense import open_index
from app.retrieval.hybrid import retrieve


def summarize(rows: list[dict]) -> dict:
    answerable = [r for r in rows if r["expected_doc"]]
    unanswerable = [r for r in rows if not r["expected_doc"]]
    firsts = [r["attempts"][0] for r in rows if r["attempts"]]
    given = sum(a["citations"] for a in firsts)
    return {
        "questions": len(rows),
        "first_try_quotes": given,
        "first_try_quotes_verified": given - sum(len(a["rejected"]) for a in firsts),
        "answers_with_a_bad_quote_first_try": sum(bool(a["rejected"]) for a in firsts),
        "regenerated": sum(len(r["attempts"]) > 1 for r in rows),
        "answerable": len(answerable),
        "answerable_grounded": sum(r["grounded"] for r in answerable),
        "answerable_cited_expected_doc": sum(
            any(c["doc"] == r["expected_doc"] for c in r["citations"]) for r in answerable
        ),
        "answerable_refused": sum(r["answer_is_refusal"] for r in answerable),
        "unanswerable": len(unanswerable),
        "unanswerable_refused": sum(r["answer_is_refusal"] for r in unanswerable),
    }


def main() -> None:
    from app.generation.answer import NO_ANSWER

    chunks = read_chunks()
    by_id = {c["chunk_id"]: c for c in chunks}
    bm25, dense, llm = BM25Index.from_chunks(chunks), open_index(chunks), OllamaLLM()
    rows = []
    for question in json.loads(GOLDEN_PATH.read_text(encoding="utf-8")):
        ids = retrieve(question["question"], bm25, dense, by_id)[: settings.final_top_k]
        result = answer_question(question["question"], [by_id[i] for i in ids], llm)
        rows.append({
            "id": question["id"],
            "type": question["type"],
            "expected_doc": question["expected_doc"],
            "answer_is_refusal": result["answer"] == NO_ANSWER,
            **{k: result[k] for k in ("answer", "citations", "grounded", "attempts")},
        })
        print(f"{question['id']} grounded={result['grounded']} attempts={len(result['attempts'])}", flush=True)
    dense.client.close()

    summary = summarize(rows)
    print()
    for key, value in summary.items():
        print(f"{key:38}{value}")
    RESULTS.mkdir(exist_ok=True)
    report = {"model": llm.model, "summary": summary, "questions": rows}
    (RESULTS / "citations.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
