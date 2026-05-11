FastAPI Routes vigentes – Pasofirme

Base URL
- `http://localhost:8000`

Alcance
Este documento define únicamente las rutas HTTP implementadas hoy para knowledge base y expediente inicial.

1. GET /health
Descripción:
- healthcheck básico del servicio backend

Response:
{
  "status": "ok"
}

2. POST /search-kb
Descripción:
- busca fragmentos jurídicos relevantes en el knowledge base

Request:
{
  "query": "texto",
  "top_k": 5,
  "document_type": "ley_especial",
  "stage": "pre_demanda",
  "required_for": "demanda",
  "authority": "CONGRESO_REPUBLICA"
}

Response:
[
  {
    "source": "string",
    "chunk": "texto",
    "score": 0.0,
    "metadata": {
      "source_url": "string",
      "source_title": "string",
      "document_type": "string",
      "requirement_code": "string",
      "required_for": "string",
      "stage": "string",
      "authority": "string",
      "jurisdiction": "string"
    }
  }
]

3. POST /cite-kb
Descripción:
- transforma resultados jurídicos en citas estructuradas

Request:
igual a `POST /search-kb`

Response:
[
  {
    "quote": "fragmento normativo",
    "source_title": "Ley 2220 de 2022",
    "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
    "document_type": "ley_especial",
    "authority": "CONGRESO_REPUBLICA",
    "jurisdiction": "CO",
    "score": 0.95,
    "required_for": "demanda",
    "stage": "pre_demanda"
  }
]

4. POST /kb/sources
Descripción:
- registra o actualiza una fuente curada del knowledge base

Request:
{
  "source_url": "https://www.icbf.gov.co/cargues/avance/index.html",
  "source_title": "Ley 2220 de 2022",
  "authority": "CONGRESO_REPUBLICA",
  "document_type": "ley_especial",
  "metadata": {
    "jurisdiction": "CO",
    "filing_authority": "MINJUSTICIA",
    "validation_basis": ["ley"]
  }
}

Response:
{
  "source_id": "uuid",
  "ingestion_status": "pending"
}

5. POST /kb/sources/{source_id}/ingest
Descripción:
- agenda la ingestión de una fuente existente

Response:
{
  "source_id": "uuid",
  "status": "processing"
}

6. POST /kb/refresh
Descripción:
- agenda refresh incremental sobre fuentes activas

Request:
{
  "authority": "ICBF",
  "limit": 50,
  "active_only": true
}

Response:
{
  "scheduled": 12,
  "processed": 0,
  "skipped": 0,
  "failed": 0
}

7. GET /kb/local-corpus
Descripción:
- expone el manifiesto operativo del corpus local `KB/` para la app local

Response:
[
  {
    "file_name": "Ley_2220_de_2022.pdf",
    "source_url": "kb://local/ley-2220-2022",
    "source_title": "Ley 2220 de 2022",
    "authority": "CONGRESO_REPUBLICA",
    "document_type": "ley_especial",
    "uso_expediente": "soporte_procedimental",
    "priority_level": "alta",
    "normative_weight": "alta",
    "validation_basis": ["ley"],
    "publisher_name": null,
    "co_authorities": [],
    "topic_tags": ["conciliacion", "familia", "alimentos"]
  }
]

8. POST /kb/import-local
Descripción:
- importa PDFs del corpus local `KB/` hacia `kb_sources` y `kb_chunks`

Request:
{
  "directory": "KB/",
  "files": ["Ley_2220_de_2022.pdf"],
  "reindex_existing": false,
  "authority_filter": "CONGRESO_REPUBLICA",
  "document_type_filter": "ley_especial"
}

Response:
{
  "scheduled": 1,
  "processed": 1,
  "skipped": 0,
  "failed": 0
}

9. GET /kb/sources
Descripción:
- lista fuentes registradas

10. GET /kb/sources/{source_id}
Descripción:
- recupera una fuente por id

11. POST /kb/sources/{source_id}/reindex
Descripción:
- fuerza rechunking e indexación de una fuente ya normalizada

Response:
{
  "chunk_count": 12
}

12. DELETE /kb/sources/{source_id}
Descripción:
- desactiva una fuente para excluirla de refresh futuros

13. GET /cases?q=&status=&limit=
Descripción:
- lista casos persistidos para la vista de consulta
- soporta búsqueda por número de control o texto del relato
- soporta filtro por estado operativo

Response:
{
  "items": [
    {
      "case_id": "uuid",
      "control_number": "PF-000001",
      "claimant_role": "madre_cuidadora",
      "goal": "judicial_demand",
      "status": "draft",
      "narrative_preview": "El padre dejó de aportar hace varios meses...",
      "evidence_count": 2,
      "created_at": "2026-03-21T00:00:00",
      "updated_at": "2026-03-21T00:00:00"
    }
  ],
  "total": 1
}

14. POST /cases
Descripción:
- abre un caso persistente para expediente judicial por alimentos

Request:
{
  "claimant_role": "madre_cuidadora",
  "narrative_text": "El padre dejó de aportar hace ocho meses...",
  "goal": "judicial_demand"
}

Response:
{
  "case_id": "uuid",
  "control_number": "PF-000001",
  "status": "draft",
  "next_step": "upload_initial_evidence"
}

15. GET /cases/{case_id}
Descripción:
- recupera el estado resumido del caso y del expediente en preparación
- incluye `last_checklist_trace` y `last_dossier_trace` cuando ya existen corridas persistidas del orquestador

