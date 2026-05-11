-- Esquema vigente – Pasofirme
-- Slice canónico actual: knowledge base legal

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- Tabla legacy mantenida para compatibilidad de migración
CREATE TABLE IF NOT EXISTS manutencion_embeddings (
  id         UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  source     TEXT NOT NULL,
  chunk      TEXT NOT NULL,
  embedding  VECTOR(3072),
  metadata   JSONB,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Fuentes curadas del knowledge base
-- Convención vigente:
-- - fuentes remotas: source_url=https://...
-- - corpus local aprobado: source_url=kb://local/<slug>
-- - authority almacena la autoridad emisora o fuente jurídica principal de validación
-- - document_type almacena la familia documental normalizada
-- - metadata debe soportar al menos source_origin, source_path, publisher_name,
--   co_authorities, uso_expediente, priority_level, normative_weight,
--   validation_basis y topic_tags
CREATE TABLE IF NOT EXISTS kb_sources (
  id               UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  authority        TEXT NOT NULL,
  source_domain    TEXT NOT NULL,
  source_url       TEXT NOT NULL UNIQUE,
  source_title     TEXT,
  document_type    TEXT NOT NULL,
  jurisdiction     TEXT NOT NULL DEFAULT 'CO',
  filing_authority TEXT,
  effective_date   DATE,
  published_at     TIMESTAMP,
  last_crawled_at  TIMESTAMP,
  content_hash     TEXT,
  raw_text         TEXT,
  metadata         JSONB,
  ingestion_status TEXT NOT NULL DEFAULT 'pending' CHECK (ingestion_status IN ('pending','processing','processed','failed','skipped','manual_review')),
  active           BOOLEAN NOT NULL DEFAULT TRUE,
  created_at       TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at       TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Chunks vectoriales del knowledge base
-- metadata en kb_chunks debe replicar los filtros operativos mínimos del corpus:
-- document_type, authority, uso_expediente, priority_level, source_origin,
-- source_url, source_title y requirement_code cuando aplique.
CREATE TABLE IF NOT EXISTS kb_chunks (
  id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  source_id   UUID NOT NULL REFERENCES kb_sources(id) ON DELETE CASCADE,
  chunk_index INTEGER NOT NULL,
  chunk       TEXT NOT NULL,
  embedding   VECTOR(3072),
  metadata    JSONB,
  created_at  TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (source_id, chunk_index)
);

-- Nota operativa:
-- pgvector no permite indices ivfflat sobre columnas vector con 3072 dimensiones.
-- El slice vigente usa text-embedding-3-large (3072 dims), por lo que la busqueda
-- local opera con exact scan y sin indice aproximado hasta definir una estrategia
-- de indexacion compatible.

CREATE INDEX IF NOT EXISTS idx_kb_sources_domain
  ON kb_sources(source_domain);

CREATE INDEX IF NOT EXISTS idx_kb_sources_status
  ON kb_sources(ingestion_status);

CREATE INDEX IF NOT EXISTS idx_kb_sources_active
  ON kb_sources(active);

CREATE INDEX IF NOT EXISTS idx_kb_sources_hash
  ON kb_sources(content_hash);

CREATE INDEX IF NOT EXISTS idx_kb_chunks_source
  ON kb_chunks(source_id);

-- Casos persistentes del expediente judicial por alimentos
CREATE TABLE IF NOT EXISTS cases (
  id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  control_number    BIGSERIAL UNIQUE,
  claimant_role     TEXT NOT NULL,
  goal              TEXT NOT NULL,
  status            TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','needs_evidence','ready_for_review','ready_for_filing','filed','closed')),
  narrative_text    TEXT NOT NULL,
  child_data        JSONB,
  caregiver_data    JSONB,
  respondent_data   JSONB,
  child_summary     TEXT,
  caregiver_summary TEXT,
  respondent_summary TEXT,
  claim_summary     TEXT,
  metadata          JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at        TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at        TIMESTAMP NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE cases IS 'Fuente persistente del expediente judicial real. Conserva datos del caso necesarios para organizar evidencia y regenerar el borrador o expediente final mientras el caso permanezca activo o exista una politica explicita de archivo.';

COMMENT ON COLUMN cases.narrative_text IS 'Relato fuente del caso. Puede contener datos personales y hechos sensibles. No anonimizar por defecto dentro de la persistencia canonica del expediente.';

COMMENT ON COLUMN cases.child_data IS 'Identificacion estructurada del menor, incluyendo nombre y documento cuando exista soporte. Forma parte del expediente fuente del caso.';

COMMENT ON COLUMN cases.caregiver_data IS 'Identificacion estructurada de la persona cuidadora o solicitante, incluyendo documento y contacto. Forma parte del expediente fuente del caso.';

COMMENT ON COLUMN cases.respondent_data IS 'Identificacion estructurada de la parte obligada o demandada, incluyendo documento, ubicacion o notas conocidas. Forma parte del expediente fuente del caso.';

COMMENT ON COLUMN cases.child_summary IS 'Resumen estructurado del menor. Puede contener datos sensibles y debe conservarse solo como parte del expediente fuente del caso.';

COMMENT ON COLUMN cases.caregiver_summary IS 'Resumen estructurado de la persona cuidadora o solicitante. Puede contener datos personales y de contacto requeridos para el expediente.';

COMMENT ON COLUMN cases.respondent_summary IS 'Resumen estructurado de la parte obligada o demandada. Puede contener datos personales, laborales o patrimoniales relevantes para el caso.';

COMMENT ON COLUMN cases.claim_summary IS 'Resumen operativo de pretensiones, cuantias y faltantes. No usar esta columna para duplicar documentos completos o evidencia literal.';

COMMENT ON COLUMN cases.metadata IS 'Solo metadatos operativos minimizados. Prohibido duplicar identificaciones completas, OCR literal, transcripciones literales, documentos completos o binarios codificados.';

CREATE INDEX IF NOT EXISTS idx_cases_status
  ON cases(status);

CREATE INDEX IF NOT EXISTS idx_cases_goal
  ON cases(goal);

-- Evidencia del caso, incluyendo audio, documento e imagen.
-- No se anonimiza el contenido porque el producto trabaja expedientes reales.
CREATE TABLE IF NOT EXISTS case_evidence (
  id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  case_id         UUID NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
  evidence_type   TEXT NOT NULL,
  file_name       TEXT,
  mime_type       TEXT,
  description     TEXT,
  binary_content  BYTEA,
  normalized_file_name TEXT,
  normalized_mime_type TEXT,
  normalized_binary_content BYTEA,
  extracted_text  TEXT,
  transcription_text TEXT,
  metadata        JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE case_evidence IS 'Fuente persistente de anexos reales del caso. Conserva binarios originales y derivados necesarios para OCR, transcripcion, descarga y regeneracion del expediente mientras el caso permanezca activo o exista una politica explicita de archivo.';

COMMENT ON COLUMN case_evidence.file_name IS 'Nombre del archivo fuente. Puede contener informacion contextual del caso; no usar como campo libre para observaciones sensibles adicionales.';

COMMENT ON COLUMN case_evidence.description IS 'Descripcion operativa del anexo. Debe evitar duplicar datos personales innecesarios ya presentes en el archivo o en el relato del caso.';

COMMENT ON COLUMN case_evidence.binary_content IS 'Binario original del anexo real del caso. No anonimizar por defecto dentro de la persistencia canonica del expediente.';

COMMENT ON COLUMN case_evidence.normalized_file_name IS 'Nombre del archivo derivado normalizado cuando exista una transformacion tecnica util, por ejemplo audio MP3.';

COMMENT ON COLUMN case_evidence.normalized_mime_type IS 'Tipo MIME del archivo derivado normalizado.';

COMMENT ON COLUMN case_evidence.normalized_binary_content IS 'Binario derivado normalizado. Debe conservarse solo cuando sea necesario para transcripcion, descarga o regeneracion del expediente.';

COMMENT ON COLUMN case_evidence.extracted_text IS 'Texto extraido por OCR o parser desde el anexo fuente. Puede contener datos personales y hechos sensibles reutilizables para checklist y borrador.';

COMMENT ON COLUMN case_evidence.transcription_text IS 'Transcripcion reutilizable de audio o evidencia sonora. Puede contener datos personales y hechos sensibles del caso.';

COMMENT ON COLUMN case_evidence.metadata IS 'Solo metadatos de clasificacion, trazabilidad y procesamiento. Prohibido duplicar PII completa, OCR literal, transcripciones completas, documentos completos o binarios codificados.';

ALTER TABLE case_evidence
  ADD COLUMN IF NOT EXISTS normalized_file_name TEXT;

ALTER TABLE case_evidence
  ADD COLUMN IF NOT EXISTS normalized_mime_type TEXT;

ALTER TABLE case_evidence
  ADD COLUMN IF NOT EXISTS normalized_binary_content BYTEA;

CREATE INDEX IF NOT EXISTS idx_case_evidence_case
  ON case_evidence(case_id);

CREATE INDEX IF NOT EXISTS idx_case_evidence_type
  ON case_evidence(evidence_type);
