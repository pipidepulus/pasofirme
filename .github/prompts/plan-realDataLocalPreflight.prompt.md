---
description: "Preflight local para probar Pasofirme con datos reales y anexos sensibles"
---

## Plan: Preflight para datos reales

La aplicación puede probarse localmente con datos reales completos, pero hoy el criterio correcto es `go condicionado`, no `go libre`. El objetivo inmediato no es cambiar producto sino preparar una preflight rigurosa para evitar fallos de OCR/audio, desalineación de base de datos y exposición accidental de datos durante la prueba local en una sola máquina.

**Steps**
1. Fase 1. Verificar entorno local efectivo. Confirmar `.env` activo en raíz, `DATABASE_URL` usable por SQLAlchemy sync, PostgreSQL con extensiones `uuid-ossp` y `vector`, y dependencias del sistema para procesamiento real: `ffmpeg`, `tesseract-ocr`, `pypdfium2`. Este paso bloquea cualquier prueba real.
2. Fase 2. Verificar esquema realmente aplicado. Contrastar `DB_SCHEMA.sql` con la base local efectiva para asegurar que existan `cases`, `case_evidence`, `kb_sources` y `kb_chunks`. No confiar en la carpeta `backend/migrations/` como fuente completa porque hoy no refleja todo el contrato vigente. Este paso depende de Fase 1.
3. Fase 3. Ejecutar prueba seca sin PII. Antes de subir caso real completo, correr un caso sintético corto y tres anexos de prueba: audio, PDF y captura de chat. Validar creación de caso, OCR, transcripción, listado de evidencia, checklist, generación y descarga de Word. Este paso depende de Fases 1 y 2.
4. Fase 4. Evaluar riesgos de persistencia y operación. Asumir explícitamente que el backend guardará relato, OCR, transcripciones y binarios reales en PostgreSQL local sin anonimización por defecto, mientras que `metadata` sí se minimiza. Confirmar que la prueba será solo en localhost y sin exposición de red. Este paso puede correr en paralelo con Fase 3.
5. Fase 5. Ejecutar prueba real controlada. Subir un solo caso real completo con anexos personales, revisar el expediente generado, verificar descargas y luego auditar directamente la base de datos para comprobar que la información quedó donde se espera y no se duplicó indebidamente en `metadata`. Este paso depende de Fases 3 y 4.
6. Fase 6. Decidir continuidad. Si la prueba real local funciona, el siguiente trabajo recomendado es endurecer antes de cualquier apertura de red: autenticación, límites de upload, manejo estructurado de errores, política de cierre/borrado y alineación de migraciones con `DB_SCHEMA.sql`.

**Relevant files**
- `/home/daniel/pasofirme/docs/comandos.md` — comandos locales de arranque para frontend y backend.
- `/home/daniel/pasofirme/backend/src/core/config.py` — fuente efectiva de `.env`, CORS y variables del runtime.
- `/home/daniel/pasofirme/backend/src/core/database.py` — normalización del `DATABASE_URL` y sesiones SQLAlchemy sync.
- `/home/daniel/pasofirme/DB_SCHEMA.sql` — contrato canónico de persistencia incluyendo `cases` y `case_evidence`.
- `/home/daniel/pasofirme/backend/migrations/0001_kb_sources_kb_chunks.sql` — migración visible desalineada respecto al contrato completo; no basta para prueba real completa.
- `/home/daniel/pasofirme/backend/src/api/routers/cases.py` — rutas reales de creación de caso, intake, evidencia, checklist y dossier.
- `/home/daniel/pasofirme/backend/src/services/content_extraction_service.py` — OCR y extracción de PDF/imagen; depende de `pytesseract`.
- `/home/daniel/pasofirme/backend/src/services/audio_normalization_service.py` — normalización MP3; depende de `ffmpeg`.
- `/home/daniel/pasofirme/backend/src/services/audio_transcription_service.py` — transcripción real con OpenAI o fallback textual si falta API key.
- `/home/daniel/pasofirme/backend/src/repositories/case_evidence_repository.py` — persistencia de binarios originales, derivados y textos extraídos/transcritos.
- `/home/daniel/pasofirme/backend/src/services/metadata_sanitization_service.py` — minimización de metadata derivada.
- `/home/daniel/pasofirme/frontend/app/shared/case-api.ts` — base URL, fetch y uploads; frágil si no queda en localhost consistente.
- `/home/daniel/pasofirme/frontend/app/shared/case-flow-client.tsx` — flujo real de wizard y operaciones largas.
- `/home/daniel/pasofirme/frontend/app/shared/case-draft-store.ts` — persistencia temporal en `sessionStorage`.
- `/home/daniel/pasofirme/docs/SECURITY.md` — política canónica de persistencia y minimización para expediente fuente.

**Verification**
1. Confirmar que `ffmpeg` y `tesseract` están instalados y visibles en PATH del sistema local.
2. Confirmar que `psql -d <db> -f DB_SCHEMA.sql` ya fue aplicado a la base local de pruebas y que existen las cuatro tablas activas.
3. Validar `GET /health`, luego `POST /cases`, `POST /cases/{id}/evidence`, `GET /cases/{id}/evidence`, `POST /cases/{id}/checklist/evaluate`, `POST /cases/{id}/dossier/generate` y `GET /cases/{id}/dossier/download` con datos sintéticos primero.
4. Verificar que un PDF digital extrae texto embebido y que un PDF escaneado o imagen requiere OCR funcional sin devolver 500.
5. Verificar que un audio no MP3 genera `normalized_file_name`, `normalized_binary_content` y `transcription_text` esperados o, si no hay API key, al menos el fallback explícito.
6. Revisar en PostgreSQL que `metadata` no duplique OCR ni transcripciones completas y que el contenido sensible viva sólo en columnas fuente previstas.

**Decisions**
- Contexto confirmado: la prueba prevista será solo en localhost y con caso real completo más anexos personales.
- Para ese contexto, la ausencia de autenticación no bloquea la prueba local aislada, pero sí bloquea cualquier apertura de red local o remota.
- Los bloqueos técnicos reales para la prueba local son entorno incompleto, esquema no aplicado, dependencias OCR/audio faltantes y errores backend no manejados con claridad.
- La prueba debe empezar con un dry run no sensible porque el sistema persiste binarios y textos reales por diseño.

**Further Considerations**
1. Si el objetivo inmediato es validar calidad funcional y no seguridad de producción, la prioridad correcta es preflight técnica del entorno, no Clerk ni TLS.
2. Si después de la prueba local quieres abrir el acceso desde otro dispositivo, hay que re-clasificar el sistema como `no listo` hasta agregar auth mínima y transporte seguro.
3. Si piensas cargar más de un caso real, conviene definir antes un procedimiento manual de backup y borrado porque hoy no hay rutas de eliminación o archivo.
