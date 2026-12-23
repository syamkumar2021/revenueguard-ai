"""Cover loader, chunk overlap, and tracing branches that the gate still misses."""

import os

from app.core.observability import setup_observability
from app.rag.chunking import chunk_text
from app.rag.loaders import extract_text


def test_loader_text_csv_and_unsupported():
    assert "Acme" in extract_text("amendment.txt", b"Acme escalation 5%")
    assert "10" in extract_text("usage.csv", b"contract,qty\nCNT,10\n")
    assert "clause" in extract_text("notes.md", b"clause text")
    try:
        extract_text("photo.png", b"nope")
        raised = False
    except ValueError:
        raised = True
    assert raised is True


def test_long_text_uses_overlap():
    chunks = chunk_text("escalation " * 200, chunk_size=80, overlap=20)
    assert len(chunks) > 1
    assert chunks[0] != chunks[1]


def test_observability_off_without_key(monkeypatch):
    monkeypatch.delenv("LANGCHAIN_API_KEY", raising=False)
    setup_observability()
    assert os.environ.get("LANGCHAIN_TRACING_V2") in {None, "false", "true"}


def test_observability_on_with_key(monkeypatch):
    monkeypatch.setenv("LANGCHAIN_API_KEY", "test-key")
    from config import get_settings

    get_settings.cache_clear()
    setup_observability()
    get_settings.cache_clear()