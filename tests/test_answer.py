"""Tests for citation checking and the answer flow. A fake model, no Ollama."""
from app.generation.answer import NO_ANSWER, answer_question
from app.verification.citations import verify

CHUNKS = [{"document": "refunds.md", "text": "Refunds are processed within\n30 days of the “request”."}]
GOOD = {"doc": "refunds.md", "quote": "Refunds are processed within 30 days"}
FAKE = {"doc": "refunds.md", "quote": "Refunds take 90 days."}


class FakeLLM:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.prompts = []

    def generate(self, system, prompt, schema):
        self.prompts.append(prompt)
        reply = self.replies.pop(0)
        if reply is None:
            raise ValueError("not JSON")
        return reply, 10, 5


def reply(*citations, answerable=True):
    return {"answerable": answerable, "answer": "30 days.", "citations": list(citations)}


def test_verify_ignores_only_whitespace_and_quote_style():
    assert verify(GOOD["quote"], "refunds.md", CHUNKS)
    assert verify('of the "request".', "refunds.md", CHUNKS)
    assert not verify(FAKE["quote"], "refunds.md", CHUNKS)
    assert not verify("refunds are processed within", "refunds.md", CHUNKS)


def test_verify_rejects_wrong_document_and_tiny_quotes():
    assert not verify(GOOD["quote"], "other.md", CHUNKS)
    assert not verify("30 days", "refunds.md", CHUNKS)


def test_short_code_quotes_count_but_short_plain_words_do_not():
    chunks = [{"document": "d.md", "text": "Use `.add_task()` or HTTPException in your application."}]
    assert verify(".add_task()", "d.md", chunks)
    assert verify("HTTPException", "d.md", chunks)
    assert not verify("application.", "d.md", chunks)
    assert not verify(".get_task()", "d.md", chunks)


def test_real_citation_is_grounded():
    result = answer_question("how long?", CHUNKS, FakeLLM(reply(GOOD)))
    assert result["grounded"] and result["citations"] == [GOOD]


def test_bad_quote_triggers_one_retry():
    llm = FakeLLM(reply(FAKE), reply(GOOD))
    result = answer_question("how long?", CHUNKS, llm)
    assert result["grounded"] and len(llm.prompts) == 2
    assert FAKE["quote"] in llm.prompts[1]


def test_unverified_citation_is_never_returned():
    llm = FakeLLM(reply(GOOD, FAKE), reply(GOOD, FAKE))
    result = answer_question("how long?", CHUNKS, llm)
    assert result["citations"] == [GOOD]
    assert not result["grounded"] and len(llm.prompts) == 2


def test_answer_without_citations_is_not_grounded():
    assert not answer_question("how long?", CHUNKS, FakeLLM(reply(), reply()))["grounded"]


def test_refusal_has_no_citations_and_no_retry():
    llm = FakeLLM(reply(GOOD, answerable=False))
    result = answer_question("price?", CHUNKS, llm)
    assert result["answer"] == NO_ANSWER and result["citations"] == [] and not result["grounded"]
    assert len(llm.prompts) == 1


def test_broken_json_twice_gives_no_answer():
    result = answer_question("how long?", CHUNKS, FakeLLM(None, None))
    assert result["answer"] == NO_ANSWER and not result["grounded"]


def test_no_chunks_means_no_model_call():
    assert answer_question("how long?", [], FakeLLM())["answer"] == NO_ANSWER
