"""Split a document into chunks: first by heading, then by a sliding word window.

Chunk text is always a slice of the original document, never re-joined words,
so quotes from the docs still match character for character.
"""
import re

from app.ingestion.loader import clean_heading

HEADING = re.compile(r"^(#{1,3})\s+(.+)$") # H1-H3 headings identified by 1-3 '#' characters
FENCE = re.compile(r"^\s*(`{3,}|~{3,})") # identify code fences using '```' or '~~~'
MIN_SECTION_WORDS = 40 # minimum number of words in a section to be considered a separate section

# split the document into sections based on headings and code fences
def split_sections(text: str) -> list[dict]:
    """Split on H1-H3 headings, ignoring '#' lines inside code fences."""
    starts = []  # list to store the starting positions of each section
    path: dict[int, str] = {}
    fence = None
    offset = 0
    for line in text.splitlines(keepends=True):
        marker = FENCE.match(line)
        if marker:
            found = marker.group(1)
            if fence is None:
                fence = found
            elif found[0] == fence[0] and len(found) >= len(fence):
                fence = None
        heading = None if fence else HEADING.match(line.rstrip("\n"))
        if heading:
            level = len(heading.group(1))
            path = {k: v for k, v in path.items() if k < level}
            path[level] = clean_heading(heading.group(2))
            starts.append((offset, " > ".join(path[k] for k in sorted(path))))
        offset += len(line)

    if not starts or starts[0][0] > 0:
        starts.insert(0, (0, ""))
    ends = [start for start, _ in starts[1:]] + [len(text)]
    return [
        {"start": start, "end": end, "section": section}
        for (start, section), end in zip(starts, ends)
        if text[start:end].strip()
    ]


def merge_small_sections(text: str, sections: list[dict]) -> list[dict]:
    """Join sections under MIN_SECTION_WORDS with the next one (the last one with the previous)."""
    def words(block: dict) -> int:
        return len(text[block["start"]:block["end"]].split())

    def join(first: dict, second: dict) -> dict:
        # Name the block after whichever part holds most of the content.
        larger = first if words(first) >= words(second) else second
        return {"start": first["start"], "end": second["end"], "section": larger["section"]}

    blocks = []
    pending = None
    for section in sections:
        block = join(pending, section) if pending else section
        if words(block) < MIN_SECTION_WORDS:
            pending = block
        else:
            blocks.append(block)
            pending = None
    if pending:
        blocks.append(join(blocks.pop(), pending) if blocks else pending)
    return blocks


def window_spans(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    """Character spans of windows of `size` words, each sharing `overlap` words with the last."""
    words = [match.span() for match in re.finditer(r"\S+", text)]
    spans = []
    first = 0
    while first < len(words):
        last = min(first + size, len(words))
        spans.append((words[first][0], words[last - 1][1]))
        if last == len(words):
            break
        first = last - overlap
    return spans


def chunk_document(document: dict, size: int, overlap: int) -> list[dict]:
    """Turn one loaded document into chunks with citation metadata."""
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError(f"need size > 0 and 0 <= overlap < size, got size={size}, overlap={overlap}")

    text = document["text"]
    stem = document["document"].removesuffix(".md")
    chunks = []
    for block in merge_small_sections(text, split_sections(text)):
        body = text[block["start"]:block["end"]]
        for start, end in window_spans(body, size, overlap):
            chunks.append({
                "chunk_id": f"{stem}-{len(chunks) + 1:03d}",
                "document": document["document"],
                "title": document["title"],
                "section": block["section"],
                "text": body[start:end],
                "page": None,  # markdown has no pages
            })
    return chunks
