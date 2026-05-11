from collections.abc import Sequence
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from src.schemas.kb import IngestionStatus, RegisterKbSourceRequest


class KbSourceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_source(self, payload: RegisterKbSourceRequest) -> RowMapping:
        domain = urlparse(str(payload.source_url)).netloc
        query = text(
            """
            INSERT INTO kb_sources (
              authority,
              source_domain,
              source_url,
              source_title,
              document_type,
              jurisdiction,
              filing_authority,
              metadata,
              ingestion_status,
              active
            ) VALUES (
              :authority,
              :source_domain,
              :source_url,
              :source_title,
              :document_type,
              :jurisdiction,
              :filing_authority,
              CAST(:metadata AS jsonb),
              :ingestion_status,
              TRUE
            )
            ON CONFLICT (source_url) DO UPDATE SET
              source_title = EXCLUDED.source_title,
              document_type = EXCLUDED.document_type,
              jurisdiction = EXCLUDED.jurisdiction,
              filing_authority = EXCLUDED.filing_authority,
              metadata = EXCLUDED.metadata,
              ingestion_status = :ingestion_status,
              active = TRUE,
              updated_at = NOW()
            RETURNING id AS source_id, ingestion_status
            """
        )
        result = self.session.execute(
            query,
            {
                "authority": payload.authority.value,
                "source_domain": domain,
                "source_url": str(payload.source_url),
                "source_title": payload.source_title,
                "document_type": payload.document_type,
                "jurisdiction": payload.metadata.jurisdiction,
                "filing_authority": payload.metadata.filing_authority,
                "metadata": payload.metadata.model_dump_json(),
                "ingestion_status": IngestionStatus.PENDING.value,
            },
        )
        self.session.commit()
        return result.mappings().one()

    def get_source(self, source_id: UUID) -> RowMapping | None:
        result = self.session.execute(
            text("SELECT * FROM kb_sources WHERE id = :source_id"),
            {"source_id": str(source_id)},
        )
        return result.mappings().first()

    def get_source_by_url(self, source_url: str) -> RowMapping | None:
        result = self.session.execute(
            text("SELECT * FROM kb_sources WHERE source_url = :source_url"),
            {"source_url": source_url},
        )
        return result.mappings().first()

    def list_sources(self) -> Sequence[RowMapping]:
        result = self.session.execute(
            text("SELECT * FROM kb_sources ORDER BY updated_at DESC, created_at DESC")
        )
        return result.mappings().all()

    def deactivate_source(self, source_id: UUID) -> None:
        self.session.execute(
            text(
                "UPDATE kb_sources SET active = FALSE, updated_at = NOW() WHERE id = :source_id"
            ),
            {"source_id": str(source_id)},
        )
        self.session.commit()

    def mark_status(self, source_id: UUID, status: IngestionStatus) -> None:
        self.session.execute(
            text(
                """
                UPDATE kb_sources
                SET ingestion_status = :status,
                    updated_at = NOW()
                WHERE id = :source_id
                """
            ),
            {"source_id": str(source_id), "status": status.value},
        )
        self.session.commit()

    def update_ingested_source(
        self,
        source_id: UUID,
        *,
        source_title: str | None,
        content_hash: str,
        raw_text: str,
        metadata: dict,
    ) -> None:
        self.session.execute(
            text(
                """
                UPDATE kb_sources
                SET source_title = COALESCE(:source_title, source_title),
                    content_hash = :content_hash,
                    raw_text = :raw_text,
                    metadata = COALESCE(metadata, '{}'::jsonb) || CAST(:metadata AS jsonb),
                    last_crawled_at = NOW(),
                    ingestion_status = :status,
                    updated_at = NOW()
                WHERE id = :source_id
                """
            ),
            {
                "source_id": str(source_id),
                "source_title": source_title,
                "content_hash": content_hash,
                "raw_text": raw_text,
                "metadata": __import__("json").dumps(metadata),
                "status": IngestionStatus.PROCESSED.value,
            },
        )
        self.session.commit()

    def list_sources_for_refresh(self, authority: str, limit: int, active_only: bool) -> Sequence[RowMapping]:
        query = text(
            """
            SELECT *
            FROM kb_sources
            WHERE authority = :authority
              AND (:active_only = FALSE OR active = TRUE)
            ORDER BY COALESCE(last_crawled_at, created_at) ASC
            LIMIT :limit
            """
        )
        result = self.session.execute(
            query,
            {
                "authority": authority,
                "limit": limit,
                "active_only": active_only,
            },
        )
        return result.mappings().all()