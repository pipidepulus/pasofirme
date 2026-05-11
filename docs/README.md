Asistente de Manutención Familiar – Colombia

Propósito
Este repositorio define la especificación canónica de un sistema para preparar expedientes de demanda de manutención de menores en Colombia.

Objetivo del producto
El objetivo final del sistema es ayudar a construir expedientes completos, verificando requisitos legales, organizando soportes y generando salidas utilizables.

Estado actual del repositorio
El runtime ya cubre dos capas coordinadas:
- la fundación del knowledge base legal
- un primer slice persistente de expediente con caso, evidencia, checklist y dossier Word inicial

La capa KB cubre:
- registro de fuentes curadas
- ingestión de contenido público permitido
- normalización de HTML y PDF
- indexación vectorial en PostgreSQL + pgvector
- búsqueda semántica con filtros
- citación lista para reutilización posterior en el expediente

La capa inicial de expediente cubre:
- apertura de caso con número de control
- actualización básica del relato
- carga inicial de evidencia
- transcripción de audio como primera capacidad multimodal
- checklist básico de suficiencia del expediente
- generación y descarga inicial de expediente Word apoyado en evidencia y citas del KB

Corpus jurídico aprobado del knowledge base
- corpus local en `KB/` con PDFs normativos, doctrinales y operativos ya presentes en el repositorio
- fuentes web curadas, incluyendo ICBF, para refresh incremental cuando aplique

Regla del corpus
- el knowledge base no es únicamente ICBF
- ICBF es una fuente curada importante, pero no la única
- los PDFs locales de `KB/` forman parte del material necesario del knowledge base y no deben omitirse de la spec

Separación entre contrato vigente y roadmap
- El runtime vigente se describe solo en los documentos contractuales y operativos actuales.
- El siguiente slice aprobado se documenta en `FLOWS.md`.
- Las capacidades `planned` o de roadmap no deben leerse como runtime vigente.

Layout del repositorio
- `backend/` contiene la implementación Python de FastAPI, workers, migraciones y pruebas.
- `frontend/` contiene la aplicación web Next.js.
- `docs/` contiene la capa canónica de especificación.
- `DB_SCHEMA.sql` contiene el contrato de persistencia vigente.

Documentos canónicos
- `SPEC_DRIVEN_DEVELOPMENT.md` -> reglas de gobierno de la especificación
- `AGENTS.md` -> especificación funcional vigente del producto y del slice aprobado
- `FLOWS.md` -> workflow canónico del expediente judicial y del siguiente slice guiado
- `KB_CORPUS.md` -> inventario jurídico y clasificación canónica del corpus local del knowledge base
- `ENGRAM_DEV_MEMORY.md` -> protocolo canónico de memoria de desarrollo del asistente
- `APPLICATION_MEMORY.md` -> roadmap mínimo de memoria de aplicación futura del backend
- `SCHEMAS.md` -> contratos JSON vigentes
- `FASTAPI_ROUTES.md` -> contrato HTTP vigente
- `NEXT_ROUTES.md` -> contrato de frontend vigente
- `SYSTEM_CONFIG.md` -> configuración operativa vigente
- `IMPLEMENTATION_ARCHITECTURE.md` -> arquitectura vigente de backend y frontend
- `DEPLOYMENT.md` -> despliegue, entorno y ejecución de pruebas
- `TESTS.md` -> estrategia de validación vigente
- `TRACEABILITY_MATRIX.md` -> trazabilidad con estado real
- `MODEL_TASK_MATRIX.md` -> política vigente de modelos y herramientas
- `SECURITY.md` y `ETHICS.md` -> restricciones transversales

Regla principal
La implementación debe derivarse de estos documentos y solo de estos documentos.

Regla de honestidad documental
Si una capacidad no está implementada o no está aprobada como siguiente slice, no debe figurar como contrato vigente.
