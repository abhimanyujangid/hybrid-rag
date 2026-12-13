"""Load markdown documents and pull out their titles."""
import re
from pathlib import Path

FRONT_MATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
H1 = re.compile(r"^#\s+(.+)$", re.MULTILINE)
ANCHOR = re.compile(r"\s*\{\s*#[^}]*\}\s*$")


def clean_heading(heading: str) -> str:
    """Drop the '{ #anchor }' suffix the FastAPI docs add to headings."""
    return ANCHOR.sub("", heading).strip()


def load_documents(folder: Path | str) -> list[dict]:
    """Return one {document, title, text} per markdown file, sorted by file name."""
    documents = []
    for path in sorted(Path(folder).glob("*.md")):
        text = FRONT_MATTER.sub("", path.read_text(encoding="utf-8"))
        match = H1.search(text)
        title = clean_heading(match.group(1)) if match else path.stem
        documents.append({"document": path.name, "title": title, "text": text})
    return documents
