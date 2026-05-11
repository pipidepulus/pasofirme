Estrategia de Pruebas Vigente – Pasofirme

1. Alcance
La validación vigente cubre el slice de knowledge base y el slice inicial de expediente en sus contratos y persistencia crítica.

2. Pruebas vigentes

2.1. Backend unitario
- `embedding_service`
- `content_extraction_service`
- `kb_service`
- `kb_router`
- `migration_sql`
- `cases_router`
- `case_workflow_orchestrator`
- `dossier_generation_service`
- contratos de `workflow_trace` en evidencia, checklist y dossier

2.2. Integración
- ranking vectorial real con pgvector
- filtros SQL sobre `kb_chunks`
- ejecución real de la migración `0002_cases_and_case_evidence.sql` sobre PostgreSQL
- persistencia real de `cases` y `case_evidence` con borrado en cascada
- `GET /cases` sobre FastAPI con Postgres real
- `GET /cases/{id}/evidence` y descarga de anexos originales o normalizados sobre FastAPI con Postgres real
- `POST /cases/{id}/checklist/evaluate` con estado persistido real del caso
- caso positivo de checklist con transición real a `ready_for_review`
- `POST /cases/{id}/dossier/generate` y `GET /cases/{id}/dossier/download` sobre FastAPI con Postgres real
- dossier con citas KB no vacías sembrando `kb_sources` y `kb_chunks` en el esquema aislado
- dossier con diversidad explícita de citas usando múltiples fuentes KB sembradas en el esquema aislado
- `GET /cases/{id}` después de checklist y dossier para validar estado y conteo de evidencia
- escenario alterno con fuentes jurisprudenciales donde dos precedentes de alta corte deben priorizarse por encima de la Constitución

3. Qué debe verificarse
- búsqueda filtrada por `document_type`, `stage`, `required_for` y `authority`
- citación estructurada
- limpieza de HTML ICBF
- extracción de PDF y fallback OCR
- migración de `manutencion_embeddings` a `kb_sources` y `kb_chunks`
- creación de caso persistido con número de control
- inserción y lectura de evidencia asociada al caso
- `ON DELETE CASCADE` entre `cases` y `case_evidence`
- listado HTTP de anexos con rutas de descarga consistentes
- descarga HTTP de binarios original y normalizado
- transición de `cases.status` a `needs_evidence` o `ready_for_review` después del checklist
- generación de respuesta estructurada del expediente con conteo real de anexos
- presencia de trazas minimizadas del orquestador en respuestas de evidencia, checklist y dossier
- descarga `.docx` válida y legible desde el endpoint HTTP del expediente
- citas jurídicas no vacías cuando el esquema aislado incluye corpus KB vectorizado
- presencia de al menos dos fuentes jurídicas distintas dentro de `IV. FUNDAMENTOS DE DERECHO`
- orden estable de las dos primeras citas priorizadas dentro de `IV. FUNDAMENTOS DE DERECHO` y presencia de ambas en el `.docx` descargado
- no regresión para que `Código Civil Colombiano` no supere a la Constitución ni al Código de Infancia en este escenario de demanda
- cambio intencional de ranking cuando el seed favorece precedentes judiciales fuertes, sin sobreajustar el orden interno entre sentencias equivalentes
- reflejo consistente de `ready_for_review` y `evidence_count` en el detalle HTTP del caso

4. Qué no forma parte de la validación vigente
- legal reasoner
- calculator
- documents
- action planner
- memoria persistente completa
- Clerk

5. Regla de expansión
No se agrega un nuevo bloque de pruebas hasta que el slice asociado esté aprobado en la spec.
