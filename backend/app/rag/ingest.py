from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass
class DocumentChunk:
    content: str
    source: str
    page: int
    chunk_index: int


def load_text_file(path: Path) -> list[tuple[str, int]]:
    text = path.read_text(encoding="utf-8")
    return [(text, 1)]


def load_pdf_file(path: Path) -> list[tuple[str, int]]:
    reader = PdfReader(str(path))
    pages: list[tuple[str, int]] = []
    for i, page in enumerate(reader.pages, start=1):
        content = page.extract_text() or ""
        if content.strip():
            pages.append((content, i))
    return pages


def split_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    if len(text) <= chunk_size:
        return [text.strip()] if text.strip() else []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = end - overlap
    return chunks


def load_documents(source_dir: str | Path) -> list[DocumentChunk]:
    root = Path(source_dir)
    if not root.exists():
        raise FileNotFoundError(f"Document source directory not found: {root}")

    results: list[DocumentChunk] = []
    patterns = ("*.txt", "*.md", "*.pdf")
    files: list[Path] = []
    for pattern in patterns:
        files.extend(sorted(root.rglob(pattern)))

    for path in files:
        if path.suffix.lower() == ".pdf":
            pages = load_pdf_file(path)
        else:
            pages = load_text_file(path)

        chunk_index = 0
        for page_text, page_num in pages:
            for piece in split_text(page_text):
                results.append(
                    DocumentChunk(
                        content=piece,
                        source=path.name,
                        page=page_num,
                        chunk_index=chunk_index,
                    )
                )
                chunk_index += 1
    return results
