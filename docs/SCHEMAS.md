Esquemas JSON vigentes – Pasofirme

1. Alcance
Este archivo contiene:
- contratos vigentes del slice de knowledge base
- contratos aprobados para el siguiente ajuste inmediato del slice KB

1.1. Enumeraciones operativas aprobadas para KB

`authority`
- `ESTADO_COLOMBIANO`
- `CONGRESO_REPUBLICA`
- `ICBF`
- `MINJUSTICIA`
- `MINJUSTICIA_PNUD`
- `CONSEJO_SUPERIOR_JUDICATURA`
- `SUPER_SUBSIDIO_FAMILIAR`
- `MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO`
- `AUTOR_DOCTRINAL_NO_OFICIAL`

`metadata.co_authorities`
- `ESTADO_COLOMBIANO`
- `CONGRESO_REPUBLICA`
- `ICBF`
- `MINJUSTICIA`
- `MINJUSTICIA_PNUD`
- `CONSEJO_SUPERIOR_JUDICATURA`
- `SUPER_SUBSIDIO_FAMILIAR`
- `MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO`
- `AUTOR_DOCTRINAL_NO_OFICIAL`

`document_type`
- `constitucion`
- `codigo_sustantivo`
- `codigo_especial`
- `ley_procesal`
- `ley_especial`
- `ley_modificatoria`
- `concepto_juridico`
- `lineamiento_tecnico`
- `cartilla_institucional`
- `guia_pedagogica`
- `modulo_formacion_judicial`
- `documento_comparativo`
- `circular_administrativa`

`uso_expediente`
- `fundamento_principal`
- `soporte_procedimental`
- `guia_operativa`
- `apoyo_contextual`

2. SearchKbRequest
{
  "type": "object",
  "properties": {
    "query": { "type": "string", "minLength": 1 },
    "top_k": { "type": "integer", "minimum": 1, "maximum": 20 },
    "document_type": { "type": ["string", "null"] },
    "stage": { "type": ["string", "null"] },
    "required_for": { "type": ["string", "null"] },
    "authority": { "type": ["string", "null"] }
  },
  "required": ["query", "top_k"],
  "additionalProperties": false
}

3. SearchKbResult
{
  "type": "object",
  "properties": {
    "source": { "type": "string" },
    "chunk": { "type": "string" },
    "score": { "type": "number" },
    "metadata": {
      "type": "object",
      "properties": {
        "source_url": { "type": "string" },
        "source_title": { "type": "string" },
        "document_type": { "type": "string" },
        "requirement_code": { "type": ["string", "null"] },
        "required_for": { "type": ["string", "null"] },
        "stage": { "type": ["string", "null"] },
        "authority": { "type": "string" },
        "jurisdiction": { "type": "string" }
      },
      "required": ["source_url", "source_title", "document_type", "authority", "jurisdiction"],
      "additionalProperties": true
    }
  },
  "required": ["source", "chunk", "score", "metadata"],
  "additionalProperties": false
}

4. CiteKbRequest
{
  "type": "object",
  "properties": {
    "query": { "type": "string", "minLength": 1 },
    "top_k": { "type": "integer", "minimum": 1, "maximum": 20 },
    "document_type": { "type": ["string", "null"] },
    "stage": { "type": ["string", "null"] },
    "required_for": { "type": ["string", "null"] },
    "authority": { "type": ["string", "null"] }
  },
  "required": ["query", "top_k"],
  "additionalProperties": false
}

5. KbCitation
{
  "type": "object",
  "properties": {
    "quote": { "type": "string" },
    "source_title": { "type": "string" },
    "source_url": { "type": "string" },
    "document_type": { "type": "string" },
    "authority": { "type": "string" },
    "jurisdiction": { "type": "string" },
    "score": { "type": "number" },
    "required_for": { "type": ["string", "null"] },
    "stage": { "type": ["string", "null"] }
  },
  "required": ["quote", "source_title", "source_url", "document_type", "authority", "jurisdiction", "score"],
  "additionalProperties": false
}

