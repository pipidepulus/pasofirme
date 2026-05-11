from __future__ import annotations

from uuid import UUID

from src.agents.base import AgentBase
from src.schemas.cases import CaseIntakeUpdateRequest
from src.services.case_service import CaseService


class CaseDataProjectionAgent(AgentBase):
    name = "case_data_projection_agent"

    def __init__(self, case_service: CaseService) -> None:
        self.case_service = case_service

    def run(self, *, case_id: UUID, derived_case_data: dict[str, dict]) -> None:
        if not derived_case_data:
            return

        current_case = self.case_service.get_case(case_id)
        if current_case is None:
            return

        merged_payload: dict[str, dict] = {}
        for field_name, derived_value in derived_case_data.items():
            existing_value = getattr(current_case, field_name)
            existing_payload = existing_value.model_dump(mode="json") if existing_value is not None else {}
            merged_payload[field_name] = {
                key: derived_value.get(key) if derived_value.get(key) not in (None, "") else existing_payload.get(key)
                for key in set(existing_payload) | set(derived_value)
            }

        if merged_payload:
            self.case_service.update_intake(case_id, CaseIntakeUpdateRequest.model_validate(merged_payload))