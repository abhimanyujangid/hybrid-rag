"""Check that a cited quote really is in the text of the cited document.

This proves the words exist, not that the answer reads them correctly.
"""
import unicodedata

MIN_QUOTE_WORDS = 3  # one or two words would match almost anywhere
CURLY_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def normalize(text: str) -> str:
    """Ignore differences in Unicode form, curly quotes and whitespace. Nothing else."""
    return " ".join(unicodedata.normalize("NFKC", text).translate(CURLY_QUOTES).split())


def verify(quote: str, doc: str, chunks: list[dict]) -> bool:
    """True if `quote` is verbatim in the original text of a retrieved chunk of `doc`."""
    wanted = normalize(quote)
    if len(wanted.split()) < MIN_QUOTE_WORDS:
        return False
    return any(c["document"] == doc and wanted in normalize(c["text"]) for c in chunks)