6. RegisterKbSourceRequest
{
  "type": "object",
  "properties": {
    "source_url": { "type": "string", "format": "uri" },
    "source_title": { "type": "string" },
    "authority": { "type": "string" },
    "document_type": { "type": "string" },
    "metadata": {
      "type": "object",
      "properties": {
        "jurisdiction": { "type": "string" },
        "filing_authority": { "type": ["string", "null"] },
        "stage": { "type": ["string", "null"] },
        "required_for": { "type": ["string", "null"] },
        "co_authorities": { "type": "array", "items": { "type": "string" } },
        "validation_basis": { "type": "array", "items": { "type": "string" } }
      },
      "required": ["jurisdiction"],
      "additionalProperties": true
    }
  },
  "required": ["source_url", "source_title", "authority", "document_type", "metadata"],
  "additionalProperties": false
}

7. RegisterKbSourceResponse
{
  "type": "object",
  "properties": {
    "source_id": { "type": "string", "format": "uuid" },
    "ingestion_status": {
      "type": "string",
      "enum": ["pending", "processing", "processed", "failed", "skipped", "manual_review"]
    }
  },
  "required": ["source_id", "ingestion_status"],
  "additionalProperties": false
}

8. IngestKbSourceResponse
{
  "type": "object",
  "properties": {
    "source_id": { "type": "string", "format": "uuid" },
    "status": {
      "type": "string",
      "enum": ["pending", "processing", "processed", "failed", "skipped", "manual_review"]
    }
  },
  "required": ["source_id", "status"],
  "additionalProperties": false
}

9. RefreshKbSourcesRequest
{
  "type": "object",
  "properties": {
    "authority": { "type": "string" },
    "limit": { "type": "integer", "minimum": 1, "maximum": 200 },
    "active_only": { "type": "boolean" }
  },
  "required": ["authority", "limit", "active_only"],
  "additionalProperties": false
}

10. RefreshKbSourcesResponse
{
  "type": "object",
  "properties": {
    "scheduled": { "type": "integer", "minimum": 0 },
    "processed": { "type": "integer", "minimum": 0 },
    "skipped": { "type": "integer", "minimum": 0 },
    "failed": { "type": "integer", "minimum": 0 }
  },
  "required": ["scheduled", "processed", "skipped", "failed"],
  "additionalProperties": false
}

11. KbSourceDetail
{
  "type": "object",
  "properties": {
    "id": { "type": "string", "format": "uuid" },
    "authority": { "type": "string" },
    "source_domain": { "type": "string" },
    "source_url": { "type": "string", "format": "uri" },
    "source_title": { "type": ["string", "null"] },
    "document_type": { "type": "string" },
    "jurisdiction": { "type": "string" },
    "filing_authority": { "type": ["string", "null"] },
    "effective_date": { "type": ["string", "null"], "format": "date" },
    "published_at": { "type": ["string", "null"] },
    "last_crawled_at": { "type": ["string", "null"] },
    "content_hash": { "type": ["string", "null"] },
    "ingestion_status": { "type": "string" },
    "active": { "type": "boolean" },
    "metadata": { "type": "object" }
  },
  "required": ["id", "authority", "source_domain", "source_url", "document_type", "jurisdiction", "ingestion_status", "active", "metadata"],
  "additionalProperties": false
}

12. KbSourceOperationalMetadata Schema
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "source_origin": { "type": "string", "enum": ["local_seed", "remote_curated", "legacy_migration"] },
    "source_path": { "type": ["string", "null"] },
    "publisher_name": { "type": ["string", "null"] },
    "co_authorities": { "type": "array", "items": { "type": "string" } },
    "uso_expediente": {
      "type": "string",
      "enum": ["fundamento_principal", "soporte_procedimental", "guia_operativa", "apoyo_contextual"]
    },
    "priority_level": { "type": "string", "enum": ["alta", "media", "baja"] },
    "normative_weight": { "type": "string", "enum": ["maxima", "alta", "media", "media_baja", "baja"] },
    "validation_basis": { "type": "array", "items": { "type": "string" } },
    "topic_tags": { "type": "array", "items": { "type": "string" } }
  },
  "required": ["source_origin", "uso_expediente", "priority_level", "normative_weight", "validation_basis"],
  "additionalProperties": true
}

13. ImportLocalKbCorpusRequest Schema
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "directory": { "type": "string", "const": "KB/" },
    "files": {
      "type": "array",
      "items": { "type": "string" },
      "minItems": 1
    },
    "reindex_existing": { "type": "boolean" },
    "authority_filter": { "type": ["string", "null"] },
    "document_type_filter": { "type": ["string", "null"] }
  },
  "required": ["directory", "files", "reindex_existing"],
  "additionalProperties": false
}

