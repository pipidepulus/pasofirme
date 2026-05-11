import json
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from src.schemas.kb import SearchKbRequest


class KbChunkRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def replace_chunks(self, source_id: UUID, chunks: list[dict]) -> int:
        self.session.execute(
            text("DELETE FROM kb_chunks WHERE source_id = :source_id"),
            {"source_id": str(source_id)},
        )
        for index, chunk in enumerate(chunks):
            embedding = chunk.get("embedding")
            if embedding is None:
                self.session.execute(
                    text(
                        """
                        INSERT INTO kb_chunks (source_id, chunk_index, chunk, embedding, metadata)
                        VALUES (:source_id, :chunk_index, :chunk, NULL, CAST(:metadata AS jsonb))
                        """
                    ),
                    {
                        "source_id": str(source_id),
                        "chunk_index": index,
                        "chunk": chunk["chunk"],
                        "metadata": json.dumps(chunk["metadata"]),
                    },
                )
                continue
            self.session.execute(
                text(
                    """
                    INSERT INTO kb_chunks (source_id, chunk_index, chunk, embedding, metadata)
                    VALUES (
                      :source_id,
                      :chunk_index,
                      :chunk,
                      CAST(:embedding AS vector),
                      CAST(:metadata AS jsonb)
                    )
                    """
                ),
                {
                    "source_id": str(source_id),
                    "chunk_index": index,
                    "chunk": chunk["chunk"],
                    "embedding": self._vector_literal(embedding),
                    "metadata": json.dumps(chunk["metadata"]),
                },
            )
        self.session.commit()
        return len(chunks)

    def search_chunks(self, query_embedding: list[float], payload: SearchKbRequest) -> list[dict]:
        filters = [
            "s.active = TRUE",
            "c.embedding IS NOT NULL",
        ]
        params = {
            "top_k": payload.top_k,
            "query_embedding": self._vector_literal(query_embedding),
        }

        if payload.document_type:
            filters.append("s.document_type = :document_type")
            params["document_type"] = payload.document_type

        if payload.authority:
            filters.append("s.authority = :authority")
            params["authority"] = payload.authority.value

        if payload.stage:
            filters.append("(c.metadata->>'stage' = :stage OR c.metadata->>'stage' IS NULL)")
            params["stage"] = payload.stage

        if payload.required_for:
            filters.append("(c.metadata->>'required_for' = :required_for OR c.metadata->>'required_for' IS NULL)")
            params["required_for"] = payload.required_for

        result = self.session.execute(
            text(
                f"""
                SELECT
                  s.source_url,
                  s.source_title,
                  s.document_type,
                  s.authority,
                  s.jurisdiction,
                                    s.metadata AS source_metadata,
                  c.chunk,
                  c.metadata,
                  (1 - (c.embedding <=> CAST(:query_embedding AS vector))) AS score
                FROM kb_chunks c
                JOIN kb_sources s ON s.id = c.source_id
                                WHERE {' AND '.join(filters)}
                ORDER BY c.embedding <=> CAST(:query_embedding AS vector)
                LIMIT :top_k
                """
            ),
                        params,
        )
        rows = []
        for row in result.mappings().all():
            metadata = row["metadata"] or {}
            source_metadata = row["source_metadata"] or {}
            rows.append(
                {
                    "source": row["source_url"],
                    "chunk": row["chunk"],
                    "score": float(row["score"]),
                    "metadata": {
                        "source_url": row["source_url"],
                        "source_title": row["source_title"] or row["source_url"],
                        "document_type": row["document_type"],
                        "authority": row["authority"],
                        "jurisdiction": row["jurisdiction"],
                        "requirement_code": metadata.get("requirement_code"),
                        "required_for": metadata.get("required_for"),
                        "stage": metadata.get("stage"),
                        "priority_level": source_metadata.get("priority_level"),
                        "normative_weight": source_metadata.get("normative_weight"),
                        "jurisprudence_preference": source_metadata.get("jurisprudence_preference"),
                        "precedent_level": source_metadata.get("precedent_level"),
                        "validation_basis": source_metadata.get("validation_basis"),
                        "uso_expediente": source_metadata.get("uso_expediente"),
                    },
                }
            )
        return rows

    @staticmethod
    def _vector_literal(values: list[float]) -> str:
        return "[" + ",".join(f"{value:.8f}" for value in values) + "]"