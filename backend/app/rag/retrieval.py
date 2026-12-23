"""
pgvector similarity search.
"""

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.embeddings import embed_query


async def search_chunks(
    session: AsyncSession,
    query: str,
    contract_id: int | None = None,
    limit: int = 5,
) -> list[dict[str, Any]]:
    vector = embed_query(query)
    vector_literal = "[" + ",".join(str(value) for value in vector) + "]"

    sql = """
        SELECT id, contract_id, chunk_text, metadata_json,
               1 - (embedding <=> CAST(:embedding AS vector)) AS score
        FROM contract_embeddings
    """
    params: dict[str, Any] = {"embedding": vector_literal, "limit": limit}
    if contract_id is not None:
        sql += " WHERE contract_id = :contract_id"
        params["contract_id"] = contract_id
    sql += " ORDER BY embedding <=> CAST(:embedding AS vector) LIMIT :limit"

    result = await session.execute(text(sql), params)
    rows = result.mappings().all()

    documents: list[dict[str, Any]] = []
    for row in rows:
        metadata = {}
        if row["metadata_json"]:
            try:
                metadata = json.loads(row["metadata_json"])
            except json.JSONDecodeError:
                metadata = {}
        documents.append(
            {
                "id": row["id"],
                "contract_id": row["contract_id"],
                "content": row["chunk_text"],
                "score": float(row["score"] or 0),
                "file_name": metadata.get("file_name"),
            }
        )
    return documents