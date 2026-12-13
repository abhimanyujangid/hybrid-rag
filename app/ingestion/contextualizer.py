"""Contextual prefix: a short rule-based note saying where a chunk comes from.

The note is stored next to the text, never inside it, so citations are still
checked against the original words.
"""


def add_context(chunks: list[dict]) -> list[dict]:
    """Return copies of the chunks with a '[title / section]' note in `context`."""
    result = []
    for chunk in chunks:
        section, title = chunk["section"], chunk["title"]
        # The section path usually starts with the title already.
        if section == title or section.startswith(f"{title} > "):
            where = section
        else:
            where = f"{title} / {section}" if section else title
        result.append({**chunk, "context": f"[{where}]"})
    return result


def search_text(chunk: dict) -> str:
    """What gets indexed and reranked: the note (if any) followed by the text."""
    context = chunk.get("context")
    return f"{context}\n{chunk['text']}" if context else chunk["text"]
