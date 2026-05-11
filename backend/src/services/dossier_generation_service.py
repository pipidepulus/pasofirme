from __future__ import annotations

from io import BytesIO
from typing import Any
from uuid import UUID

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Pt

from src.repositories.case_repository import CaseRepository
from src.schemas.cases import (
    CaseChecklistEvaluationResponse,
    CaseDetailResponse,
    CaseDossierGenerateResponse,
    CaseDossierSection,
    CaseGoal,
    CasePartyIdentity,
)
from src.schemas.kb import CiteKbRequest, KbCitation
from src.services.case_service import CaseService
from src.services.expediente_checklist_service import ExpedienteChecklistService
from src.services.kb_service import KbService


class DossierGenerationService:
    def __init__(
        self,
        case_repository: CaseRepository,
        case_service: CaseService,
        checklist_service: ExpedienteChecklistService,
        kb_service: KbService,
    ) -> None:
        self.case_repository = case_repository
        self.case_service = case_service
        self.checklist_service = checklist_service
        self.kb_service = kb_service

    def generate(self, case_id: UUID) -> CaseDossierGenerateResponse:
        initial_detail = self.case_service.get_case(case_id)
        if initial_detail is None:
            raise ValueError("Case not found")

        evidence = self.case_repository.list_case_evidence(case_id)
        checklist = self.checklist_service.evaluate(case_id)
        detail = self.case_service.get_case(case_id)
        if detail is None:
            raise ValueError("Case not found")

        citations = self._build_citations(detail.narrative_text, evidence)
        file_name = f"expediente_{detail.control_number}.docx"
        sections = self._compose_sections(detail, evidence, checklist, citations)

        return CaseDossierGenerateResponse(
            case_id=detail.case_id,
            control_number=detail.control_number,
            status=detail.status,
            file_name=file_name,
            evidence_count=len(evidence),
            annex_count=len(evidence),
            citations_count=len(citations),
            download_path=f"/cases/{detail.case_id}/dossier/download",
            sections=sections,
        )

    def build_docx(self, case_id: UUID) -> tuple[bytes, str]:
        dossier = self.generate(case_id)
        detail = self.case_service.get_case(case_id)
        if detail is None:
            raise ValueError("Case not found")
        evidence = self.case_repository.list_case_evidence(case_id)
        document = Document()

        self._configure_document(document)
        self._add_judicial_header(document, detail)
        self._add_reference_block(document, detail)
        self._add_opening_paragraph(document, detail, evidence)

        for section in dossier.sections:
            self._add_report_section(document, section.title, section.content)

        self._add_signature_block(document, detail)

        payload = BytesIO()
        document.save(payload)
        return payload.getvalue(), dossier.file_name

    def _build_citations(self, narrative_text: str, evidence: list[Any]) -> list[KbCitation]:
        context_fragments = [narrative_text.strip()]
        context_fragments.extend(
            item.get("transcription_text", "").strip()
            for item in evidence
            if item.get("transcription_text") and item.get("transcription_text", "").strip()
        )
        context_fragments.extend(
            item.get("extracted_text", "").strip()
            for item in evidence
            if item.get("extracted_text") and item.get("extracted_text", "").strip()
        )
        query_text = "\n\n".join(fragment for fragment in context_fragments[:4] if fragment)

        if not query_text:
            return []

        try:
            return self.kb_service.cite_kb(
                CiteKbRequest(
                    query=query_text,
                    top_k=5,
                    document_type=None,
                    authority=None,
                    stage="demanda",
                    required_for="demanda",
                )
            )
        except Exception:
            return []

    def _compose_sections(
        self,
        detail: CaseDetailResponse,
        evidence: list[Any],
        checklist: CaseChecklistEvaluationResponse,
        citations: list[KbCitation],
    ) -> list[CaseDossierSection]:
        return [
            CaseDossierSection(
                title="I. HECHOS",
                content="\n".join(self._build_fact_lines(detail, evidence, checklist)),
            ),
            CaseDossierSection(
                title="II. PRETENSIONES",
                content="\n".join(self._build_claim_lines(detail, evidence, checklist)),
            ),
            CaseDossierSection(
                title="III. PRUEBAS",
                content="\n".join(self._build_evidence_lines(evidence, checklist)),
            ),
            CaseDossierSection(
                title="IV. FUNDAMENTOS DE DERECHO",
                content="\n".join(self._build_grounds_lines(citations)),
            ),
            CaseDossierSection(
                title="V. COMPETENCIA Y CUANTIA",
                content="\n".join(self._build_competence_lines(detail, evidence, checklist)),
            ),
            CaseDossierSection(
                title="VI. NOTIFICACIONES",
                content="\n".join(self._build_notification_lines(detail)),
            ),
        ]

    @staticmethod
    def _configure_document(document: Document) -> None:
        styles = document.styles
        styles["Normal"].font.name = "Times New Roman"
        styles["Normal"].font.size = Pt(12)

        for section in document.sections:
            section.page_width = Mm(210)
            section.page_height = Mm(297)
            section.top_margin = Mm(30)
            section.right_margin = Mm(25)
            section.bottom_margin = Mm(25)
            section.left_margin = Mm(30)

    def _add_judicial_header(self, document: Document, detail: CaseDetailResponse) -> None:
        for line in (
            "SEÑOR",
            f"JUEZ DE FAMILIA DE {self._infer_filing_city(detail).upper()}",
            "E. S. D.",
        ):
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(line)
            run.bold = True
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)

        document.add_paragraph()

    def _add_reference_block(self, document: Document, detail: CaseDetailResponse) -> None:
        reference_lines = [
            f"REF: {self._resolve_reference_subject(detail)}",
            f"DEMANDANTE: {self._party_name(detail.caregiver_data, 'PARTE DEMANDANTE').upper()}",
            f"EN REPRESENTACION DEL MENOR: {self._party_name(detail.child_data, 'PERSONA MENOR DE EDAD').upper()}",
            f"DEMANDADO: {self._party_name(detail.respondent_data, 'PARTE DEMANDADA').upper()}",
        ]

        for index, line in enumerate(reference_lines, start=1):
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(0 if index < len(reference_lines) else 10)
            run = paragraph.add_run(line)
            run.bold = True
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)

        document.add_paragraph()

    def _add_opening_paragraph(self, document: Document, detail: CaseDetailResponse, evidence: list[Any]) -> None:
        paragraph = document.add_paragraph()
        self._apply_body_format(paragraph)

        claimant_name = self._party_name(detail.caregiver_data, "la parte demandante")
        child_name = self._party_name(detail.child_data, "la persona menor de edad")
        respondent_name = self._party_name(detail.respondent_data, "la parte demandada")
        respondent_city = self._party_location(detail.respondent_data, "domicilio por individualizar en revision final")
        support_clause = self._build_support_clause(evidence)

        claimant_run = paragraph.add_run(claimant_name)
        claimant_run.bold = True
        paragraph.add_run(
            f", mayor de edad, domiciliado(a) en {self._party_location(detail.caregiver_data, 'ciudad por definir en revision final')}, "
        )
        paragraph.add_run(self._build_identification_clause(detail.caregiver_data))
        paragraph.add_run(", actuando en nombre y representacion legal de ")
        child_run = paragraph.add_run(child_name)
        child_run.bold = True
        paragraph.add_run(
            f", {support_clause}, de manera respetuosa comparezco ante su despacho para promover "
        )
        action_run = paragraph.add_run(self._resolve_reference_subject(detail))
        action_run.bold = True
        paragraph.add_run(" en contra de ")
        respondent_run = paragraph.add_run(respondent_name)
        respondent_run.bold = True
        paragraph.add_run(
            f", tambien mayor de edad y domiciliado(a) en {respondent_city}, con fundamento en los siguientes:"
        )

    def _add_report_section(self, document: Document, title: str, content: str) -> None:
        heading = document.add_paragraph()
        heading.paragraph_format.space_before = Pt(12)
        heading.paragraph_format.space_after = Pt(6)
        heading_run = heading.add_run(title.upper())
        heading_run.bold = True
        heading_run.font.name = "Times New Roman"
        heading_run.font.size = Pt(14)

        for line in [piece.strip() for piece in content.splitlines() if piece.strip()]:
            paragraph = document.add_paragraph(style="Normal")
            self._apply_body_format(paragraph)
            paragraph.add_run(line)

    def _add_signature_block(self, document: Document, detail: CaseDetailResponse) -> None:
        document.add_paragraph()

        closing = document.add_paragraph()
        self._apply_body_format(closing)
        closing.add_run("Respetuosamente,")

        signature_line = document.add_paragraph()
        signature_line.paragraph_format.space_before = Pt(24)
        signature_line.paragraph_format.space_after = Pt(0)
        signature_line.paragraph_format.tab_stops.add_tab_stop(Mm(100))
        signature_line.add_run("______________________________\t______________________________")

        signature_names = document.add_paragraph()
        signature_names.paragraph_format.space_after = Pt(0)
        signature_names.paragraph_format.tab_stops.add_tab_stop(Mm(100))
        signature_names.add_run(
            f"{self._party_name(detail.caregiver_data, 'PARTE DEMANDANTE').upper()}\tAPODERADO(A) JUDICIAL"
        )

        signature_ids = document.add_paragraph()
        signature_ids.paragraph_format.tab_stops.add_tab_stop(Mm(100))
        signature_ids.add_run(
            f"{self._build_signature_identifier(detail.caregiver_data)}\tT. P. No. POR DEFINIR EN REVISION"
        )

    def _build_fact_lines(
        self,
        detail: CaseDetailResponse,
        evidence: list[Any],
        checklist: CaseChecklistEvaluationResponse,
    ) -> list[str]:
        claimant_name = self._party_name(detail.caregiver_data, "La parte demandante")
        child_name = self._party_name(detail.child_data, "la persona menor de edad")
        annex_references = self._build_annex_reference_sentences(evidence)

        return [
            (
                f"1. LEGITIMACION: {claimant_name} actua en nombre y representacion de {child_name}, "
                "persona menor de edad respecto de quien se solicita la proteccion alimentaria."
            ),
            (
                "2. HECHOS RELEVANTES: "
                f"{self._ensure_sentence(detail.narrative_text, 'Se reporta incumplimiento en la obligacion alimentaria a favor del menor.')}"
            ),
            (
                "3. SOPORTES INICIALES: "
                f"{self._build_support_summary(annex_references, checklist)}"
            ),
        ]

    def _build_claim_lines(
        self,
        detail: CaseDetailResponse,
        evidence: list[Any],
        checklist: CaseChecklistEvaluationResponse,
    ) -> list[str]:
        child_name = self._party_name(detail.child_data, "la persona menor de edad")
        claims = [
            (
                f"1. PRIMERA: Que se fije a favor de {child_name} una cuota alimentaria "
                "proporcional a sus necesidades y a la capacidad economica de la parte obligada."
            ),
            (
                "2. SEGUNDA: Que se ordene a la parte demandada asumir de manera oportuna y continua "
                "las obligaciones de alimentos en beneficio del menor."
            ),
            (
                "3. TERCERA: Que al momento de definir la cuota se valoren los rubros de alimentacion, "
                "salud, educacion, vestido, vivienda y recreacion del menor."
            ),
        ]

        chat_annex = self._find_first_annex(evidence, self._is_chat_evidence)
        if chat_annex is not None:
            claims.append(
                (
                    f"4. CUARTA: Que al valorar el Anexo {chat_annex}, se tengan en cuenta las manifestaciones "
                    "de incumplimiento, reconocimiento o promesa de pago de la parte obligada."
                )
            )

        expense_annex = self._find_first_annex(evidence, self._is_financial_evidence)
        if expense_annex is not None:
            claims.append(
                (
                    f"{len(claims) + 1}. QUINTA: Que se valoren los soportes economicos visibles en el Anexo {expense_annex} "
                    "para fijar una cuota acorde con las necesidades reales del menor."
                )
            )

        if checklist.missing_critical or checklist.missing_recommended:
            claims.append(
                (
                    f"{len(claims) + 1}. SEXTA: Que se tenga presente la posibilidad de complementar el expediente con "
                    f"los soportes pendientes identificados en revision final: {self._join_missing_items(checklist)}."
                )
            )

        return claims

    def _build_evidence_lines(
        self,
        evidence: list[Any],
        checklist: CaseChecklistEvaluationResponse,
    ) -> list[str]:
        documentary_items = self._collect_annex_items(evidence, self._is_documentary_evidence)
        financial_items = self._collect_annex_items(evidence, self._is_financial_evidence)
        chat_items = self._collect_annex_items(evidence, self._is_chat_evidence)
        audio_items = self._collect_annex_items(evidence, self._is_audio_evidence)

        lines: list[str] = []
        index = 1

        if documentary_items:
            lines.append(f"{index}. DOCUMENTALES: {'; '.join(documentary_items)}.")
            index += 1
        if financial_items:
            lines.append(f"{index}. SOPORTES ECONOMICOS: {'; '.join(financial_items)}.")
            index += 1
        if chat_items:
            lines.append(f"{index}. MENSAJES Y CAPTURAS: {'; '.join(chat_items)}.")
            index += 1
        if audio_items:
            lines.append(f"{index}. AUDIOS Y TRANSCRIPCIONES: {'; '.join(audio_items)}.")
            index += 1

        if not lines:
            lines.append(
                "1. DOCUMENTALES: Se solicita tener como pruebas los soportes documentales y digitales que se alleguen durante la revision final del expediente."
            )
            index += 1

        if checklist.missing_critical or checklist.missing_recommended:
            lines.append(
                f"{index}. COMPLEMENTARIAS: Sin perjuicio de los anexos ya relacionados, se deja constancia de que la revision final debe complementar {self._join_missing_items(checklist)}."
            )

        return lines

    def _build_grounds_lines(self, citations: list[KbCitation]) -> list[str]:
        if not citations:
            return [
                "1. Codigo de la Infancia y la Adolescencia: proteccion integral y derecho de alimentos de ninos, ninas y adolescentes.",
                "2. Codigo Civil Colombiano: obligacion alimentaria a cargo de los padres y reglas generales aplicables.",
                "3. Codigo General del Proceso: reglas procesales para la formulacion y tramite de la demanda correspondiente.",
            ]

        return [
            f'{index + 1}. {item.source_title} ({item.authority}): "{item.quote.strip()}"'
            for index, item in enumerate(citations)
        ]

    def _build_competence_lines(
        self,
        detail: CaseDetailResponse,
        evidence: list[Any],
        checklist: CaseChecklistEvaluationResponse,
    ) -> list[str]:
        if any(self._is_financial_evidence(item) for item in evidence):
            quantia_phrase = "la cuantia se determinara en revision final con base en los soportes economicos allegados"
        else:
            quantia_phrase = "la cuantia se determinara en revision final con base en las cuotas reclamadas y los soportes que se alleguen"

        if checklist.missing_critical or checklist.missing_recommended:
            quantia_phrase = f"{quantia_phrase}, sin perjuicio de la complementacion documental pendiente"

        return [
            (
                "1. COMPETENCIA: Es usted competente por la naturaleza del asunto y por el domicilio reportado "
                f"del menor o de la parte cuidadora, actualmente asociado a {self._infer_filing_city(detail)}."
            ),
            (
                "2. CUANTIA: "
                f"{self._ensure_sentence(quantia_phrase, 'La cuantia se determinara en revision final.')}"
            ),
        ]

    def _build_notification_lines(self, detail: CaseDetailResponse) -> list[str]:
        claimant_name = self._party_name(detail.caregiver_data, "parte demandante")
        respondent_name = self._party_name(detail.respondent_data, "parte demandada")
        return [
            f"A la parte demandante ({claimant_name}): {self._build_notification_contact(detail.caregiver_data)}.",
            f"A la parte demandada ({respondent_name}): {self._build_notification_contact(detail.respondent_data)}.",
        ]

    def _build_annex_reference_sentences(self, evidence: list[Any]) -> list[str]:
        references: list[str] = []
        for index, item in enumerate(evidence, start=1):
            if self._is_chat_evidence(item):
                references.append(
                    f"En el Anexo {index} obra material conversacional relevante para reconstruir el incumplimiento o las manifestaciones de la parte obligada."
                )
            elif self._is_financial_evidence(item):
                references.append(
                    f"En el Anexo {index} reposan soportes economicos que sirven de base para estimar las necesidades del menor."
                )
            elif self._is_civil_registry_evidence(item):
                references.append(
                    f"El Anexo {index} corresponde a documento de registro civil que contribuye a la identificacion del menor."
                )
            elif self._is_identity_evidence(item):
                references.append(
                    f"El Anexo {index} corresponde a soporte de identificacion de una de las partes del expediente."
                )
            elif self._is_audio_evidence(item):
                references.append(
                    f"En el Anexo {index} reposa un audio con informacion relevante sobre los hechos del caso."
                )
        return references[:5]

    @staticmethod
    def _apply_body_format(paragraph) -> None:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.line_spacing = 1.6
        paragraph.paragraph_format.space_after = Pt(6)

    @staticmethod
    def _ensure_sentence(text: str | None, fallback: str) -> str:
        candidate = (text or "").strip()
        if not candidate:
            return fallback
        if candidate.endswith((".", ":", ";")):
            return candidate
        return f"{candidate}."

    def _build_support_clause(self, evidence: list[Any]) -> str:
        if any(self._is_civil_registry_evidence(item) for item in evidence):
            return "conforme lo acredito con el registro civil de nacimiento y demas anexos que acompano"
        return "conforme a la documentacion aportada al expediente"

    def _build_support_summary(
        self,
        annex_references: list[str],
        checklist: CaseChecklistEvaluationResponse,
    ) -> str:
        if annex_references:
            support_text = " ".join(annex_references)
        else:
            support_text = "A la fecha no se han individualizado anexos suficientes dentro del expediente."

        if checklist.missing_critical or checklist.missing_recommended:
            support_text = (
                f"{support_text} Sin perjuicio de lo anterior, la revision final debera complementar "
                f"{self._join_missing_items(checklist)}."
            )
        return support_text

    def _collect_annex_items(self, evidence: list[Any], matcher) -> list[str]:
        items: list[str] = []
        for index, item in enumerate(evidence, start=1):
            if matcher(item):
                items.append(f"{self._describe_evidence_item(item)} (Anexo {index})")
        return items

    def _describe_evidence_item(self, item: Any) -> str:
        evidence_type = self._value_of(item.get("evidence_type"))
        classification = self._value_of((item.get("metadata") or {}).get("classification_label"))
        description = (item.get("description") or "").strip()
        file_name = item.get("file_name") or "archivo sin nombre"

        if evidence_type == "civil_registry" or classification == "registro_civil_escaneado":
            return "registro civil del menor"
        if evidence_type == "identity_document" or classification == "documento_identidad_escaneado":
            return "documento de identidad de la parte demandante"
        if evidence_type == "respondent_reference":
            return "soporte de individualizacion de la parte demandada"
        if evidence_type == "expense_support" or classification == "soporte_gasto_escaneado":
            return "soportes de gasto del menor"
        if evidence_type == "income_support":
            return "soportes de ingresos de la parte obligada"
        if evidence_type == "chat_capture" or classification in {"captura_chat_whatsapp", "captura_chat_mensajeria"}:
            return "capturas conversacionales"
        if evidence_type in {"audio_case_narration", "audio_whatsapp"}:
            return "audio y transcripcion relacionada con los hechos"
        if description:
            return description
        return file_name

    def _resolve_reference_subject(self, detail: CaseDetailResponse) -> str:
        if detail.goal == CaseGoal.PROVISIONAL_MEASURE:
            return "SOLICITUD DE MEDIDA PROVISIONAL DE ALIMENTOS"
        return "DEMANDA JUDICIAL DE ALIMENTOS"

    def _infer_filing_city(self, detail: CaseDetailResponse) -> str:
        for party in (detail.caregiver_data, detail.child_data, detail.respondent_data):
            if party and party.address:
                city = party.address.split(",", maxsplit=1)[0].strip()
                if city:
                    return city
        return "CIUDAD POR DEFINIR EN REVISION"

    def _party_name(self, party: CasePartyIdentity | None, fallback: str) -> str:
        if party and party.full_name:
            return party.full_name
        return fallback

    def _party_location(self, party: CasePartyIdentity | None, fallback: str) -> str:
        if party and party.address:
            return party.address
        return fallback

    def _build_identification_clause(self, party: CasePartyIdentity | None) -> str:
        if party and party.document_type and party.document_number:
            return f"identificado(a) con {self._format_document_label(party.document_type)} No. {party.document_number}"
        if party and party.document_number:
            return f"identificado(a) con documento No. {party.document_number}"
        return "identificado(a) con documento por completar en revision final"

    def _build_signature_identifier(self, party: CasePartyIdentity | None) -> str:
        if party and party.document_type and party.document_number:
            return f"{self._format_document_short_label(party.document_type)} No. {party.document_number}"
        if party and party.document_number:
            return f"Identificacion No. {party.document_number}"
        return "Identificacion por completar"

    def _build_notification_contact(self, party: CasePartyIdentity | None) -> str:
        if party is None:
            return "informacion pendiente por completar en revision final"

        parts: list[str] = []
        if party.address:
            parts.append(party.address)
        if party.contact_email:
            parts.append(party.contact_email)
        if party.contact_phone:
            parts.append(party.contact_phone)
        if not parts:
            return "informacion pendiente por completar en revision final"
        return ", ".join(parts)

    def _join_missing_items(self, checklist: CaseChecklistEvaluationResponse) -> str:
        items = checklist.missing_critical + [
            item for item in checklist.missing_recommended if item not in checklist.missing_critical
        ]
        if not items:
            return "la informacion faltante del expediente"
        return ", ".join(items)

    def _find_first_annex(self, evidence: list[Any], matcher) -> int | None:
        for index, item in enumerate(evidence, start=1):
            if matcher(item):
                return index
        return None

    def _is_documentary_evidence(self, item: Any) -> bool:
        return any(
            matcher(item)
            for matcher in (
                self._is_civil_registry_evidence,
                self._is_identity_evidence,
                self._is_respondent_reference_evidence,
                self._is_generic_document_evidence,
            )
        )

    def _is_financial_evidence(self, item: Any) -> bool:
        evidence_type = self._value_of(item.get("evidence_type"))
        classification = self._value_of((item.get("metadata") or {}).get("classification_label"))
        return evidence_type in {"expense_support", "income_support"} or classification == "soporte_gasto_escaneado"

    def _is_chat_evidence(self, item: Any) -> bool:
        evidence_type = self._value_of(item.get("evidence_type"))
        classification = self._value_of((item.get("metadata") or {}).get("classification_label"))
        return evidence_type == "chat_capture" or classification in {"captura_chat_whatsapp", "captura_chat_mensajeria"}

    def _is_audio_evidence(self, item: Any) -> bool:
        return self._value_of(item.get("evidence_type")) in {"audio_case_narration", "audio_whatsapp"}

    def _is_civil_registry_evidence(self, item: Any) -> bool:
        evidence_type = self._value_of(item.get("evidence_type"))
        classification = self._value_of((item.get("metadata") or {}).get("classification_label"))
        return evidence_type == "civil_registry" or classification == "registro_civil_escaneado"

    def _is_identity_evidence(self, item: Any) -> bool:
        evidence_type = self._value_of(item.get("evidence_type"))
        classification = self._value_of((item.get("metadata") or {}).get("classification_label"))
        return evidence_type == "identity_document" or classification == "documento_identidad_escaneado"

    def _is_respondent_reference_evidence(self, item: Any) -> bool:
        return self._value_of(item.get("evidence_type")) == "respondent_reference"

    def _is_generic_document_evidence(self, item: Any) -> bool:
        return self._value_of(item.get("evidence_type")) in {"pdf_document", "image_document"}

    @staticmethod
    def _format_document_label(document_type: Any) -> str:
        labels = {
            "registro_civil": "registro civil",
            "tarjeta_identidad": "tarjeta de identidad",
            "cedula_ciudadania": "cedula de ciudadania",
            "cedula_extranjeria": "cedula de extranjeria",
            "pasaporte": "pasaporte",
            "otro": "documento",
        }
        return labels.get(getattr(document_type, "value", document_type), "documento")

    @staticmethod
    def _format_document_short_label(document_type: Any) -> str:
        labels = {
            "registro_civil": "Registro Civil",
            "tarjeta_identidad": "T.I.",
            "cedula_ciudadania": "C.C.",
            "cedula_extranjeria": "C.E.",
            "pasaporte": "Pasaporte",
            "otro": "Documento",
        }
        return labels.get(getattr(document_type, "value", document_type), "Documento")

    @staticmethod
    def _value_of(value: Any) -> str:
        if hasattr(value, "value"):
            return str(value.value)
        if value is None:
            return ""
        return str(value)