16. POST /cases/{case_id}/intake
Descripción:
- actualiza el intake estructurado del caso
- `child_data` y `caregiver_data` pueden llegar por este endpoint, pero la regla vigente del producto es derivarlos preferentemente desde documentos cargados en `/cases/{case_id}/evidence`
- `respondent_data` sigue siendo la vía manual principal para individualizar al demandado cuando no existe soporte documental suficiente

Request:
{
  "child_data": {
    "full_name": "Juan David R.",
    "document_type": "registro_civil",
    "document_number": "NUIP-12345"
  },
  "caregiver_data": {
    "full_name": "María Rodríguez",
    "document_type": "cedula_ciudadania",
    "document_number": "1030...",
    "relationship_to_child": "madre"
  },
  "respondent_data": {
    "full_name": "Carlos Pérez",
    "document_type": "cedula_ciudadania",
    "document_number": "7999..."
  },
  "child_summary": "...",
  "caregiver_summary": "...",
  "respondent_summary": "...",
  "claim_summary": "..."
}

17. POST /cases/{case_id}/evidence
Descripción:
- registra evidencia del caso, incluyendo audio, imagen, PDF o texto
- cuando el audio llega en Opus/Ogg o formato no MP3, genera y persiste una copia normalizada en MP3 sin perder el binario original
- cuando la evidencia es imagen o captura de chat, aplica OCR y clasificacion automatica para enriquecer la tabla de anexos
- si el OCR de imagen o el fallback OCR de PDF no recuperan texto con señal minima util, el endpoint rechaza la carga con `422` y un mensaje visible para usuario del tipo `Documento invalido por calidad`
- cuando la evidencia es `chat_capture`, tambien intenta estructurar interlocutores, fechas, horas, mensajes clave y promesas de pago para reutilizarlos en la UI y en el expediente Word
- `identity_document` se usa para la identificación de quien solicita; `respondent_reference` es un soporte opcional para individualizar o ubicar a la parte obligada cuando no existe su documento formal
- cuando la evidencia es `civil_registry`, el backend intenta derivar nombre e identificación mínima del menor y consolidarlos en `child_data`
- cuando la evidencia es `identity_document`, el backend intenta derivar nombre e identificación mínima de quien solicita y consolidarlos en `caregiver_data`
- la respuesta incluye `workflow_trace` con la corrida del orquestador para lookup del caso, ingestión de evidencia y proyección de datos del caso

Request:
{
  "evidence_type": "audio_case_narration",
  "file_name": "audio_01.ogg",
  "mime_type": "audio/ogg",
  "description": "Audio donde el padre reconoce que no va a consignar"
}

18. POST /cases/{case_id}/checklist/evaluate
Descripción:
- valida la suficiencia del expediente usando reglas y KB jurídico
- la respuesta incluye `workflow_trace` y el caso persiste `last_checklist_trace` para consulta posterior en UI o API

Response:
{
  "ready_for_draft": false,
  "missing_critical": ["registro_civil_menor"],
  "missing_recommended": ["soportes_gastos_menor"],
  "warnings": ["No hay evidencia clara de capacidad economica del obligado"],
  "next_step": "upload_missing_evidence",
  "workflow_trace": {
    "workflow": "case_checklist_evaluation",
    "orchestrator": "case_workflow_orchestrator"
  }
}

19. GET /cases/{case_id}/evidence
Descripción:
- lista anexos del expediente con OCR, clasificacion, texto util y rutas de descarga individual para auditoria en UI
- cada anexo puede incluir `workflow_trace` cuando fue procesado por la capa actual del orquestador

20. GET /cases/{case_id}/evidence/{evidence_id}/download?variant=original|normalized
Descripción:
- descarga un anexo individual en su binario original o en su version normalizada cuando exista

21. POST /cases/{case_id}/dossier/generate
Descripción:
- compone la estructura profesional del expediente judicial por alimentos usando el caso persistido, la evidencia cargada, las transcripciones y las citas juridicas recuperadas
- incluye anexos y tabla de evidencias numerada automaticamente para la version Word
- la plantilla se aproxima a una demanda colombiana real con apartados de partes, competencia, hechos, pretensiones, fundamentos, pruebas, anexos, juramento y firma
- el relato de hechos y algunas pretensiones ya incorporan referencias cruzadas tipo `Anexo N` cuando existen chats, soportes de gasto u otros anexos relevantes
- la respuesta incluye `workflow_trace` y el caso persiste `last_dossier_trace` para consulta posterior en UI o API

Response:
{
  "case_id": "uuid",
  "control_number": "PF-000001",
  "status": "draft",
  "file_name": "expediente_PF-000001.docx",
  "evidence_count": 3,
  "annex_count": 3,
  "citations_count": 4,
  "download_path": "/cases/uuid/dossier/download",
  "workflow_trace": {
    "workflow": "case_dossier_generation",
    "orchestrator": "case_workflow_orchestrator"
  },
  "sections": [
    {
      "title": "1. Identificacion del expediente",
      "content": "Numero de control interno: PF-000001"
    }
  ]
}

22. GET /cases/{case_id}/dossier/download
Descripción:
- descarga el expediente profesional en formato Word `.docx`

Response:
- archivo `application/vnd.openxmlformats-officedocument.wordprocessingml.document`
