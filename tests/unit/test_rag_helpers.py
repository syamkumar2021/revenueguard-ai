"""Unit tests for RAG helpers. No embedding model is loaded."""

from app.rag.agentic import _short_fallback, grade_documents, rewrite_query
from app.rag.chunking import chunk_text
from app.rag.loaders import extract_text


def test_chunk_text_small():
    chunks = chunk_text("short text")
    assert chunks == ["short text"]


def test_chunk_text_overlap():
    text = "a" * 900
    chunks = chunk_text(text, chunk_size=700, overlap=120)
    assert len(chunks) >= 2


def test_extract_txt():
    text = extract_text("note.txt", b"hello contract")
    assert "hello contract" in text


def test_grade_keeps_high_score_acme_doc():
    docs = [
        {
            "content": "Acme price escalation five percent July 2026 USD 1,050,000",
            "score": 0.7,
            "file_name": "acme.txt",
        },
        {
            "content": "Globex usage agreement billed units",
            "score": 0.2,
            "file_name": "globex.txt",
        },
    ]
    accepted = grade_documents("What price escalation applies to Acme from July 2026?", docs)
    assert accepted
    assert accepted[0]["file_name"] == "acme.txt"


def test_short_fallback_uses_to_amount():
    docs = [
        {
            "content": "five percent (5%) from USD 1,000,000 to USD 1,050,000 effective 1 July 2026",
            "file_name": "amendment.txt",
        }
    ]
    answer = _short_fallback("escalation?", docs)
    assert "1,050,000" in answer
    assert "5%" in answer


def test_rewrite_query_adds_terms():
    rewritten = rewrite_query("escalation?", 0)
    assert "escalation" in rewritten.lower()