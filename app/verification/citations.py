"""Check that a cited quote really is in the text of the cited document.

This proves the words exist, not that the answer reads them correctly.
"""
import re
import unicodedata

MIN_QUOTE_WORDS = 3  # one or two plain words would match almost anywhere
MIN_CODE_CHARS = 8  # but a piece of code such as `.add_task()` is specific enough
CODE_LIKE = re.compile(r"\w_\w|\(\)|\w\.\w|[a-z][A-Z]|[A-Z]{2}[a-z]|__\w")
CURLY_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def normalize(text: str) -> str:
    """Ignore differences in Unicode form, curly quotes and whitespace. Nothing else."""
    return " ".join(unicodedata.normalize("NFKC", text).translate(CURLY_QUOTES).split())


def is_specific(quote: str) -> bool:
    """True if the quote is long enough, or is code, to count as evidence."""
    return len(quote.split()) >= MIN_QUOTE_WORDS or (
        len(quote) >= MIN_CODE_CHARS and bool(CODE_LIKE.search(quote))
    )


def verify(quote: str, doc: str, chunks: list[dict]) -> bool:
    """True if `quote` is verbatim in the original text of a retrieved chunk of `doc`."""
    wanted = normalize(quote)
    if not is_specific(wanted):
        return False
    return any(c["document"] == doc and wanted in normalize(c["text"]) for c in chunks)
