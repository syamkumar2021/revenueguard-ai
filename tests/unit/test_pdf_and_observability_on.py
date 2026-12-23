"""New tests: PDF loader + LangSmith-on branch."""

import os
from io import BytesIO

import app.core.observability as observability
from app.rag.loaders import extract_text


def test_pdf_loader():
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)
    text = extract_text("contract.pdf", buffer.getvalue())
    assert isinstance(text, str)


def test_observability_turns_on(monkeypatch):
    class Settings:
        LANGCHAIN_API_KEY = "sk-test-key"
        LANGCHAIN_PROJECT = "revenueguard-ai"

    monkeypatch.setattr(observability, "get_settings", lambda: Settings())
    observability.setup_observability()
    assert os.environ.get("LANGCHAIN_TRACING_V2") == "true"
    assert os.environ.get("LANGCHAIN_PROJECT") == "revenueguard-ai"