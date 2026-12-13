"""Tests for fusion, metrics and the regression gate."""
from app.evaluation.metrics import recall_at_k, reciprocal_rank
from app.evaluation.runner import lost_questions
from app.retrieval.fusion import rrf


def test_rrf_tie_is_broken_by_id():
    assert rrf([["a", "b"], ["b", "a"]]) == ["a", "b"]


def test_rrf_favours_items_found_by_both_lists():
    assert rrf([["a", "b"], ["c", "b"]])[0] == "b"


def test_rrf_keeps_items_found_by_only_one_list():
    assert sorted(rrf([["a"], ["b"], []])) == ["a", "b"]


def test_metrics():
    assert recall_at_k([False, True], k=5) == 1.0
    assert recall_at_k([False, True], k=1) == 0.0
    assert reciprocal_rank([False, True]) == 0.5
    assert reciprocal_rank([False, False]) == 0.0


def test_gate_reports_only_questions_that_stopped_working():
    def rows(**hits):
        return [{"id": i, "modes": {"hybrid": {"quote": hit}}} for i, hit in hits.items()]

    assert lost_questions(rows(q1=1, q2=0, q3=1), rows(q1=0, q2=1, q3=1)) == ["q1"]
