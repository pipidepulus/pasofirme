Arquitectura de Implementación Vigente – Pasofirme

1. Propósito
Este documento describe la arquitectura real permitida por la spec vigente.

2. Arquitectura vigente

2.1. Backend
- `backend/src/main.py`
- `backend/src/api/routers/cases.py`
- `backend/src/api/routers/kb.py`
- `backend/src/agents/base.py`
- `backend/src/agents/evidence_intake_agent.py`
- `backend/src/agents/case_data_projection_agent.py`
- `backend/src/agents/checklist_agent.py`
- `backend/src/agents/dossier_agent.py`
- `backend/src/core/config.py`
- `backend/src/core/database.py`
- `backend/src/core/queue.py`
- `backend/src/orchestrator/case_workflow_orchestrator.py`
- `backend/src/repositories/case_repository.py`
- `backend/src/repositories/case_evidence_repository.py`
- `backend/src/repositories/kb_repository.py`
- `backend/src/repositories/kb_source_repository.py`
- `backend/src/services/audio_transcription_service.py`
- `backend/src/services/case_service.py`
- `backend/src/services/embedding_service.py`
- `backend/src/services/evidence_analysis_service.py`
- `backend/src/services/evidence_moderation_service.py`
- `backend/src/services/metadata_sanitization_service.py`
- `backend/src/services/narrative_moderation_service.py`
- `backend/src/services/expediente_checklist_service.py`
- `backend/src/services/content_extraction_service.py`
- `backend/src/services/kb_service.py`
- `backend/src/services/kb_ingestion_service.py`
- `backend/src/workers/kb_ingestion_worker.py`
- `backend/src/workers/kb_refresh_worker.py`

2.2. Frontend
- `frontend/app/layout.tsx`
- `frontend/app/page.tsx`
- `frontend/app/casos/page.tsx`
- `frontend/app/casos/[id]/page.tsx`
- `frontend/app/casos/nuevo/[step]/page.tsx`
- `frontend/app/ayuda/page.tsx`
- `frontend/app/shared/app-shell.tsx`
- `frontend/app/shared/case-flow-client.tsx`

3. Responsabilidades vigentes

3.1. Router KB
- expone búsqueda, citación, registro de fuentes, refresh y reindexación

3.2. KbIngestionService
- valida allowlist
- descarga fuentes
- normaliza contenido
- actualiza hash y texto normalizado

3.2.1. Estado del corpus local
- el corpus PDF en `KB/` es parte del material jurídico aprobado del repositorio
- la importación explícita del corpus local ya forma parte del slice KB implementado
- las fuentes locales genéricas pueden persistirse sin `stage` o `required_for`; cuando el retrieval reciba esos filtros debe seguir considerando dichas fuentes como material jurídico reusable y no autoexcluirlas
- el metadata del corpus local ya soporta `jurisprudence_preference` y `precedent_level` para distinguir precedentes judiciales reales de soporte doctrinal o administrativo cuando se incorporen providencias al corpus

3.3. KbService
- chunking
- embeddings
- búsqueda y citación
- reranking jurídico con preferencia explícita por precedentes judiciales cuando existan en metadata
- compactación de citas en `cite_kb` para recortar encabezados ruidosos, URLs y extractos poco litigables antes de devolver la cita

3.4. Workers KB
- ingestión asíncrona
- refresh incremental

3.5. Case Router
- listado de casos persistidos para consulta operativa
- apertura de caso
- actualización básica de intake
- carga inicial de evidencia
- evaluación de checklist del expediente
- moderación narrativa en contexto de relato de usuario para no bloquear lenguaje fuerte que describa hechos del caso

3.6. Evidence Analysis
- extracción de texto cuando aplica
- transcripción de audio como primera capacidad multimodal
- evaluación de moderación en contexto de evidencia para no bloquear OCR, transcripciones o chats por lenguaje soez cuando forman parte probatoria del caso
- sanitización de `metadata` para evitar duplicar OCR, transcripciones o contenido literal innecesario en capas derivadas

3.7. Agents del expediente
- `EvidenceIntakeAgent` encapsula el pipeline interno de análisis, sanitización y persistencia de evidencia
- `CaseDataProjectionAgent` consolida datos derivados de documentos hacia `child_data` y `caregiver_data` del caso
- `ChecklistAgent` encapsula la evaluación de suficiencia del expediente
- `DossierAgent` encapsula la generación y descarga del `.docx`

3.8. Orquestación del expediente
- `CaseWorkflowOrchestrator` compone los agentes del expediente dentro del runtime actual
- la orquestación inicial es determinista y en proceso; no usa multiagente autónomo ni herramientas externas
- las rutas de evidencia, checklist y dossier dependen de esta capa para coordinar pasos internos sin cambiar el contrato HTTP
- la capa ya emite trazas minimizadas de workflow y las persiste en `case_evidence.metadata` o `cases.metadata` según corresponda

3.9. Expediente Checklist
- validación mínima de faltantes críticos y recomendados

3.10. Frontend de casos
- shell con navegación lateral estable para iniciar caso, consultar caso y ayuda
- flujo secuencial real con un paso por pantalla en `/casos/nuevo/[step]`
- listado de casos separado del wizard
- detalle de caso separado de la home
- la UI ya expone la trazabilidad del orquestador en resultado del wizard, detalle de caso y detalle de anexo

4. Regla arquitectónica
- Solo deben describirse aquí módulos existentes en el repositorio y sostenidos por el runtime actual.
- La arquitectura del siguiente slice aprobado se documenta fuera de esta capa, en `FLOWS.md` u otros documentos explícitos de roadmap.
