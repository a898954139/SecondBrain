"""Chunking utilities for long-term memory ingestion."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    """A semantic-ish chunk with section context."""

    chunk_index: int
    content: str
    section: str | None
    token_count: int


def _estimate_tokens(text: str) -> int:
    # Rough approximation for routing/indexing decisions.
    return max(1, len(text.split()))


def split_markdown_semantic(
    text: str,
    max_chars: int = 900,
    overlap_chars: int = 140,
) -> list[Chunk]:
    """Split text by headers/paragraph boundaries with light overlap."""
    if not text.strip():
        return []

    chunks: list[Chunk] = []
    section: str | None = None
    buffer = ""

    parts = re.split(r"\n{2,}", text)
    for part in parts:
        candidate = part.strip()
        if not candidate:
            continue
        if candidate.startswith("#"):
            section = candidate.lstrip("#").strip()[:300] or section

        if len(buffer) + len(candidate) + 2 <= max_chars:
            buffer = f"{buffer}\n\n{candidate}".strip()
            continue

        if buffer:
            chunks.append(
                Chunk(
                    chunk_index=len(chunks),
                    content=buffer,
                    section=section,
                    token_count=_estimate_tokens(buffer),
                )
            )
            overlap = buffer[-overlap_chars:] if overlap_chars > 0 else ""
            buffer = f"{overlap}\n\n{candidate}".strip()
        else:
            # Very large paragraph fallback.
            start = 0
            while start < len(candidate):
                piece = candidate[start : start + max_chars]
                chunks.append(
                    Chunk(
                        chunk_index=len(chunks),
                        content=piece,
                        section=section,
                        token_count=_estimate_tokens(piece),
                    )
                )
                start += max(1, max_chars - overlap_chars)
            buffer = ""

    if buffer:
        chunks.append(
            Chunk(
                chunk_index=len(chunks),
                content=buffer,
                section=section,
                token_count=_estimate_tokens(buffer),
            )
        )

    return chunks
