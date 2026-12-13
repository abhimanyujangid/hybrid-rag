"""Tests for BM25 retrieval."""
from app.ingestion.pipeline import build_chunks
from app.retrieval.bm25 import BM25Index, tokenize_identifiers, tokenize_simple


def make_chunks(*texts: str) -> list[dict]:
    return [{"chunk_id": f"c{i}", "text": text} for i, text in enumerate(texts)]


CHUNKS = make_chunks(
    "Error TS-999 means the upload failed.",
    "Error TS-100 means the login failed. There are 999 users.",
    "Use response_model to filter the output.",
    "The weather is nice today.",
)


def test_simple_tokenizer_breaks_identifiers():
    assert tokenize_simple("TS-999 response_model") == ["ts", "999", "response", "model"]


def test_identifier_tokenizer_keeps_the_whole_and_the_parts():
    assert tokenize_identifiers("TS-999.") == ["ts-999", "ts", "999"]
    assert tokenize_identifiers("response_model") == ["response_model", "response", "model"]
    assert tokenize_identifiers("__init__") == ["__init__", "init"]


def test_exact_identifier_ranks_first():
    index = BM25Index.from_chunks(CHUNKS)
    # Only the identifier: in a corpus this tiny, a filler word like "is" counts as rare.
    assert index.search("TS-999?", k=3)[0] == "c0"


def test_plain_words_still_match_an_identifier():
    assert BM25Index.from_chunks(CHUNKS).search("response model", k=1) == ["c2"]


def test_no_shared_word_returns_nothing():
    assert BM25Index.from_chunks(CHUNKS).search("zebra", k=3) == []


def test_saved_index_gives_the_same_results(tmp_path):
    index = BM25Index.from_chunks(CHUNKS, tokenizer="simple")
    index.save(tmp_path / "index.json")
    loaded = BM25Index.load(tmp_path / "index.json")
    assert loaded.tokenizer == "simple"
    assert loaded.search("error TS-999") == index.search("error TS-999")


def test_real_identifier_is_found_in_the_docs():
    chunks = build_chunks(300, 50)
    text = {c["chunk_id"]: c["text"] for c in chunks}
    top = BM25Index.from_chunks(chunks).search("HTTPException", k=3)
    assert top and all("HTTPException" in text[chunk_id] for chunk_id in top)
