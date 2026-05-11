Matriz de Trazabilidad – Pasofirme

Estados:
- `implemented`
- `approved`
- `planned`
- `legacy`

| Tema | Fuente principal | Estado real | Observación |
|---|---|---|---|
| Objetivo del producto | `AGENTS.md` | `approved` | El producto final es mayor que el slice vigente |
| Slice vigente KB + expediente inicial | `AGENTS.md` | `implemented` | Combina retrieval jurídico, intake persistente, evidencia, checklist y dossier inicial |
| Agentes y orquestación interna del expediente | `IMPLEMENTATION_ARCHITECTURE.md` | `implemented` | El backend ya compone evidencia, checklist y dossier mediante agentes internos y un orquestador determinista |
| Trazabilidad del orquestador en API y UI | `FASTAPI_ROUTES.md` | `implemented` | Las respuestas de evidencia, checklist y dossier ya exponen `workflow_trace`, y la UI la muestra en resultado, detalle de caso y detalle de anexo |
| Siguiente slice guiado del expediente | `FLOWS.md` | `approved` | Vive fuera de los contratos vigentes y define la expansión permitida |
| Engram de desarrollo | `ENGRAM_DEV_MEMORY.md` | `implemented` | Memoria del asistente implementada en repo y promovida a capa canónica |
| Memoria de aplicación | `APPLICATION_MEMORY.md` | `planned` | Capacidad futura de backend separada de Engram de desarrollo |
| Corpus local `KB/` | `SYSTEM_CONFIG.md` | `approved` | Material jurídico necesario ya presente en el repo |
| Clasificación jurídica del corpus local | `KB_CORPUS.md` | `implemented` | Gobernanza documental del corpus PDF local |
| Shape operativo de metadatos KB | `SYSTEM_CONFIG.md` | `approved` | Define `authority` como fuente jurídica principal, con leyes como validación primaria e ICBF como soporte secundario |
| Contratos JSON KB | `SCHEMAS.md` | `implemented` | Backend actualizado a la semántica corregida de `authority` y `validation_basis` |
| Rutas FastAPI KB | `FASTAPI_ROUTES.md` | `implemented` | Incluye búsqueda, refresh e importación local del corpus `KB/` |
| Frontend inicio y navegación lateral | `NEXT_ROUTES.md` | `implemented` | Home separada del wizard y del listado de casos |
| Frontend flujo del expediente | `NEXT_ROUTES.md` | `implemented` | Wizard real por pantallas en `/casos/nuevo/[step]` |
| Frontend consulta de casos | `NEXT_ROUTES.md` | `implemented` | Existe listado de casos y detalle básico |
| Base de datos KB | `DB_SCHEMA.sql` | `implemented` | Coincide con migración vigente |
| Base de datos de casos y evidencia | `DB_SCHEMA.sql` | `implemented` | Requiere migración propia para alinear despliegue con runtime actual |
| Tabla legacy `manutencion_embeddings` | `DB_SCHEMA.sql` | `legacy` | Compatibilidad durante transición |
| Ingestión remota ICBF | `SYSTEM_CONFIG.md` | `implemented` | Soporte vigente para allowlist remota |
| Importación formal de PDFs locales `KB/` | `SYSTEM_CONFIG.md` | `implemented` | Backend soporta carga e indexación del corpus local con autoridad jurídica real |
| Contratos del ajuste de importación local KB | `SCHEMAS.md` | `implemented` | Existen request/response y ruta de backend para importar `KB/` |
| Evidencias del caso | `AGENTS.md` | `implemented` | El backend persiste anexos, OCR, transcripción y descarga individual |
| Exportación Word | `AGENTS.md` | `implemented` | El backend genera y descarga un expediente `.docx` inicial |
| Arquitectura backend KB | `IMPLEMENTATION_ARCHITECTURE.md` | `implemented` | Refleja módulos existentes |
| Pruebas KB | `TESTS.md` | `implemented` | Existen unitarias e integración |
| Pruebas del slice de expediente | `TESTS.md` | `implemented` | Existen unitarias, rutas con stubs e integración HTTP real sobre Postgres |

Regla
Si un estado cambia, debe actualizarse esta matriz en el mismo cambio.
