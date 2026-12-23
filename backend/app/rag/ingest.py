"""
Ingest one or many documents into pgvector.
"""

import json
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.embedding import ContractEmbedding
from app.rag.chunking import chunk_text
from app.rag.embeddings import embed_texts
from app.rag.loaders import extract_text

logger = logging.getLogger(__name__)


async def ingest_files(
    session: AsyncSession,
    contract_id: int,
    files: list[tuple[str, bytes]],
) -> dict:
    stored = 0
    skipped: list[str] = []

    for filename, content in files:
        try:
            text = extract_text(filename, content)
        except Exception as e:
            skipped.append(f"{filename}: {e}")
            continue

        chunks = chunk_text(text)
        if not chunks:
            skipped.append(f"{filename}: no text extracted")
            continue

        existing = await session.execute(
            select(ContractEmbedding).where(ContractEmbedding.contract_id == contract_id)
        )
        for row in existing.scalars().all():
            meta = json.loads(row.metadata_json or "{}")
            if meta.get("file_name") == filename:
                await session.delete(row)
        await session.flush()

        vectors = embed_texts(chunks)
        for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
            session.add(
                ContractEmbedding(
                    contract_id=contract_id,
                    chunk_text=chunk,
                    embedding=vector,
                    metadata_json=json.dumps(
                        {
                            "file_name": filename,
                            "chunk_index": index,
                        }
                    ),
                )
            )
            stored += 1

        logger.info("Ingested %s chunks from %s", len(chunks), filename)

    await session.commit()
    return {"contract_id": contract_id, "chunks_stored": stored, "skipped": skipped}