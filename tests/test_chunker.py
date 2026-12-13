"""Tests for the loader and chunker."""
import json
from pathlib import Path

import pytest

from app.ingestion.chunker import chunk_document
from app.ingestion.loader import load_documents

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = ROOT / "data" / "documents"
SIZES = [(200, 40), (300, 50), (500, 75)]


def make_document(text: str) -> dict:
    return {"document": "sample.md", "title": "Sample", "text": text}


def words(count: int, prefix: str = "w") -> str:
    return " ".join(f"{prefix}{i}" for i in range(count))


def test_long_section_is_windowed_with_exact_overlap():
    chunks = chunk_document(make_document("# Title\n\n" + words(250)), size=100, overlap=20)
    assert len(chunks) > 1
    assert all(len(c["text"].split()) <= 100 for c in chunks)
    for previous, current in zip(chunks, chunks[1:]):
        assert previous["text"].split()[-20:] == current["text"].split()[:20]


def test_hash_inside_code_fence_is_not_a_heading():
    text = f"# Title\n\n{words(50)}\n\n```Python\n# just a comment\nx = 1\n```\n"
    chunks = chunk_document(make_document(text), size=100, overlap=10)
    assert [c["section"] for c in chunks] == ["Title"]


def test_small_sections_are_merged():
    text = f"# Title\n\n## Empty\n\n## Real {{ #real }}\n\n{words(60)}\n\n## Tail\n\nshort end\n"
    chunks = chunk_document(make_document(text), size=100, overlap=10)
    assert len(chunks) == 1
    assert chunks[0]["section"] == "Title > Real"
    assert "short end" in chunks[0]["text"]


def test_metadata_and_stable_ids():
    text = f"# Title\n\n## One\n\n{words(60, 'a')}\n\n## Two\n\n{words(60, 'b')}\n"
    chunks = chunk_document(make_document(text), size=100, overlap=10)
    assert [c["chunk_id"] for c in chunks] == ["sample-001", "sample-002"]
    assert [c["section"] for c in chunks] == ["Title > One", "Title > Two"]
    assert all(c["page"] is None and c["title"] == "Sample" for c in chunks)


@pytest.mark.parametrize("size,overlap", [(0, 0), (100, 100), (100, -1)])
def test_bad_settings_are_rejected(size, overlap):
    with pytest.raises(ValueError):
        chunk_document(make_document("# Title\n"), size=size, overlap=overlap)


def test_titles_have_no_anchor_or_front_matter():
    documents = load_documents(DOCUMENTS)
    assert documents
    assert not [d["document"] for d in documents if "{" in d["title"] or d["text"].startswith("---")]


@pytest.mark.parametrize("size,overlap", SIZES)
def test_real_chunks_respect_size_and_are_verbatim(size, overlap):
    for document in load_documents(DOCUMENTS):
        for chunk in chunk_document(document, size, overlap):
            assert len(chunk["text"].split()) <= size
            assert chunk["text"] in document["text"]


@pytest.mark.parametrize("size,overlap", SIZES)
def test_every_golden_quote_fits_inside_one_chunk(size, overlap):
    # Only the tuning set: the held-out set stays unused until task 07.
    golden = json.loads((ROOT / "evals" / "golden_set.json").read_text())
    chunks = [c for d in load_documents(DOCUMENTS) for c in chunk_document(d, size, overlap)]
    missing = [
        row["id"]
        for row in golden
        if row["expected_doc"]
        and not any(
            c["document"] == row["expected_doc"] and row["expected_section_or_quote"] in c["text"]
            for c in chunks
        )
    ]
    assert missing == []
