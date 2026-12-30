"""Deterministic info-pack ingestion and section-aware chunking."""

from dataclasses import dataclass, asdict
from pathlib import Path
import re
from typing import List


@dataclass(frozen=True)
class InfoChunk:
    """A single grounded passage from the organiser-approved info pack."""

    chunk_id: str
    doc_name: str
    section_id: str
    text: str

    def to_dict(self) -> dict:
        """Serialize chunk to dictionary."""
        return asdict(self)


_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+)$")


def chunk_markdown_or_text(doc_name: str, content: str) -> List[InfoChunk]:
    """Split markdown or plain text into section-aware chunks.

    Preserves document name, section heading/ID, and exact supporting passage.
    """
    chunks: List[InfoChunk] = []
    current_section = "General"
    buffer: List[str] = []
    idx = 0

    def flush() -> None:
        nonlocal idx
        text = "\n".join(buffer).strip()
        if text:
            idx += 1
            chunks.append(
                InfoChunk(
                    chunk_id=f"{doc_name}::sec_{idx}",
                    doc_name=doc_name,
                    section_id=current_section,
                    text=text,
                )
            )
        buffer.clear()

    for line in content.splitlines():
        match = _HEADING_RE.match(line.strip())
        if match:
            flush()
            current_section = match.group(2).strip()
        else:
            buffer.append(line)

    flush()
    return chunks


def load_info_pack(info_pack_dir: Path) -> List[InfoChunk]:
    """Load all .md and .txt files from the info-pack directory into chunks."""
    if not info_pack_dir.exists():
        return []

    all_chunks: List[InfoChunk] = []
    for path in sorted(info_pack_dir.iterdir()):
        if path.is_file() and path.suffix.lower() in {".md", ".txt"}:
            content = path.read_text(encoding="utf-8")
            all_chunks.extend(chunk_markdown_or_text(path.name, content))
    return all_chunks
