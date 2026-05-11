Guía de Despliegue Vigente – Pasofirme

1. Alcance
Esta guía cubre únicamente el slice vigente del knowledge base y del expediente inicial.

2. Estructura de carpetas obligatoria
- `backend/`
- `frontend/`
- `docs/`

3. Backend
- runtime: Python
- root directory de despliegue: `backend`
- entrypoint HTTP: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`

4. Worker
- runtime: Python
- root directory de despliegue: `backend`
- worker vigente: `python -m dramatiq src.workers.kb_ingestion_worker src.workers.kb_refresh_worker`

5. Frontend
- runtime: Node.js
- root directory de despliegue: `frontend`

6. Dependencias de infraestructura vigentes
- PostgreSQL con `pgvector`
- Redis para Dramatiq

6.1. Activos jurídicos locales
- el directorio `KB/` forma parte de los activos necesarios del repositorio
- contiene PDFs jurídicos y operativos que pertenecen al corpus del knowledge base
- no debe eliminarse ni tratarse como material accesorio

7. Variables de entorno vigentes
backend:
- `DATABASE_URL`
- `REDIS_URL`
- `OPENAI_API_KEY` opcional si se usa embedding o transcripción real
- `OPENAI_EMBEDDING_MODEL` opcional
- `OPENAI_TRANSCRIPTION_MODEL` opcional
- `TEST_DATABASE_URL` opcional para pruebas de integración

frontend:
- `NEXT_PUBLIC_API_BASE_URL`

8. Pruebas
- unitarias y funcionales del backend: `cd backend && python -m pytest -q`
- integración Postgres: `./backend/scripts/run_postgres_integration_tests.sh`
- la integración usa `TEST_DATABASE_URL` si existe; si no, usa `DATABASE_URL`

9. Restricciones
- No existe autenticación integrada como prerrequisito del runtime vigente.
- No debe documentarse despliegue de slices no vigentes.
