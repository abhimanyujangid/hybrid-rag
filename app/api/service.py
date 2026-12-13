"""Holds the loaded indexes and model, and answers one question at a time."""
import threading

from app.core.config import settings
from app.generation.answer import answer_question
from app.generation.llm import OllamaLLM
from app.retrieval.bm25 import BM25Index, read_chunks
from app.retrieval.dense import open_index
from app.retrieval.hybrid import retrieve
from app.retrieval.reranker import Reranker


class RagService:
    def __init__(self):
        chunks = read_chunks()
        self.chunks_by_id = {c["chunk_id"]: c for c in chunks}
        self.bm25 = BM25Index.from_chunks(chunks)
        self.dense = open_index(chunks)
        self.reranker = Reranker() if settings.reranker_enabled else None
        self.llm = OllamaLLM()
        self.lock = threading.Lock()  # the local vector store is not safe to share between threads

    def ask(self, question: str) -> dict:
        with self.lock:
            ids = retrieve(question, self.bm25, self.dense, self.chunks_by_id, self.reranker)
        chunks = [self.chunks_by_id[i] for i in ids[: settings.final_top_k]]
        return answer_question(question, chunks, self.llm)

    def close(self) -> None:
        self.dense.client.close()
