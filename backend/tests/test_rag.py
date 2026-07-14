"""Tests for text chunking."""

import pytest

from rag.extractor import TextChunker, DocumentExtractor


def test_chunker_basic():
    chunker = TextChunker(chunk_size=100, chunk_overlap=20)
    text = "Paragraph one.\n\nParagraph two with more content.\n\nParagraph three."
    chunks = chunker.chunk(text)
    assert len(chunks) >= 1
    assert all("content" in c for c in chunks)
    assert all("chunk_index" in c for c in chunks)


def test_chunker_empty():
    chunker = TextChunker()
    assert chunker.chunk("") == []
    assert chunker.chunk("   ") == []


def test_chunker_long_text():
    chunker = TextChunker(chunk_size=50, chunk_overlap=10)
    text = "Word " * 200
    chunks = chunker.chunk(text)
    assert len(chunks) > 1


@pytest.mark.asyncio
async def test_extract_text():
    import tempfile
    import os

    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        f.write("Hello, NexusAI!")
        f.flush()
        content = await DocumentExtractor.extract(f.name, "txt")
        os.unlink(f.name)

    assert "Hello, NexusAI!" in content