14. CaseListItemResponse
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "case_id": { "type": "string", "format": "uuid" },
    "control_number": { "type": "string" },
    "claimant_role": { "type": "string" },
    "goal": { "type": "string" },
    "status": { "type": "string" },
    "narrative_preview": { "type": "string" },
    "evidence_count": { "type": "integer", "minimum": 0 },
    "created_at": { "type": "string" },
    "updated_at": { "type": "string" }
  },
  "required": ["case_id", "control_number", "claimant_role", "goal", "status", "narrative_preview", "evidence_count", "created_at", "updated_at"],
  "additionalProperties": false
}

15. CaseListResponse
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "items": { "type": "array", "items": { "$ref": "#/definitions/CaseListItemResponse" } },
    "total": { "type": "integer", "minimum": 0 }
  },
  "required": ["items", "total"],
  "additionalProperties": false
}

14. ImportLocalKbCorpusResponse Schema
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "scheduled": { "type": "integer", "minimum": 0 },
    "processed": { "type": "integer", "minimum": 0 },
    "skipped": { "type": "integer", "minimum": 0 },
    "failed": { "type": "integer", "minimum": 0 }
  },
  "required": ["scheduled", "processed", "skipped", "failed"],
  "additionalProperties": false
}

15. CaseCreateRequest
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "claimant_role": { "type": "string", "enum": ["madre_cuidadora", "padre_cuidador", "familiar_cuidador"] },
    "narrative_text": { "type": "string", "minLength": 1 },
    "goal": { "type": "string", "enum": ["judicial_demand", "draft_review", "provisional_measure"] }
  },
  "required": ["claimant_role", "narrative_text", "goal"],
  "additionalProperties": false
}

16. CaseCreateResponse
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "case_id": { "type": "string", "format": "uuid" },
    "control_number": { "type": "string" },
    "status": { "type": "string", "enum": ["draft", "needs_evidence", "ready_for_review", "ready_for_filing", "filed", "closed"] },
    "next_step": { "type": "string" }
  },
  "required": ["case_id", "control_number", "status", "next_step"],
  "additionalProperties": false
}

17. CaseIntakeUpdateRequest
Estado: `implemented`

`child_data`, `caregiver_data` y `respondent_data` usan un objeto operativo común para identificación mínima de partes:

Regla operativa vigente:
- `child_data` y `caregiver_data` deben derivarse preferentemente de la carga documental (`civil_registry` e `identity_document`) y no de digitación libre en el wizard.
- `respondent_data` puede seguir entrando por intake manual porque muchas veces no existe documento formal del demandado en la fase inicial.
- Si la base local todavía no tiene columnas JSONB dedicadas, el runtime puede conservar estos campos en `metadata` como fallback compatible.

```json
{
  "full_name": "string|null",
  "document_type": "registro_civil|tarjeta_identidad|cedula_ciudadania|cedula_extranjeria|pasaporte|otro|null",
  "document_number": "string|null",
  "relationship_to_child": "string|null",
  "contact_phone": "string|null",
  "contact_email": "string|null",
  "address": "string|null",
  "notes": "string|null"
}
```

{
  "type": "object",
  "properties": {
    "narrative_text": { "type": ["string", "null"] },
    "child_data": { "type": ["object", "null"] },
    "caregiver_data": { "type": ["object", "null"] },
    "respondent_data": { "type": ["object", "null"] },
    "child_summary": { "type": ["string", "null"] },
    "caregiver_summary": { "type": ["string", "null"] },
    "respondent_summary": { "type": ["string", "null"] },
    "claim_summary": { "type": ["string", "null"] },
    "goal": { "type": ["string", "null"] }
  },
  "additionalProperties": false
}

18. CaseEvidenceCreateRequest
Estado: `implemented`

Regla operativa vigente:
- al subir `civil_registry`, el backend intenta extraer automáticamente identidad mínima del menor y consolidarla en `child_data`.
- al subir `identity_document`, el backend intenta extraer automáticamente identidad mínima de quien solicita y consolidarla en `caregiver_data`.
- `respondent_reference` no autocompleta la identidad del demandado como verdad documental; solo queda como soporte opcional de individualización, ubicación o capacidad económica.

