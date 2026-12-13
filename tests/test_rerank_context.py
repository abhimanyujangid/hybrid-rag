"""Tests for the contextual prefix and the reranker (no model needed)."""
from app.ingestion.contextualizer import add_context, search_text
from app.retrieval.reranker import Reranker


def chunk(title, section, text="The upload failed."):
    return {"chunk_id": "c0", "title": title, "section": section, "text": text}


def test_context_is_added_without_touching_the_text():
    original = chunk("CORS", "CORS > Wildcards")
    result = add_context([original])[0]
    assert result["context"] == "[CORS > Wildcards]"
    assert result["text"] == original["text"]
    assert "context" not in original
    assert search_text(result) == "[CORS > Wildcards]\nThe upload failed."
    assert search_text(original) == original["text"]


def test_title_is_added_when_the_section_path_lacks_it():
    assert add_context([chunk("Guide", "Setup")])[0]["context"] == "[Guide / Setup]"
    assert add_context([chunk("Guide", "")])[0]["context"] == "[Guide]"


def test_reranker_only_reorders_the_candidates():
    reranker = Reranker(scorer=lambda query, texts: [len(t) for t in texts])
    assert reranker.rerank("q", ["a", "b", "c"], ["x", "xxx", "xx"]) == ["b", "c", "a"]
    assert reranker.rerank("q", [], []) == []
