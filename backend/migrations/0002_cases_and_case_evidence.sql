BEGIN;

CREATE TABLE IF NOT EXISTS cases (
  id                UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  control_number    BIGSERIAL UNIQUE,
  claimant_role     TEXT NOT NULL,
  goal              TEXT NOT NULL,
  status            TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','needs_evidence','ready_for_review','ready_for_filing','filed','closed')),
  narrative_text    TEXT NOT NULL,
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

COMMENT ON COLUMN cases.child_summary IS 'Resumen estructurado del menor. Puede contener datos sensibles y debe conservarse solo como parte del expediente fuente del caso.';

COMMENT ON COLUMN cases.caregiver_summary IS 'Resumen estructurado de la persona cuidadora o solicitante. Puede contener datos personales y de contacto requeridos para el expediente.';

COMMENT ON COLUMN cases.respondent_summary IS 'Resumen estructurado de la parte obligada o demandada. Puede contener datos personales, laborales o patrimoniales relevantes para el caso.';

COMMENT ON COLUMN cases.claim_summary IS 'Resumen operativo de pretensiones, cuantias y faltantes. No usar esta columna para duplicar documentos completos o evidencia literal.';

COMMENT ON COLUMN cases.metadata IS 'Solo metadatos operativos minimizados. Prohibido duplicar identificaciones completas, OCR literal, transcripciones literales, documentos completos o binarios codificados.';

CREATE INDEX IF NOT EXISTS idx_cases_status
  ON cases(status);

CREATE INDEX IF NOT EXISTS idx_cases_goal
  ON cases(goal);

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

CREATE INDEX IF NOT EXISTS idx_case_evidence_case
  ON case_evidence(case_id);

CREATE INDEX IF NOT EXISTS idx_case_evidence_type
  ON case_evidence(evidence_type);

COMMIT;