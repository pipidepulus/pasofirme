Especificación Operativa Vigente – Pasofirme

1. Propósito
Este archivo define la operación vigente del repositorio.

2. Slice vigente
El slice vigente combina:
- knowledge base legal
- intake persistente mínimo del expediente
- evidencia inicial con OCR o transcripción cuando aplica
- checklist básico de suficiencia
- expediente Word inicial descargable

3. Runtime vigente
backend:
  framework: fastapi
  entrypoint: backend/src/main.py
  worker_framework: dramatiq
  case_orchestration_mode: deterministic_in_process_agents
  case_trace_persistence: minimized_jsonb_metadata

frontend:
  framework: nextjs
  entrypoint: frontend/app

4. Estructura del repositorio
repository:
  root_dirs:
    - backend
    - frontend
    - docs
  persistence_contract: DB_SCHEMA.sql

5. Base de datos vigente
database:
  provider: postgresql
  extension:
    - uuid-ossp
    - vector
  primary_tables:
    - kb_sources
    - kb_chunks
    - cases
    - case_evidence
  legacy_tables:
    - manutencion_embeddings

6. Knowledge base vigente
knowledge_base:
  provider: pgvector
  connection_string: ${DATABASE_URL}
  source_table: kb_sources
  chunk_table: kb_chunks
  legacy_table: manutencion_embeddings
  embedding_model: text-embedding-3-large
  dimensions: 3072
  vector_indexing:
    runtime_mode: exact_scan
    rule:
      - no usar ivfflat con 3072 dimensiones en PostgreSQL local
      - definir una estrategia de indexacion compatible antes de introducir ANN en este slice
  corpus:
    local_seed_directory: KB/
    manifest_file: ./docs/KB_CORPUS.md
    remote_curated_sources:
      - https://www.icbf.gov.co/cargues/avance/
      - https://www.icbf.gov.co/portafolio-de-servicios-icbf
  chunking:
    strategy: paragraph_grouping
    target_size: 1200
  ingestion:
    implemented_mode: curated_remote_whitelist
    approved_corpus_modes:
      - local_seed_pdfs
      - curated_remote_whitelist
    allowed_domains:
      - icbf.gov.co
    source_allowlist:
      - https://www.icbf.gov.co/cargues/avance/
      - https://www.icbf.gov.co/portafolio-de-servicios-icbf
    allowed_content_types:
      - text/html
      - application/pdf
    hash_strategy: content_hash
  rules:
    - el corpus aprobado del knowledge base incluye los PDFs locales de `KB/`
    - la clasificación jurídica detallada del corpus local se mantiene en `KB_CORPUS.md`
    - la ingestión web implementada hoy cubre únicamente fuentes remotas curadas
    - la importación formal del corpus local a tablas activas está implementada como parte del slice KB
    - `authority` debe representar la autoridad emisora o fuente jurídica principal de validación del documento
    - las leyes, códigos y constitución son la base primaria de validación jurídica del knowledge base
    - el ICBF actúa como soporte normativo secundario cuando aparezca como concepto o editor institucional relevante
  operational_metadata_contract:
    authority_column:
      semantics: autoridad emisora o fuente jurídica principal de validación del documento
      approved_values:
        - ESTADO_COLOMBIANO
        - CONGRESO_REPUBLICA
        - ICBF
        - MINJUSTICIA
        - MINJUSTICIA_PNUD
        - CONSEJO_SUPERIOR_JUDICATURA
        - SUPER_SUBSIDIO_FAMILIAR
        - MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO
        - AUTOR_DOCTRINAL_NO_OFICIAL
    co_authorities_metadata:
      semantics: coautoría, editor institucional o autoridad secundaria relevante del documento
      approved_values:
        - ESTADO_COLOMBIANO
        - CONGRESO_REPUBLICA
        - ICBF
        - MINJUSTICIA
        - MINJUSTICIA_PNUD
        - CONSEJO_SUPERIOR_JUDICATURA
        - SUPER_SUBSIDIO_FAMILIAR
        - MATERIAL_INSTITUCIONAL_NO_IDENTIFICADO
        - AUTOR_DOCTRINAL_NO_OFICIAL
    document_type_column:
      approved_values:
        - constitucion
        - codigo_sustantivo
        - codigo_especial
        - ley_procesal
        - ley_especial
        - ley_modificatoria
        - concepto_juridico
        - lineamiento_tecnico
        - cartilla_institucional
        - guia_pedagogica
        - modulo_formacion_judicial
        - documento_comparativo
        - circular_administrativa
    metadata_required_keys_next_adjustment:
      - source_origin
      - source_path
      - publisher_name
      - co_authorities
      - uso_expediente
      - priority_level
      - normative_weight
      - validation_basis
      - topic_tags
    uso_expediente_values:
      - fundamento_principal
      - soporte_procedimental
      - guia_operativa
      - apoyo_contextual
  local_corpus_import:
    name: importacion_formal_corpus_local_kb
    status: implemented
    guarantees:
      - importa `KB/` a `kb_sources`
      - genera `kb://local/<slug>` como `source_url` canónica
      - mapea clasificación documental a columnas y metadata homogénea
      - indexa chunks con `uso_expediente` y prioridad de recuperación
      - preserva `authority` según la fuente jurídica principal de cada documento

7. Modelos y herramientas vigentes
models:
  embeddings:
    provider: openai
    model: text-embedding-3-large
  transcription:
    provider: openai
    model: gpt-4o-mini-transcribe
  extraction:
    html: beautifulsoup+lxml
    pdf_native: pypdf
    pdf_ocr_fallback: pytesseract+pypdfium2
  audio_normalization:
    tool: ffmpeg
  word_export:
    tool: python-docx

8. Política de generación
El runtime vigente no usa un LLM para redactar libremente el expediente completo.
El dossier actual se compone con estructura determinista, evidencia persistida y citas recuperadas del KB.
La presentación del Word debe alinearse con la referencia canónica de estilo judicial definida en `docs/formato.html`.

9. Autenticación vigente
authentication:
  runtime_status: not_integrated
  rule:
    - no existe un proveedor de autenticación integrado en el runtime actual

10. Cola y workers vigentes
queues:
  active:
    - kb.ingest
    - kb.refresh
  http_runtime_tasks:
    - case.evidence.upload_and_analyze
    - case.checklist.evaluate
    - case.dossier.generate

11. Entorno
environment:
  local_sources:
    - .env
  required_variables:
    - DATABASE_URL
  optional_variables:
    - TEST_DATABASE_URL
    - REDIS_URL
    - OPENAI_API_KEY
    - OPENAI_EMBEDDING_MODEL
    - OPENAI_TRANSCRIPTION_MODEL

12. Restricción operativa
Ninguna capacidad fuera del slice vigente debe aparecer como integrada en runtime.
