from __future__ import annotations

from uuid import UUID

from src.agents.base import AgentBase
from src.schemas.cases import CaseDossierGenerateResponse
from src.services.dossier_generation_service import DossierGenerationService


class DossierAgent(AgentBase):
    name = "dossier_agent"

    def __init__(self, dossier_generation_service: DossierGenerationService) -> None:
        self.dossier_generation_service = dossier_generation_service

    def generate(self, case_id: UUID) -> CaseDossierGenerateResponse:
        return self.dossier_generation_service.generate(case_id)

    def build_docx(self, case_id: UUID) -> tuple[bytes, str]:
        return self.dossier_generation_service.build_docx(case_id)