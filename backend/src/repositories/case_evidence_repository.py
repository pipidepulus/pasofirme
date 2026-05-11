from __future__ import annotations

import json
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session


class CaseEvidenceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_evidence(
        self,
        *,
        case_id: UUID,
        evidence_type: str,
        file_name: str | None,
        mime_type: str | None,
        description: str | None,
        binary_content: bytes | None,
        normalized_file_name: str | None,
        normalized_mime_type: str | None,
        normalized_binary_content: bytes | None,
        extracted_text: str | None,
        transcription_text: str | None,
        metadata: dict | None = None,
    ) -> RowMapping:
        result = self.session.execute(
            text(
                """
                INSERT INTO case_evidence (
                  case_id,
                  evidence_type,
                  file_name,
                  mime_type,
                  description,
                  binary_content,
                                    normalized_file_name,
                                    normalized_mime_type,
                                    normalized_binary_content,
                  extracted_text,
                  transcription_text,
                  metadata
                ) VALUES (
                  :case_id,
                  :evidence_type,
                  :file_name,
                  :mime_type,
                  :description,
                  :binary_content,
                  :normalized_file_name,
                  :normalized_mime_type,
                  :normalized_binary_content,
                  :extracted_text,
                  :transcription_text,
                  CAST(:metadata AS jsonb)
                )
                RETURNING *
                """
            ),
            {
                "case_id": str(case_id),
                "evidence_type": evidence_type,
                "file_name": file_name,
                "mime_type": mime_type,
                "description": description,
                "binary_content": binary_content,
                "normalized_file_name": normalized_file_name,
                "normalized_mime_type": normalized_mime_type,
                "normalized_binary_content": normalized_binary_content,
                "extracted_text": extracted_text,
                "transcription_text": transcription_text,
                "metadata": json.dumps(metadata or {}),
            },
        )
        self.session.commit()
        return result.mappings().one()

    def list_case_evidence(self, case_id: UUID) -> list[RowMapping]:
        result = self.session.execute(
            text("SELECT * FROM case_evidence WHERE case_id = :case_id ORDER BY created_at ASC"),
            {"case_id": str(case_id)},
        )
        return result.mappings().all()

    def get_evidence(self, case_id: UUID, evidence_id: UUID) -> RowMapping | None:
        result = self.session.execute(
            text("SELECT * FROM case_evidence WHERE case_id = :case_id AND id = :evidence_id LIMIT 1"),
            {"case_id": str(case_id), "evidence_id": str(evidence_id)},
        )
        return result.mappings().first()

    def update_metadata(self, case_id: UUID, evidence_id: UUID, metadata_patch: dict) -> RowMapping | None:
        result = self.session.execute(
            text(
                """
                UPDATE case_evidence
                SET metadata = COALESCE(metadata, '{}'::jsonb) || CAST(:metadata_patch AS jsonb)
                WHERE case_id = :case_id AND id = :evidence_id
                RETURNING *
                """
            ),
            {
                "case_id": str(case_id),
                "evidence_id": str(evidence_id),
                "metadata_patch": json.dumps(metadata_patch, ensure_ascii=True),
            },
        )
        updated = result.mappings().first()
        self.session.commit()
        return updated
