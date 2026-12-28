"""Document loading and overlapping text chunking for local RAG."""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from pypdf import PdfReader


def extract_text(path: str | Path) -> str:
    """Extract text from UTF-8 text/Markdown files or PDFs."""
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix in {".txt", ".md"}:
        return source.read_text(encoding="utf-8")
    if suffix == ".pdf":
        reader = PdfReader(str(source))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError(f"unsupported document type: {suffix or 'no extension'}")


def chunk_text(text: str, *, chunk_size: int = 700, overlap: int = 100) -> list[str]:
    """Split text into bounded character chunks with a fixed overlap."""
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("require chunk_size > overlap >= 0")
    normalized = " ".join(text.split())
    if not normalized:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        if end < len(normalized):
            boundary = normalized.rfind(" ", start, end)
            if boundary > start + chunk_size // 2:
                end = boundary
        chunks.append(normalized[start:end].strip())
        if end == len(normalized):
            break
        start = max(end - overlap, start + 1)
    return chunks


def ingest_paths(paths: Iterable[str | Path]) -> list[dict[str, str]]:
    """Extract and chunk input files into stable records."""
    records: list[dict[str, str]] = []
    for path in paths:
        source = Path(path)
        for index, chunk in enumerate(chunk_text(extract_text(source))):
            records.append(
                {"id": f"{source.stem}-{index:04d}", "text": chunk, "source": source.name}
            )
    return records
