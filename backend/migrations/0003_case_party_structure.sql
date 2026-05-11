BEGIN;

ALTER TABLE cases
  ADD COLUMN IF NOT EXISTS child_data JSONB,
  ADD COLUMN IF NOT EXISTS caregiver_data JSONB,
  ADD COLUMN IF NOT EXISTS respondent_data JSONB;

COMMENT ON COLUMN cases.child_data IS 'Identificacion estructurada del menor, incluyendo nombre y documento cuando exista soporte. Forma parte del expediente fuente del caso.';

COMMENT ON COLUMN cases.caregiver_data IS 'Identificacion estructurada de la persona cuidadora o solicitante, incluyendo documento y contacto. Forma parte del expediente fuente del caso.';

COMMENT ON COLUMN cases.respondent_data IS 'Identificacion estructurada de la parte obligada o demandada, incluyendo documento, ubicacion o notas conocidas. Forma parte del expediente fuente del caso.';

COMMIT;