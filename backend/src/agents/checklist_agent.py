from __future__ import annotations

from uuid import UUID

from src.agents.base import AgentBase
from src.schemas.cases import CaseChecklistEvaluationResponse
from src.services.expediente_checklist_service import ExpedienteChecklistService


class ChecklistAgent(AgentBase):
    name = "checklist_agent"

    def __init__(self, checklist_service: ExpedienteChecklistService) -> None:
        self.checklist_service = checklist_service

    def run(self, case_id: UUID) -> CaseChecklistEvaluationResponse:
        return self.checklist_service.evaluate(case_id)