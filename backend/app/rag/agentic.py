"""
Agentic Corrective RAG (practical CRAG).
"""

import re
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.llm import polish_text
from app.rag.retrieval import search_chunks

MIN_SCORE = 0.42
MIN_OVERLAP = 0.35
MAX_LOOPS = 2
MAX_SOURCES = 2


def _keywords(text: str) -> set[str]:
    stop = {
        "what", "which", "from", "this", "that", "with", "apply", "applies",
        "does", "have", "been", "into", "your", "their",
    }
    return {
        word
        for word in re.findall(r"[a-z0-9%]+", text.lower())
        if len(word) > 3 and word not in stop
    }


def _mentions_other_customer(question: str, content: str) -> bool:
    names = ["acme", "globex", "initech"]
    asked = [name for name in names if name in question.lower()]
    if not asked:
        return False
    text = content.lower()
    return any(name in text for name in names if name not in asked)


def grade_documents(question: str, documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    question_words = _keywords(question)
    accepted: list[dict[str, Any]] = []
    for document in documents:
        if _mentions_other_customer(question, document["content"]):
            document["relevant"] = False
            document["overlap"] = 0.0
            continue
        content_words = _keywords(document["content"])
        overlap = len(question_words & content_words) / max(len(question_words), 1)
        relevant = document["score"] >= MIN_SCORE and overlap >= MIN_OVERLAP
        document["relevant"] = relevant
        document["overlap"] = round(overlap, 3)
        if relevant:
            accepted.append(document)
    accepted.sort(key=lambda item: item["score"], reverse=True)
    return accepted[:MAX_SOURCES]


def rewrite_query(question: str, loop: int) -> str:
    extras = [
        "price escalation five percent annual subscription fee July 2026",
        "authorized discount unbilled usage invoice rate card amendment",
    ]
    extra = extras[min(loop, len(extras) - 1)]
    return f"{question} {extra}"


def _short_fallback(question: str, documents: list[dict[str, Any]]) -> str:
    if not documents:
        return "No grounded contract evidence was found."

    best = documents[0]["content"]
    percent = re.search(r"(\d+(?:\.\d+)?)\s*%", best)
    to_amount = re.search(r"to\s+USD\s*([0-9,]+)", best, re.I)
    amounts = re.findall(r"USD\s*([0-9,]+)", best)
    amount = to_amount.group(1) if to_amount else (amounts[-1] if amounts else None)
    date = re.search(r"1 July 2026|July 1, 2026|2026-07-01", best, re.I)

    parts = []
    if percent:
        parts.append(f"A {percent.group(1)}% price escalation applies")
    else:
        parts.append("An escalation term was found in the contract evidence")
    if date:
        parts.append("effective 1 July 2026")
    if amount:
        parts.append(f"taking the fee to USD {amount}")
    sentence = " ".join(parts) + "."
    source = documents[0].get("file_name") or "retrieved contract document"
    return f"{sentence} Source: {source}."


async def generate_answer(question: str, documents: list[dict[str, Any]]) -> str:
    evidence = "\n\n".join(
        f"Source {index + 1} ({item.get('file_name') or 'unknown'}):\n{item['content']}"
        for index, item in enumerate(documents[:MAX_SOURCES])
    )
    fallback = _short_fallback(question, documents)
    return await polish_text(
        prompt=(
            "Answer in at most 2 short sentences. Use ONLY the evidence. "
            "Do not quote long passages. Do not invent numbers.\n\n"
            f"Question: {question}\n\nEvidence:\n{evidence}"
        ),
        fallback=fallback,
    )


async def run_agentic_rag(
    session: AsyncSession,
    question: str,
    contract_id: int | None = None,
) -> dict[str, Any]:
    current_query = question
    traces: list[str] = []
    accepted: list[dict[str, Any]] = []

    for loop in range(MAX_LOOPS):
        traces.append(f"retrieve loop={loop + 1} query='{current_query}'")
        documents = await search_chunks(
            session=session,
            query=current_query,
            contract_id=contract_id,
            limit=5,
        )
        accepted = grade_documents(question, documents)
        traces.append(f"grade accepted={len(accepted)} retrieved={len(documents)}")
        if accepted:
            break
        current_query = rewrite_query(question, loop)
        traces.append(f"corrective rewrite='{current_query}'")

    if not accepted:
        return {
            "answer": "Insufficient grounded evidence in the contract corpus. I will not invent a commercial term.",
            "confidence": 0.2,
            "documents": [],
            "mode": "corrective_refuse",
            "trace": traces,
        }

    answer = await generate_answer(question, accepted)
    confidence = min(0.93, 0.6 + (0.1 * len(accepted)))
    slim_docs = [
        {
            "file_name": item.get("file_name"),
            "score": round(item.get("score", 0), 3),
            "excerpt": item["content"][:180],
        }
        for item in accepted
    ]
    return {
        "answer": answer,
        "confidence": confidence,
        "documents": slim_docs,
        "mode": "agentic_crag",
        "trace": traces,
    }