from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.engine import RowMapping

from src.agents.case_data_projection_agent import CaseDataProjectionAgent
from src.agents.checklist_agent import ChecklistAgent
from src.agents.dossier_agent import DossierAgent
from src.agents.evidence_intake_agent import EvidenceIntakeAgent
from src.schemas.cases import (
    CaseChecklistEvaluationResponse,
    CaseDossierGenerateResponse,
    CaseEvidenceCreateRequest,
    WorkflowTraceResponse,
    WorkflowTraceStatus,
    WorkflowTraceStep,
    WorkflowTraceStepStatus,
)
from src.services.case_service import CaseService


@dataclass(frozen=True)
class CaseEvidenceIngestionResult:
    record: RowMapping
    workflow_trace: WorkflowTraceResponse


class CaseWorkflowOrchestrator:
    name = "case_workflow_orchestrator"

    def __init__(
        self,
        *,
        case_service: CaseService,
        evidence_intake_agent: EvidenceIntakeAgent,
        case_data_projection_agent: CaseDataProjectionAgent,
        checklist_agent: ChecklistAgent,
        dossier_agent: DossierAgent,
    ) -> None:
        self.case_service = case_service
        self.evidence_intake_agent = evidence_intake_agent
        self.case_data_projection_agent = case_data_projection_agent
        self.checklist_agent = checklist_agent
        self.dossier_agent = dossier_agent

    async def ingest_case_evidence(
        self,
        *,
        case_id: UUID,
        payload: CaseEvidenceCreateRequest,
        upload: UploadFile | None,
    ) -> CaseEvidenceIngestionResult:
        started_at = datetime.now(UTC)
        if self.case_service.get_case(case_id) is None:
            raise ValueError("Case not found")

        result = await self.evidence_intake_agent.run(
            case_id=case_id,
            payload=payload,
            upload=upload,
        )
        projected_fields = sorted(result.derived_case_data)
        self.case_data_projection_agent.run(
            case_id=case_id,
            derived_case_data=result.derived_case_data,
        )
        workflow_trace = self._build_trace(
            workflow="case_evidence_ingestion",
            trigger="upload_case_evidence",
            started_at=started_at,
            steps=[
                WorkflowTraceStep(
                    step_key="case_lookup",
                    agent=self.name,
                    status=WorkflowTraceStepStatus.COMPLETED,
                    summary="Se confirmo que el caso existe antes de procesar el anexo.",
                    target="case",
                    output_fields=["case_id"],
                ),
                WorkflowTraceStep(
                    step_key="evidence_intake",
                    agent=self.evidence_intake_agent.name,
                    status=WorkflowTraceStepStatus.COMPLETED,
                    summary=self._build_evidence_intake_summary(result.record),
                    target="evidence",
                    output_fields=self._build_evidence_output_fields(result.record),
                ),
                WorkflowTraceStep(
                    step_key="case_data_projection",
                    agent=self.case_data_projection_agent.name,
                    status=WorkflowTraceStepStatus.COMPLETED if projected_fields else WorkflowTraceStepStatus.SKIPPED,
                    summary=(
                        f"Se proyectaron datos estructurados hacia el caso: {', '.join(projected_fields)}."
                        if projected_fields
                        else "No surgieron datos estructurados nuevos desde el anexo para proyectar al caso."
                    ),
                    target="case",
                    output_fields=projected_fields,
                ),
            ],
        )
        record = self.evidence_intake_agent.attach_workflow_trace(
            case_id=case_id,
            evidence_id=result.record["id"],
            workflow_trace=workflow_trace,
        )
        return CaseEvidenceIngestionResult(
            record=record or result.record,
            workflow_trace=workflow_trace,
        )

    def evaluate_case_checklist(self, case_id: UUID) -> CaseChecklistEvaluationResponse:
        started_at = datetime.now(UTC)
        evaluation = self.checklist_agent.run(case_id)
        detail = self.case_service.get_case(case_id)
        current_status = detail.status.value if detail is not None else (
            "ready_for_review" if evaluation.ready_for_draft else "needs_evidence"
        )
        workflow_trace = self._build_trace(
            workflow="case_checklist_evaluation",
            trigger="evaluate_case_checklist",
            started_at=started_at,
            steps=[
                WorkflowTraceStep(
                    step_key="checklist_evaluation",
                    agent=self.checklist_agent.name,
                    status=WorkflowTraceStepStatus.COMPLETED,
                    summary=(
                        "Se evaluo la suficiencia del expediente con "
                        f"{len(evaluation.missing_critical)} faltantes criticos, "
                        f"{len(evaluation.missing_recommended)} faltantes recomendados y estado {current_status}."
                    ),
                    target="case",
                    output_fields=["ready_for_draft", "missing_critical", "missing_recommended", "next_step", "status"],
                ),
            ],
        )
        self.case_service.update_metadata(
            case_id,
            {"last_checklist_trace": workflow_trace.model_dump(mode="json")},
        )
        return evaluation.model_copy(update={"workflow_trace": workflow_trace})

    def generate_case_dossier(self, case_id: UUID) -> CaseDossierGenerateResponse:
        started_at = datetime.now(UTC)
        dossier = self.dossier_agent.generate(case_id)
        workflow_trace = self._build_trace(
            workflow="case_dossier_generation",
            trigger="generate_case_dossier",
            started_at=started_at,
            steps=[
                WorkflowTraceStep(
                    step_key="dossier_generation",
                    agent=self.dossier_agent.name,
                    status=WorkflowTraceStepStatus.COMPLETED,
                    summary=(
                        "Se genero el borrador del expediente con "
                        f"{dossier.annex_count} anexos, {dossier.citations_count} citas y {len(dossier.sections)} secciones."
                    ),
                    target="case",
                    output_fields=["file_name", "annex_count", "citations_count", "sections", "download_path"],
                ),
            ],
        )
        self.case_service.update_metadata(
            case_id,
            {"last_dossier_trace": workflow_trace.model_dump(mode="json")},
        )
        return dossier.model_copy(update={"workflow_trace": workflow_trace})

    def build_case_dossier(self, case_id: UUID) -> tuple[bytes, str]:
        return self.dossier_agent.build_docx(case_id)

    def _build_trace(
        self,
        *,
        workflow: str,
        trigger: str,
        started_at: datetime,
        steps: list[WorkflowTraceStep],
    ) -> WorkflowTraceResponse:
        return WorkflowTraceResponse(
            trace_id=uuid4(),
            workflow=workflow,
            orchestrator=self.name,
            trigger=trigger,
            status=WorkflowTraceStatus.COMPLETED,
            started_at=started_at,
            completed_at=datetime.now(UTC),
            steps=steps,
        )

    @staticmethod
    def _build_evidence_intake_summary(record: RowMapping) -> str:
        metadata = record.get("metadata") or {}
        classification_label = metadata.get("classification_label")
        if classification_label:
            return f"Se analizo y persistio el anexo con clasificacion {classification_label}."
        return "Se analizo y persistio el anexo en el expediente."

    @staticmethod
    def _build_evidence_output_fields(record: RowMapping) -> list[str]:
        metadata = record.get("metadata") or {}
        output_fields = ["classification_label", "annex_title"]
        if metadata.get("structured_chat"):
            output_fields.append("structured_chat")
        if record.get("extracted_text"):
            output_fields.append("extracted_text")
        if record.get("transcription_text"):
            output_fields.append("transcription_text")
        if record.get("normalized_binary_content"):
            output_fields.append("normalized_audio")
        return output_fields