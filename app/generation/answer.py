"""Question -> retrieve -> generate -> verify citations -> grounded answer.

Usage: python -m app.generation.answer "your question"
"""
import argparse
import logging
import time
import uuid

from app.generation.llm import LLMError, OllamaLLM
from app.generation.prompts import ANSWER_SCHEMA, SYSTEM_PROMPT, user_prompt
from app.verification.citations import verify

NO_ANSWER = "I don't know based on the documents."
MAX_ATTEMPTS = 2  # the first try plus one regeneration

logger = logging.getLogger(__name__)


def answer_question(question: str, chunks: list[dict], llm) -> dict:
    """Answer from `chunks`. Only citations that passed verification are returned.

    `grounded` is true only if the model answered and every quote it gave is real.
    """
    trace_id = uuid.uuid4().hex[:12]
    start = time.perf_counter()
    tokens_in = tokens_out = 0
    attempts = []
    result = {"answer": NO_ANSWER, "citations": [], "grounded": False}
    rejected = None

    while chunks and len(attempts) < MAX_ATTEMPTS:
        try:
            reply, used_in, used_out = llm.generate(
                SYSTEM_PROMPT, user_prompt(question, chunks, rejected), ANSWER_SCHEMA
            )
        except ValueError:  # not valid JSON
            attempts.append({"citations": 0, "rejected": []})
            rejected = []
            continue
        tokens_in, tokens_out = tokens_in + used_in, tokens_out + used_out

        if not reply.get("answerable"):
            attempts.append({"citations": 0, "rejected": []})
            result = {"answer": NO_ANSWER, "citations": [], "grounded": False}
            break
        citations = reply.get("citations") or []
        valid = [c for c in citations if verify(c["quote"], c["doc"], chunks)]
        rejected = [c["quote"] for c in citations if c not in valid]
        attempts.append({"citations": len(citations), "rejected": rejected})
        grounded = bool(valid) and not rejected
        result = {"answer": reply.get("answer", ""), "citations": valid, "grounded": grounded}
        if grounded:
            break

    # No question or document text in the log.
    logger.info(
        "trace=%s model=%s tokens_in=%d tokens_out=%d seconds=%.1f attempts=%d grounded=%s",
        trace_id, getattr(llm, "model", "?"), tokens_in, tokens_out,
        time.perf_counter() - start, len(attempts), result["grounded"],
    )
    return {**result, "attempts": attempts, "trace_id": trace_id}


def main() -> None:
    from app.core.config import settings
    from app.retrieval.bm25 import BM25Index, read_chunks
    from app.retrieval.dense import open_index
    from app.retrieval.hybrid import retrieve
    from app.retrieval.reranker import Reranker

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question")
    args = parser.parse_args()
    logging.basicConfig(format="%(message)s")
    logger.setLevel(logging.INFO)

    chunks = read_chunks()
    by_id = {c["chunk_id"]: c for c in chunks}
    dense = open_index(chunks)
    reranker = Reranker() if settings.reranker_enabled else None
    ids = retrieve(args.question, BM25Index.from_chunks(chunks), dense, by_id, reranker)
    dense.client.close()
    try:
        result = answer_question(args.question, [by_id[i] for i in ids[: settings.final_top_k]], OllamaLLM())
    except LLMError as error:
        raise SystemExit(str(error))

    print(f"\n{result['answer']}\n\ngrounded: {result['grounded']}")
    for citation in result["citations"]:
        print(f"- {citation['doc']}: {citation['quote']}")


if __name__ == "__main__":
    main()