{
  "type": "object",
  "properties": {
    "evidence_type": { "type": "string", "enum": ["civil_registry", "identity_document", "respondent_reference", "expense_support", "income_support", "pdf_document", "image_document", "audio_whatsapp", "audio_case_narration", "chat_capture", "free_text"] },
    "file_name": { "type": ["string", "null"] },
    "mime_type": { "type": ["string", "null"] },
    "description": { "type": ["string", "null"] }
  },
  "required": ["evidence_type"],
  "additionalProperties": false
}

18.1. CaseEvidenceResponse
Estado: `implemented`

`structured_chat`, cuando existe, resume capturas conversacionales con interlocutores, fechas, horas, mensajes clave y promesas de pago detectadas heurísticamente a partir del OCR o del texto disponible.

{
  "type": "object",
  "properties": {
    "evidence_id": { "type": "string", "format": "uuid" },
    "case_id": { "type": "string", "format": "uuid" },
    "evidence_type": { "type": "string" },
    "file_name": { "type": ["string", "null"] },
    "mime_type": { "type": ["string", "null"] },
    "description": { "type": ["string", "null"] },
    "normalized_file_name": { "type": ["string", "null"] },
    "normalized_mime_type": { "type": ["string", "null"] },
    "has_normalized_audio": { "type": "boolean" },
    "classification_label": { "type": ["string", "null"] },
    "classification_confidence": { "type": ["string", "null"] },
    "classification_rationale": { "type": ["string", "null"] },
    "annex_title": { "type": ["string", "null"] },
    "original_download_path": { "type": ["string", "null"] },
    "normalized_download_path": { "type": ["string", "null"] },
    "structured_chat": {
      "type": ["object", "null"],
      "properties": {
        "interlocutors": { "type": "array", "items": { "type": "string" } },
        "dates": { "type": "array", "items": { "type": "string" } },
        "times": { "type": "array", "items": { "type": "string" } },
        "key_messages": { "type": "array", "items": { "type": "string" } },
        "payment_promises": { "type": "array", "items": { "type": "string" } }
      },
      "required": ["interlocutors", "dates", "times", "key_messages", "payment_promises"],
      "additionalProperties": false
    },
    "extracted_text": { "type": ["string", "null"] },
    "transcription_text": { "type": ["string", "null"] },
    "created_at": { "type": "string", "format": "date-time" }
  },
  "required": [
    "evidence_id",
    "case_id",
    "evidence_type",
    "has_normalized_audio",
    "created_at"
  ],
  "additionalProperties": false
}

19. CaseChecklistEvaluationResponse
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "ready_for_draft": { "type": "boolean" },
    "missing_critical": { "type": "array", "items": { "type": "string" } },
    "missing_recommended": { "type": "array", "items": { "type": "string" } },
    "warnings": { "type": "array", "items": { "type": "string" } },
    "next_step": { "type": "string" }
  },
  "required": ["ready_for_draft", "missing_critical", "missing_recommended", "warnings", "next_step"],
  "additionalProperties": false
}

20. CaseDossierSection
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "title": { "type": "string" },
    "content": { "type": "string" }
  },
  "required": ["title", "content"],
  "additionalProperties": false
}

21. CaseDossierGenerateResponse
Estado: `implemented`

{
  "type": "object",
  "properties": {
    "case_id": { "type": "string", "format": "uuid" },
    "control_number": { "type": "string" },
    "status": { "type": "string", "enum": ["draft", "needs_evidence", "ready_for_review", "ready_for_filing", "filed", "closed"] },
    "file_name": { "type": "string" },
    "evidence_count": { "type": "integer", "minimum": 0 },
    "annex_count": { "type": "integer", "minimum": 0 },
    "citations_count": { "type": "integer", "minimum": 0 },
    "download_path": { "type": "string" },
    "sections": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "title": { "type": "string" },
          "content": { "type": "string" }
        },
        "required": ["title", "content"],
        "additionalProperties": false
      }
    }
  },
  "required": [
    "case_id",
    "control_number",
    "status",
    "file_name",
    "evidence_count",
    "annex_count",
    "citations_count",
    "download_path",
    "sections"
  ],
  "additionalProperties": false
}
