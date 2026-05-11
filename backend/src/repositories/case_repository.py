from __future__ import annotations

import json
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from src.schemas.cases import CaseCreateRequest, CaseIntakeUpdateRequest, CaseStatus


class CaseRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self._party_data_columns_supported: bool | None = None

    def create_case(self, payload: CaseCreateRequest) -> RowMapping:
        result = self.session.execute(
            text(
                """
                INSERT INTO cases (claimant_role, goal, status, narrative_text)
                VALUES (:claimant_role, :goal, :status, :narrative_text)
                RETURNING id, control_number, status, created_at, updated_at
                """
            ),
            {
                "claimant_role": payload.claimant_role.value,
                "goal": payload.goal.value,
                "status": CaseStatus.DRAFT.value,
                "narrative_text": payload.narrative_text,
            },
        )
        self.session.commit()
        return result.mappings().one()

    def get_case(self, case_id: UUID) -> RowMapping | None:
        result = self.session.execute(
            text(
                """
                SELECT c.*, COALESCE(COUNT(e.id), 0) AS evidence_count
                FROM cases c
                LEFT JOIN case_evidence e ON e.case_id = c.id
                WHERE c.id = :case_id
                GROUP BY c.id
                """
            ),
            {"case_id": str(case_id)},
        )
        return result.mappings().first()

    def update_intake(self, case_id: UUID, payload: CaseIntakeUpdateRequest) -> RowMapping | None:
        assignments: list[str] = []
        params: dict[str, str] = {"case_id": str(case_id)}
        metadata_patch: dict[str, dict] = {}
        supports_party_data_columns = self._supports_party_data_columns()

        if payload.narrative_text is not None:
            assignments.append("narrative_text = :narrative_text")
            params["narrative_text"] = payload.narrative_text
        if payload.child_data is not None:
            serialized_child_data = payload.child_data.model_dump(mode="json")
            if supports_party_data_columns:
                assignments.append("child_data = CAST(:child_data AS jsonb)")
                params["child_data"] = json.dumps(serialized_child_data, ensure_ascii=True)
            else:
                metadata_patch["child_data"] = serialized_child_data
        if payload.caregiver_data is not None:
            serialized_caregiver_data = payload.caregiver_data.model_dump(mode="json")
            if supports_party_data_columns:
                assignments.append("caregiver_data = CAST(:caregiver_data AS jsonb)")
                params["caregiver_data"] = json.dumps(serialized_caregiver_data, ensure_ascii=True)
            else:
                metadata_patch["caregiver_data"] = serialized_caregiver_data
        if payload.respondent_data is not None:
            serialized_respondent_data = payload.respondent_data.model_dump(mode="json")
            if supports_party_data_columns:
                assignments.append("respondent_data = CAST(:respondent_data AS jsonb)")
                params["respondent_data"] = json.dumps(serialized_respondent_data, ensure_ascii=True)
            else:
                metadata_patch["respondent_data"] = serialized_respondent_data
        if payload.child_summary is not None:
            assignments.append("child_summary = :child_summary")
            params["child_summary"] = payload.child_summary
        if payload.caregiver_summary is not None:
            assignments.append("caregiver_summary = :caregiver_summary")
            params["caregiver_summary"] = payload.caregiver_summary
        if payload.respondent_summary is not None:
            assignments.append("respondent_summary = :respondent_summary")
            params["respondent_summary"] = payload.respondent_summary
        if payload.claim_summary is not None:
            assignments.append("claim_summary = :claim_summary")
            params["claim_summary"] = payload.claim_summary
        if payload.goal is not None:
            assignments.append("goal = :goal")
            params["goal"] = payload.goal.value
        if metadata_patch:
            assignments.append("metadata = COALESCE(metadata, '{}'::jsonb) || CAST(:metadata_patch AS jsonb)")
            params["metadata_patch"] = json.dumps(metadata_patch, ensure_ascii=True)

        if not assignments:
            return self.get_case(case_id)

        assignments.append("updated_at = NOW()")
        result = self.session.execute(
            text(
                f"""
                UPDATE cases
                SET {', '.join(assignments)}
                WHERE id = :case_id
                RETURNING id
                """
            ),
            params,
        )
        updated = result.first()
        self.session.commit()
        if updated is None:
            return None
        return self.get_case(case_id)

    def _supports_party_data_columns(self) -> bool:
        if self._party_data_columns_supported is not None:
            return self._party_data_columns_supported

        result = self.session.execute(
            text(
                """
                SELECT COUNT(*)
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'cases'
                  AND column_name IN ('child_data', 'caregiver_data', 'respondent_data')
                """
            )
        )
        self._party_data_columns_supported = int(result.scalar_one()) == 3
        return self._party_data_columns_supported

    def update_status(self, case_id: UUID, status: CaseStatus) -> None:
        self.session.execute(
            text(
                """
                UPDATE cases
                SET status = :status,
                    updated_at = NOW()
                WHERE id = :case_id
                """
            ),
            {"case_id": str(case_id), "status": status.value},
        )
        self.session.commit()

    def update_metadata(self, case_id: UUID, metadata_patch: dict) -> RowMapping | None:
        result = self.session.execute(
            text(
                """
                UPDATE cases
                SET metadata = COALESCE(metadata, '{}'::jsonb) || CAST(:metadata_patch AS jsonb),
                    updated_at = NOW()
                WHERE id = :case_id
                RETURNING id
                """
            ),
            {
                "case_id": str(case_id),
                "metadata_patch": json.dumps(metadata_patch, ensure_ascii=True),
            },
        )
        updated = result.first()
        self.session.commit()
        if updated is None:
            return None
        return self.get_case(case_id)

    def list_cases(
        self,
        *,
        query: str | None = None,
        status: str | None = None,
        limit: int = 20,
    ) -> tuple[Sequence[RowMapping], int]:
        filters: list[str] = []
        params: dict[str, str | int] = {"limit": limit}

        if query:
            filters.append(
                """
                (
                    CAST(c.control_number AS TEXT) ILIKE :query
                    OR ('PF-' || LPAD(CAST(c.control_number AS TEXT), 6, '0')) ILIKE :query
                    OR COALESCE(c.narrative_text, '') ILIKE :query
                )
                """
            )
            params["query"] = f"%{query}%"

        if status:
            filters.append("c.status = :status")
            params["status"] = status

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

        rows = self.session.execute(
            text(
                f"""
                SELECT
                    c.*,
                    COALESCE(COUNT(e.id), 0) AS evidence_count
                FROM cases c
                LEFT JOIN case_evidence e ON e.case_id = c.id
                {where_clause}
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT :limit
                """
            ),
            params,
        ).mappings().all()

        total = self.session.execute(
            text(
                f"""
                SELECT COUNT(*)
                FROM cases c
                {where_clause}
                """
            ),
            {key: value for key, value in params.items() if key != "limit"},
        ).scalar_one()

        return rows, int(total)

    def list_case_evidence(self, case_id: UUID) -> Sequence[RowMapping]:
        result = self.session.execute(
            text("SELECT * FROM case_evidence WHERE case_id = :case_id ORDER BY created_at ASC"),
            {"case_id": str(case_id)},
        )
        return result.mappings().all()
